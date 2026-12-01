import configparser
import math
import os
import re
import unicodedata
from datetime import datetime, timedelta

from google import genai
from google.genai import types
from PIL import Image, ImageOps
from pydantic import BaseModel, Field

from Lingua import NOME_LINGUA_IA, lingua_corrente, t

MODELLO = "gemini-3.5-flash-lite"


# ----------------------------------------------------------------- utilità ---
class ChiaveApiMancante(Exception):
    pass


def _ottieni_api_key() -> str:
    base_dir = os.getenv("FLET_APP_STORAGE_DATA", os.path.dirname(os.path.abspath(__file__)))
    api_conf_path = os.path.join(base_dir, "Api.conf")

    config = configparser.ConfigParser()
    config.optionxform = str
    config.read(api_conf_path)
    return config.get("Api", "Api", fallback="").strip()


def _client() -> genai.Client:
    chiave = _ottieni_api_key()
    if not chiave:
        raise ChiaveApiMancante(t("err_chiave_mancante"))
    return genai.Client(api_key=chiave)


def descrivi_errore(ex: Exception) -> str:
    """Traduce gli errori più comuni in un messaggio comprensibile."""
    if isinstance(ex, ChiaveApiMancante):
        return str(ex)

    testo = str(ex).lower()
    if "api key" in testo or "api_key" in testo or "permission_denied" in testo or "401" in testo or "403" in testo:
        return t("err_chiave_non_valida")
    if "429" in testo or "quota" in testo or "resource_exhausted" in testo:
        return t("err_limite")
    if "503" in testo or "unavailable" in testo or "overloaded" in testo:
        return t("err_sovraccarico")
    if "connect" in testo or "timeout" in testo or "network" in testo or "resolve" in testo:
        return t("err_rete")
    return t("err_generico", e=ex)


