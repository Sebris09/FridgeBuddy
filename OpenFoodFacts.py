"""Ricerca di un prodotto per codice a barre su Open Food Facts (database gratuito e aperto)."""

import json
import re
import ssl
import urllib.error
import urllib.request

from ai import GIORNI_PER_CATEGORIA
from Lingua import lingua_corrente

_CAMPI = (
    "product_name,product_name_it,product_name_en,product_name_es,product_name_fr,product_name_de,"
    "quantity,product_quantity,product_quantity_unit,categories_tags"
)
_URL = "https://world.openfoodfacts.org/api/v2/product/{ean}.json?fields=" + _CAMPI
_USER_AGENT = "FridgeBuddy/1.0 (app Android per la gestione della dispensa)"


class ErroreRete(Exception):
    """Il database non è raggiungibile (rete assente, timeout, errore del server)."""


def _contesto_ssl():
    """Su Android il sistema può non esporre i certificati a Python: uso quelli di certifi (già tra le dipendenze)."""
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def _scarica_json(ean: str) -> dict | None:
    richiesta = urllib.request.Request(_URL.format(ean=ean), headers={"User-Agent": _USER_AGENT})
    try:
        with urllib.request.urlopen(richiesta, timeout=10, context=_contesto_ssl()) as risposta:
            return json.loads(risposta.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        if ex.code == 404:
            return None
        raise ErroreRete(str(ex)) from ex
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as ex:
        raise ErroreRete(str(ex)) from ex


# categoria dell'app -> parole chiave nei tag di Open Food Facts (l'ordine conta: il primo che combacia vince)
_REGOLE_CATEGORIA = [
    ("surgelati", ("frozen",)),
    ("scatolame_conserve", ("canned", "preserved", "conserves")),
    ("uova", ("en:eggs",)),
    ("latte_bevande_lunga_conservazione", ("beverages", "juices", "sodas", "waters", "wines", "beers", "plant-based-milk")),
    ("salumi_affettati", ("cured-meat", "charcuterie", "hams", "salami", "cold-cuts", "prepared-meats")),
    ("carne_pesce_freschi", ("meats", "fishes", "seafood", "poultry", "fresh-meat", "fresh-fish")),
    ("latticini_freschi", ("milks", "yogurts", "fresh-cheeses", "mozzarella", "creams", "dairy-desserts", "fermented-milk")),
    ("formaggi_stagionati", ("cheeses",)),
    ("frutta_verdura", ("fruits", "vegetables")),
    ("pane_forno_freschi", ("breads",)),
    ("pasta_riso_farine", ("pastas", "rices", "flours", "cereals", "legumes", "pulses")),
    ("dolci_snack_biscotti", ("biscuits", "snacks", "chocolates", "confectioneries", "cakes", "sweet")),
    ("condimenti_salse", ("sauces", "condiments", "spreads", "oils", "vinegars", "spices")),
]

# categorie che in cucina si usano a peso/volume
_DOSABILI = {"pasta_riso_farine", "carne_pesce_freschi", "formaggi_stagionati", "salumi_affettati", "frutta_verdura"}
_TAG_DOSABILI = ("milks", "creams", "tomato-sauces", "passata")


def _stima_categoria(tags: list[str]) -> str:
    testo = " ".join(tags or []).lower()
    for categoria, parole in _REGOLE_CATEGORIA:
        if any(p in testo for p in parole):
            return categoria
    return "altro_alimentare"


def _in_g_ml(valore, unita: str):
    """Converte (valore, unità) in (numero, 'g'|'ml'); (0, '') se sconosciuto."""
    try:
        v = float(str(valore).replace(",", "."))
    except (TypeError, ValueError):
        return 0, ""
    unita = (unita or "").strip().lower()
    fattori = {"g": (1, "g"), "kg": (1000, "g"), "ml": (1, "ml"), "cl": (10, "ml"), "l": (1000, "ml"), "dl": (100, "ml")}
    if unita not in fattori or v <= 0:
        return 0, ""
    f, u = fattori[unita]
    return v * f, u


def _leggi_quantita(prodotto: dict):
    """Restituisce (confezioni, peso_singola_confezione, unita)."""
    peso, unita = _in_g_ml(prodotto.get("product_quantity"), prodotto.get("product_quantity_unit") or "g")
    testo = (prodotto.get("quantity") or "").lower().replace(",", ".")

    # multipack tipo "6 x 125 g": il peso è quello della singola confezione
    m = re.search(r"(\d+)\s*[x×]\s*(\d+(?:\.\d+)?)\s*(kg|g|ml|cl|dl|l)\b", testo)
    if m:
        peso_s, unita_s = _in_g_ml(m.group(2), m.group(3))
        return max(1, int(m.group(1))), peso_s, unita_s

    if peso:
        return 1, peso, unita

    m = re.search(r"(\d+(?:\.\d+)?)\s*(kg|g|ml|cl|dl|l)\b", testo)
    if m:
        peso_s, unita_s = _in_g_ml(m.group(1), m.group(2))
        return 1, peso_s, unita_s
    return 1, 0, ""


def _pulisci_nome(nome: str) -> str:
    nome = re.sub(r"\s+", " ", (nome or "").strip())
    nome = re.sub(r"\s*\b\d+(?:[.,]\d+)?\s*(?:kg|g|ml|cl|l)\b\.?\s*$", "", nome, flags=re.I).strip(" -,")
    if nome.isupper():
        nome = nome.lower()
    nome = nome[:60].strip()
    return nome[:1].upper() + nome[1:]


def cerca_prodotto(ean: str):
    """Restituisce un dizionario con nome, qta, unita, giorni (stima conservazione) oppure None se non trovato.
    Solleva ErroreRete se il database non è raggiungibile."""
    dati = _scarica_json(ean)
    if not dati or dati.get("status") != 1:
        return None

    p = dati.get("product") or {}
    lingua = lingua_corrente()
    nome = p.get(f"product_name_{lingua}") or p.get("product_name") or next(
        (p[k] for k in ("product_name_it", "product_name_en", "product_name_es", "product_name_fr", "product_name_de") if p.get(k)),
        "",
    )
    nome = _pulisci_nome(nome)
    if not nome:
        return None

    tags = p.get("categories_tags") or []
    categoria = _stima_categoria(tags)
    confezioni, peso, unita = _leggi_quantita(p)

    dosabile = categoria in _DOSABILI or any(t in " ".join(tags).lower() for t in _TAG_DOSABILI)
    if dosabile and peso > 0 and unita in ("g", "ml"):
        qta, unita_finale = int(round(confezioni * peso)), unita
    else:
        qta, unita_finale = confezioni, "pz"

    return {
        "ean": ean,
        "nome": nome,
        "qta": max(1, qta),
        "unita": unita_finale,
        "giorni": GIORNI_PER_CATEGORIA.get(categoria, GIORNI_PER_CATEGORIA["altro_alimentare"]),
    }