def _normalizza(testo: str) -> str:
    testo = unicodedata.normalize("NFKD", testo or "")
    testo = "".join(c for c in testo if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", testo).strip().lower()


def _pulisci_nome(nome: str) -> str:
    nome = re.sub(r"\s+", " ", (nome or "").strip(" -–—*•.,;:"))
    if not nome:
        return ""
    if nome.isupper():
        nome = nome.lower()
    return nome[0].upper() + nome[1:]


# Prodotti che non sono alimenti (rete di sicurezza oltre al giudizio del modello)
_NON_ALIMENTARI = re.compile(
    r"\b(?:detersiv\w*|detergent\w*|sapon\w*|shampoo|bagno ?schiuma|docciaschiuma|dentifric\w*|"
    r"spazzolin\w*|collutori\w*|deodorant\w*|carta (?:igienica|cucina|forno|stagnola|alluminio)|"
    r"scottex|fazzolett\w*|tovagliol\w*|sacchett\w*|sacchi|shopper|busta|buste|pannolin\w*|"
    r"assorbent\w*|salviett\w*|ammorbident\w*|candeggin\w*|sgrassat\w*|anticalcare|lavastoviglie|"
    r"lavatrice|spugn\w*|pellicola|alluminio|stagnola|batterie|lampadin\w*|rasoi|lamette|"
    r"cotton ?fioc|ovatta|balsamo|lettiera|crocchette|mangime|per (?:gatti|cani|animali)|"
    r"insetticid\w*|accendino|fiammiferi|candel\w*|cancelleria|quaderno|rivista|giornale|"
    r"ricarica|profumatore|sconto|totale|subtotale|resto|contanti|bancomat|pagamento|"
    r"cauzione|punti|iva|tax|vat|discount|cash|deposit|"
    r"toilet paper|paper towels?|dish ?soap|laundry|trash bags|garbage bags|diapers|toothpaste|"
    r"cat food|dog food|pet food|receipt|"
    r"papel higienico|papel de cocina|champu|bolsas de basura|pasta de dientes|"
    r"papier toilette|essuie-tout|lessive|liquide vaisselle|dentifrice|sacs poubelle|"
    r"toilettenpapier|kuchenrolle|waschmittel|spulmittel|zahnpasta|mullbeutel|katzenfutter|hundefutter)\b"
)


def e_non_alimentare(nome: str) -> bool:
    return bool(_NON_ALIMENTARI.search(_normalizza(nome)))


# Giorni di conservazione stimati per categoria (usati solo se manca la data in confezione)
GIORNI_PER_CATEGORIA = {
    "carne_pesce_freschi": 3,
    "salumi_affettati": 7,
    "latticini_freschi": 7,
    "formaggi_stagionati": 30,
    "uova": 21,
    "frutta_verdura": 7,
    "pane_forno_freschi": 3,
    "pasta_riso_farine": 365,
    "scatolame_conserve": 365,
    "latte_bevande_lunga_conservazione": 120,
    "dolci_snack_biscotti": 120,
    "surgelati": 180,
    "condimenti_salse": 180,
    "altro_alimentare": 30,
}


# ------------------------------------------------------------ schema scansione ---
class Prodotto(BaseModel):
    nome: str = Field(
        description=(
            "Nome generico e chiaro, nella lingua richiesta nelle istruzioni, SENZA marca, SENZA peso e SENZA prezzo, "
            "con solo la prima lettera maiuscola (es. 'Latte fresco', 'Yogurt alla fragola', 'Petto di pollo')."
        )
    )
    e_alimento: bool = Field(
        description=(
            "True SOLO se è qualcosa che una persona mangia o beve. False per detersivi, igiene personale, "
            "carta, sacchetti, cibo per animali, oggetti, e per righe che non sono prodotti (totale, sconto, resto...)."
        )
    )
    categoria: str = Field(
        description=(
            "Una sola tra: carne_pesce_freschi, salumi_affettati, latticini_freschi, formaggi_stagionati, uova, "
            "frutta_verdura, pane_forno_freschi, pasta_riso_farine, scatolame_conserve, "
            "latte_bevande_lunga_conservazione, dolci_snack_biscotti, surgelati, condimenti_salse, altro_alimentare."
        )
    )
    confezioni: int = Field(
        default=1,
        description=(
            "Numero di pezzi/confezioni acquistati o visibili per questo prodotto (minimo 1). "
            "Per le uova è il numero totale di uova (una confezione da 6 = 6)."
        ),
    )
    peso_confezione: float = Field(
        default=0,
        description=(
            "Peso o volume di UNA confezione come numero, già convertito in grammi o millilitri "
            "(1 kg = 1000, 0,75 l = 750, 1 etto = 100). 0 se non è scritto o non è leggibile."
        ),
    )
    unita_misura: str = Field(
        default="",
        description="'g' se peso_confezione è in grammi, 'ml' se è in millilitri, stringa vuota se peso_confezione è 0.",
    )
    da_dosare: bool = Field(
        default=False,
        description=(
            "True se in cucina il prodotto si usa a peso/volume (pasta, riso, farina, zucchero, legumi secchi, "
            "latte, passata, panna, carne o pesce a peso, frutta e verdura a peso, formaggi a peso, affettati). "
            "False se si usa a pezzi (uova, yogurt, mozzarelle, scatolette, mele, limoni, panini, merendine)."
        ),
    )
    data_scadenza_letta: str = Field(
        default="",
        description=(
            "Data di scadenza stampata sulla confezione, in formato AAAA-MM-GG. "
            "Stringa vuota se non è visibile/leggibile oppure se la foto è uno scontrino."
        ),
    )


class Risultato(BaseModel):
    prodotti: list[Prodotto]


# ------------------------------------------------------------ schema ricetta ---
class IngredienteUsato(BaseModel):
    id_dispensa: int = Field(
        description="Il numero ID del prodotto in dispensa, quello scritto tra [ID n] nell'elenco."
    )
    nome_dispensa: str = Field(description="Nome del prodotto come scritto nell'elenco della dispensa.")
    quantita_usata: float = Field(
        description=(
            "Quantità usata, NELLA STESSA UNITÀ con cui il prodotto è scritto in dispensa: "
            "grammi se è in g, millilitri se è in ml, numero intero di pezzi se è in pz "
            "(se serve mezzo pezzo scrivi 1)."
        )
    )


class RispostaRicetta(BaseModel):
    possibile: bool = Field(
        description="True se la ricetta è realizzabile, False se manca l'alimento base richiesto."
    )
    titolo: str
    testo_ricetta: str = Field(description="Ricetta in Markdown oppure il messaggio di impossibilità.")
    ingredienti_usati: list[IngredienteUsato] = Field(
        description="Solo gli ingredienti presi dalla dispensa (mai olio, sale, pepe, acqua, burro)."
    )


# ------------------------------------------------------------- date e quantità ---
_FORMATI_DATA = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y", "%d.%m.%y")


def _interpreta_data(testo: str):
    """Converte la data letta dal modello in oggetto date, oppure None se non plausibile."""
    testo = (testo or "").strip()
    if not testo:
        return None

    data = None
    for formato in _FORMATI_DATA:
        try:
            data = datetime.strptime(testo, formato).date()
            break
        except ValueError:
            continue

    if data is None:
        m = re.fullmatch(r"(\d{1,2})[/\-.](\d{4})", testo)  # solo mese/anno -> ultimo giorno del mese
        if m:
            mese, anno = int(m.group(1)), int(m.group(2))
            if 1 <= mese <= 12:
                primo_successivo = datetime(anno + (mese == 12), (mese % 12) + 1, 1)
                data = (primo_successivo - timedelta(days=1)).date()

    if data is None:
        return None

    oggi = datetime.now().date()
    if data < oggi - timedelta(days=365) or data > oggi + timedelta(days=365 * 15):
        return None  # quasi certamente un anno letto male
    return data


def _calcola_quantita(p: Prodotto):
    """Restituisce (qta, unita) coerenti con le convenzioni dell'app (g/ml per i prodotti dosabili, altrimenti pezzi)."""
    try:
        confezioni = int(p.confezioni)
    except (TypeError, ValueError):
        confezioni = 1
    confezioni = max(1, min(confezioni, 99))

    unita = (p.unita_misura or "").strip().lower()
    try:
        peso = float(p.peso_confezione or 0)
    except (TypeError, ValueError):
        peso = 0

    if p.da_dosare and peso > 0 and unita in ("g", "ml"):
        totale = int(round(confezioni * peso))
        if 1 <= totale <= 20000:
            return totale, unita

    return confezioni, "pz"


def _prepara_prodotti(risultato: Risultato):
    """Filtra i non alimenti, normalizza nomi/quantità/scadenze e unisce i duplicati."""
    oggi = datetime.now().date()
    finali: dict[tuple, dict] = {}
    scartati = 0

    for p in risultato.prodotti:
        nome = _pulisci_nome(p.nome)
        if not nome or not p.e_alimento or e_non_alimentare(nome):
            scartati += 1
            continue

        qta, unita = _calcola_quantita(p)

        data = _interpreta_data(p.data_scadenza_letta)
        if data is None:
            giorni = GIORNI_PER_CATEGORIA.get(
                (p.categoria or "").strip().lower(), GIORNI_PER_CATEGORIA["altro_alimentare"]
            )
            data = oggi + timedelta(days=giorni)
        scadenza = data.strftime("%Y-%m-%d")

        chiave = (_normalizza(nome), unita)
        if chiave in finali:
            esistente = finali[chiave]
            esistente["qta"] += qta
            esistente["data_scadenza"] = min(esistente["data_scadenza"], scadenza)
        else:
            finali[chiave] = {"nome": nome, "qta": qta, "unita": unita, "data_scadenza": scadenza}

    return list(finali.values()), scartati


def _carica_immagine(percorso: str) -> Image.Image:
    immagine = Image.open(percorso)
    immagine = ImageOps.exif_transpose(immagine).convert("RGB")
    immagine.thumbnail((2000, 2000))  # più leggero da inviare, abbastanza nitido per leggere gli scontrini
    return immagine


# ----------------------------------------------------------------- scansione ---
def analisi(percorso: str) -> dict:
    """Analizza la foto e restituisce {'prodotti': [...], 'scartati': n} già puliti e pronti per il database."""
    client = _client()
    immagine = _carica_immagine(percorso)

    oggi = datetime.now()
    oggi_testo = oggi.strftime("%d/%m/%Y")
    nome_lingua = NOME_LINGUA_IA.get(lingua_corrente(), "italiano")

    istruzioni = f"""
Sei l'assistente di un'app che gestisce la dispensa di casa. Dalla foto devi estrarre SOLO gli alimenti e le bevande
da mettere in dispensa. Non inventare nulla: se un prodotto non si vede o non si legge, non includerlo.
Se la foto è illeggibile o non contiene alimenti, restituisci una lista vuota.

Oggi è il {oggi_testo} (giorno/mese/anno). L'anno corrente è {oggi.year}.

1) TIPO DI FOTO
- Può essere uno SCONTRINO della spesa oppure una FOTO DI PRODOTTI. Capisci quale dei due è.
- Sullo scontrino la data di scadenza non c'è: lascia sempre vuoto 'data_scadenza_letta'.

2) COSA ESCLUDERE (mai nell'elenco con e_alimento=true)
- Tutto ciò che non si mangia né si beve: detersivi e prodotti per la casa, igiene personale, carta igienica o da cucina,
  sacchetti/shopper, pile, lampadine, cancelleria, cibo per animali, oggetti vari.
- Le righe che non sono prodotti: totale, subtotale, sconti, resto, IVA, metodo di pagamento, punti fedeltà, cauzioni.
- I condimenti di base che si danno per scontati in casa: olio, burro, sale, pepe, acqua.
- Nel dubbio che qualcosa sia un alimento, imposta e_alimento=false.

3) NOME
- Rendi leggibili le abbreviazioni: "LTT FRSC" -> "Latte fresco", "YOGURT FR" -> "Yogurt alla fragola", "MOZZ.BUFALA" -> "Mozzarella di bufala".
- Nome generico, senza marca, senza peso, senza prezzo, con la sola iniziale maiuscola.
- Scrivi il nome SEMPRE in {nome_lingua}, qualunque sia la lingua dello scontrino o della confezione.

4) QUANTITÀ (la parte più importante, sii preciso)
- 'confezioni' = quanti pezzi/confezioni di quel prodotto ci sono. Sullo scontrino cerca "2 x", "x2", "QTA 2" oppure righe ripetute.
  ATTENZIONE: i numeri con la virgola (1,29 / 0,89) sono PREZZI, non quantità. Un peso come "0,356 kg" non è il numero di
  confezioni: in quel caso confezioni=1 e il peso va in 'peso_confezione'.
- 'peso_confezione' e 'unita_misura': il peso o volume di UNA confezione, convertito in 'g' o 'ml'.
  Esempi: "500 g" -> 500 g; "1 kg" -> 1000 g; "1 L" -> 1000 ml; "0,75 l" -> 750 ml; "2x125g" -> confezioni=2, peso_confezione=125, g.
  Se il peso non è scritto, metti peso_confezione=0 e unita_misura="".
- 'da_dosare': True per ciò che in cucina si usa a peso/volume (pasta, riso, farina, zucchero, legumi, latte, passata, panna,
  carne/pesce/frutta/verdura venduti a peso, formaggi a peso, affettati); False per ciò che si conta a pezzi
  (uova, yogurt, mozzarelle, scatolette, mele, limoni, panini, merendine).
- Uova: 'confezioni' è il numero totale di uova (una scatola da 6 -> 6; due scatole da 6 -> 12), da_dosare=False.
- Esempi completi:
    "PASTA PENNE 500G x2" -> nome "Pasta penne", confezioni=2, peso_confezione=500, unita_misura="g", da_dosare=True
    "LATTE FRESCO 1L" -> nome "Latte fresco", confezioni=1, peso_confezione=1000, unita_misura="ml", da_dosare=True
    "YOGURT GRECO 2X150G" -> nome "Yogurt greco", confezioni=2, peso_confezione=150, unita_misura="g", da_dosare=False
    "UOVA FRESCHE 6" -> nome "Uova", confezioni=6, da_dosare=False
    "BANANE 0,742 KG" -> nome "Banane", confezioni=1, peso_confezione=742, unita_misura="g", da_dosare=True

5) CATEGORIA
Scegli una sola categoria per prodotto, serve a stimare la conservazione:
- carne_pesce_freschi, salumi_affettati, latticini_freschi (latte fresco, yogurt, mozzarella, ricotta, panna fresca),
  formaggi_stagionati, uova, frutta_verdura, pane_forno_freschi, pasta_riso_farine (pasta, riso, farina, cereali, legumi secchi),
  scatolame_conserve (tonno, pelati, legumi in scatola), latte_bevande_lunga_conservazione (latte UHT, succhi, bibite, vino),
  dolci_snack_biscotti, surgelati, condimenti_salse (salse, aceto, maionese, spezie), altro_alimentare.

6) SCADENZA (solo per foto di prodotti)
- Cerca scritte come "Scad.", "Da consumarsi entro", "Da consumarsi preferibilmente entro", "TMC", "EXP", "Best before".
- Riporta la data nel formato AAAA-MM-GG. In Italia le date sono giorno/mese/anno: 03/04/2027 è il 3 aprile 2027.
- Se è indicato solo mese e anno (es. "03/2027" o "MAR 2027"), usa l'ultimo giorno di quel mese.
- Se manca l'anno, usa l'anno corrente se la data non è ancora passata, altrimenti l'anno successivo.
- NON confondere la scadenza con il lotto (es. "L2345"), con la data di produzione/confezionamento o con il prezzo.
- Se ci sono più date, usa quella di scadenza. Non fare calcoli di giorni: trascrivi solo la data.
- Se non è presente o non è leggibile con certezza, lascia 'data_scadenza_letta' vuota.
"""

    risposta = client.models.generate_content(
        model=MODELLO,
        contents=[immagine, istruzioni],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=Risultato,
            temperature=0.1,
        ),
    )

    if getattr(risposta, "parsed", None):
        risultato = risposta.parsed
    else:
        risultato = Risultato.model_validate_json(risposta.text)

    prodotti, scartati = _prepara_prodotti(risultato)
    return {"prodotti": prodotti, "scartati": scartati}


# ------------------------------------------------------------------- ricette ---
def _giorni_alla_scadenza(scadenza: str):
    try:
        return (datetime.strptime(scadenza, "%Y-%m-%d").date() - datetime.now().date()).days
    except (ValueError, TypeError):
        return None


def _descrivi_dispensa(prodotti: list[dict]) -> tuple[str, dict]:
    """Elenco testuale della dispensa (solo alimenti non scaduti) + mappa id -> prodotto."""
    righe, per_id = [], {}
    for p in prodotti:
        if e_non_alimentare(p["nome"]):
            continue
        giorni = _giorni_alla_scadenza(p["scadenza"])
        if giorni is not None and giorni < 0:
            continue  # prodotto scaduto: non va usato
        unita = p.get("unita") or "pz"
        if giorni is None:
            quando = "scadenza sconosciuta"
        elif giorni == 0:
            quando = "scade OGGI"
        else:
            quando = f"scade tra {giorni} giorni"
        righe.append(f"[ID {p['id']}] {p['nome']} - disponibili: {p['qta']} {unita} - {quando}")
        per_id[p["id"]] = p
    return "\n".join(righe), per_id


def _trova_prodotto(ing: IngredienteUsato, per_id: dict):
    if ing.id_dispensa in per_id:
        return per_id[ing.id_dispensa]

    nome = _normalizza(ing.nome_dispensa)
    if not nome:
        return None
    for p in per_id.values():
        if _normalizza(p["nome"]) == nome:
            return p
    for p in per_id.values():
        nome_p = _normalizza(p["nome"])
        if nome in nome_p or nome_p in nome:
            return p
    return None


def _costruisci_report(ingredienti: list[IngredienteUsato], per_id: dict) -> list[dict]:
    report: dict[int, dict] = {}
    for ing in ingredienti:
        prod = _trova_prodotto(ing, per_id)
        if not prod or ing.quantita_usata <= 0:
            continue

        unita = prod.get("unita") or "pz"
        usata = ing.quantita_usata
        if unita == "pz":
            usata = max(1, math.ceil(usata - 0.01))
        else:
            usata = round(usata)

        if prod["id"] in report:
            report[prod["id"]]["qta_usata"] += usata
        else:
            report[prod["id"]] = {"id": prod["id"], "nome": prod["nome"], "unita": unita, "qta_usata": usata}

    for voce in report.values():  # mai più di quanto c'è in dispensa
        voce["qta_usata"] = min(voce["qta_usata"], per_id[voce["id"]]["qta"])
    return list(report.values())


def ricetta(
    prodotti_dispensa: list[dict],
    persone: int,
    tempo: int,
    dieta: str,
    tipo: str,
    allergie: str,
    escludi_titoli: list[str] | None = None,
):
    """Restituisce (titolo, testo_ricetta, report_scarico). Se non è possibile, titolo=None."""
    elenco, per_id = _descrivi_dispensa(prodotti_dispensa)
    if not per_id:
        return None, t("ric_vuota_msg"), []

    client = _client()
    persona_txt = "1 persona" if persone == 1 else f"{persone} persone"
    nome_lingua = NOME_LINGUA_IA.get(lingua_corrente(), "italiano")
    msg_impossibile = t("ric_impossibile")
    righe_escludi = ""
    if escludi_titoli:
        elenco_titoli = "; ".join(escludi_titoli)
        righe_escludi = f"\n- NON proporre questi piatti, già suggeriti: {elenco_titoli}. Proponi una ricetta diversa."

    prompt = f"""
Sei uno chef italiano pratico. Crea UNA ricetta usando gli alimenti della dispensa qui sotto.

DISPENSA (ogni riga: [ID], nome, quantità disponibile con la sua unità, scadenza):
{elenco}

LINGUA DI RISPOSTA
- Scrivi TUTTO il contenuto rivolto all'utente (titolo, ingredienti, passaggi) in {nome_lingua}.
- Le parole "Ingredienti" e "Preparazione" dei titoli di sezione vanno tradotte in {nome_lingua}.
- Nel campo 'nome_dispensa' riporta il nome del prodotto esattamente come nell'elenco.

RICHIESTA
- Tipo di piatto: "{tipo}"
- Persone: {persone}
- Tempo massimo di preparazione: {tempo} minuti
- Dieta: "{dieta if dieta else 'Nessuna'}"
- Allergie/intolleranze da EVITARE ASSOLUTAMENTE: "{allergie if allergie else 'Nessuna'}"{righe_escludi}

REGOLE TASSATIVE

1. Tipo di piatto
 - Se è indicato un tipo (es. Pasta, Riso, Secondo, Dolce) e in dispensa c'è l'alimento base (es. la pasta per "Pasta"),
   DEVI creare una ricetta, anche semplice (es. pasta in bianco).
 - SOLO se manca del tutto l'alimento base (es. chiede riso e non c'è riso), imposta possibile=false, ingredienti_usati vuoto
   e scrivi in testo_ricetta UNICAMENTE: "{msg_impossibile}".
 - Se il tipo è "Qualsiasi", proponi la migliore ricetta possibile con ciò che c'è.

2. Ingredienti ammessi
 - Usa SOLO prodotti presenti nell'elenco, più questi ingredienti di base sempre disponibili: olio d'oliva, sale, pepe, acqua, burro.
 - NON inventare altri ingredienti (niente pomodori, aglio, cipolla, formaggio ecc. se non sono nell'elenco).
 - Ignora gli articoli dell'elenco che non sono alimenti.

3. Quantità
 - Non usare mai più di quanto è disponibile in dispensa.
 - Dosi per {persona_txt}. Riferimenti per persona: pasta o riso 80 g, legumi secchi 60 g, carne o pesce 150 g, verdura 200 g,
   formaggio 50 g, latte 200 ml.
 - 'quantita_usata' deve usare la stessa unità della dispensa (g, ml o pz) ed essere COERENTE con le dosi scritte nella ricetta.

4. Scadenze
 - Usa per primi i prodotti che scadono prima, soprattutto quelli che scadono oggi o entro 3 giorni.

5. Tempo
 - La preparazione completa deve stare entro {tempo} minuti.

6. Dieta e allergie
 - Rispetta la dieta richiesta. Escludi gli ingredienti vietati dalle allergie, ANCHE quelli nascosti nei prodotti pronti o
   derivati (es. allergia ai pinoli: niente pesto; allergia al lattosio: niente latte, panna, burro, formaggi, yogurt).
 - Se la dieta o le allergie rendono impossibile il piatto richiesto, imposta possibile=false con lo stesso messaggio del punto 1.

7. ingredienti_usati
 - Elenca solo gli ingredienti presi dalla dispensa (con il loro [ID]); mai olio, sale, pepe, acqua, burro.

FORMATO DI testo_ricetta (solo Markdown, mai tag HTML come <b> o <br>, nessuna frase in più):

## Titolo del piatto per {persona_txt}

**Ingredienti**

- Ingrediente: dose
- Ingrediente: dose

**Preparazione**

1. Primo passaggio
2. Secondo passaggio

Il titolo è semplice e descrittivo (es. "Pasta al pomodoro per {persona_txt}"), senza nomi di fantasia.
Lascia una riga vuota tra i blocchi. Numera tutti i passaggi della preparazione.
Il campo 'titolo' contiene lo stesso titolo del piatto.
"""

    risposta = client.models.generate_content(
        model=MODELLO,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=RispostaRicetta,
            temperature=0.6,
        ),
    )

    if getattr(risposta, "parsed", None):
        dati = risposta.parsed
    else:
        dati = RispostaRicetta.model_validate_json(risposta.text)

    if not dati.possibile:
        return None, dati.testo_ricetta, []

    report = _costruisci_report(dati.ingredienti_usati, per_id)
    return dati.titolo, dati.testo_ricetta, report


# ------------------------------------------------------------ codice a barre (ripiego) ---
class CodiceBarre(BaseModel):
    codice: str = Field(
        description=(
            "Le sole cifre del codice a barre EAN-13, EAN-8 o UPC-A visibile nella foto, senza spazi. "
            "Stringa vuota se non è presente o non si legge con certezza."
        )
    )


def leggi_codice_barre(percorso: str):
    """Chiede all'IA di trascrivere le cifre sotto le barre. Il risultato è valido solo con cifra di controllo corretta."""
    from Barcode import valida_ean

    client = _client()
    immagine = _carica_immagine(percorso)
    istruzioni = (
        "Nella foto c'è il codice a barre di un prodotto. Trascrivi esattamente le cifre stampate sotto le barre "
        "(EAN-13, EAN-8 o UPC-A). Non inventare cifre: se non le leggi con certezza, restituisci una stringa vuota."
    )
    risposta = client.models.generate_content(
        model=MODELLO,
        contents=[immagine, istruzioni],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=CodiceBarre,
            temperature=0,
        ),
    )
    dati = risposta.parsed if getattr(risposta, "parsed", None) else CodiceBarre.model_validate_json(risposta.text)
    codice = re.sub(r"\D", "", dati.codice or "")
    return codice if valida_ean(codice) else None
