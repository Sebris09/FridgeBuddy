import json
import os
import sqlite3
from datetime import datetime, timedelta


def _percorso_db() -> str:
    base_dir = os.getenv("FLET_APP_STORAGE_DATA", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, "dispensa.db")


def inizializza_db():
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS prodotti (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            qta INTEGER DEFAULT 1,
            data_inserimento TEXT NOT NULL,
            data_scadenza TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ricette_salvate (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titolo TEXT NOT NULL,
            testo_ricetta TEXT NOT NULL,
            report_scarico TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS storico (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            data TEXT NOT NULL,
            esito TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS spesa (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            fatto INTEGER DEFAULT 0,
            data_aggiunta TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS kv (
            chiave TEXT PRIMARY KEY,
            valore TEXT
        )
    """)

    # migrazioni per i database creati dalle versioni precedenti
    for istruzione in (
        "ALTER TABLE ricette_salvate ADD COLUMN report_scarico TEXT",
        "ALTER TABLE prodotti ADD COLUMN unita TEXT DEFAULT 'pz'",
    ):
        try:
            cursor.execute(istruzione)
        except sqlite3.OperationalError:
            pass

    conn.commit()
    conn.close()


# ------------------------------------------------------------------ prodotti ---
def _data_iso(testo: str) -> str:
    """Accetta GG/MM/AAAA, GG-MM-AAAA o AAAA-MM-GG e restituisce AAAA-MM-GG."""
    testo = (testo or "").strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(testo, formato).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return testo


def inserisci_prodotto(nome: str, qta: int, unita: str, data_scadenza: str):
    """Inserimento unico usato sia dalla scansione sia dall'aggiunta manuale."""
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO prodotti (nome, qta, unita, data_inserimento, data_scadenza)
        VALUES (?, ?, ?, ?, ?)
        """,
        (nome.strip(), int(qta), unita or "pz", datetime.now().strftime("%Y-%m-%d"), _data_iso(data_scadenza)),
    )
    # se il prodotto era nella lista della spesa, l'hai appena comprato: lo tolgo
    cursor.execute("SELECT id, nome FROM spesa")
    for id_voce, nome_voce in cursor.fetchall():
        if nome_voce.strip().casefold() == nome.strip().casefold():
            cursor.execute("DELETE FROM spesa WHERE id=?", (id_voce,))
    conn.commit()
    conn.close()


def inserisci_manuale(nome, data_scadenza, qta, unita="pz"):
    inserisci_prodotto(nome, qta, unita, data_scadenza)


def inserisci_scontrino(nome, giorni_durata=7, qta=1, data_scadenza=None, unita="pz"):
    if not data_scadenza:
        data_scadenza = (datetime.now() + timedelta(days=giorni_durata)).strftime("%Y-%m-%d")
    inserisci_prodotto(nome, qta, unita, data_scadenza)


def _righe_in_dizionari(righe):
    return [
        {"id": r[0], "nome": r[1], "qta": r[2], "scadenza": r[3], "unita": r[4] or "pz"}
        for r in righe
    ]


def ottieni_prodotti():
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, qta, data_scadenza, unita FROM prodotti ORDER BY data_scadenza ASC, nome ASC")
    righe = cursor.fetchall()
    conn.close()
    return _righe_in_dizionari(righe)


def ottieni_3_prodotti():
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, nome, qta, data_scadenza, unita FROM prodotti WHERE data_scadenza >= ? "
        "ORDER BY data_scadenza ASC, nome ASC LIMIT 3",
        (datetime.now().strftime("%Y-%m-%d"),),
    )
    righe = cursor.fetchall()
    conn.close()
    return _righe_in_dizionari(righe)


def _oggi() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _aggiungi_alla_spesa(cursor, nome: str):
    cursor.execute("SELECT nome FROM spesa WHERE fatto=0")
    if any(r[0].strip().casefold() == nome.strip().casefold() for r in cursor.fetchall()):
        return
    cursor.execute("INSERT INTO spesa (nome, fatto, data_aggiunta) VALUES (?, 0, ?)", (nome.strip(), _oggi()))


def _rimuovi_prodotto(cursor, id_prodotto, alla_spesa: bool = True):
    """Toglie il prodotto dalla dispensa e lo registra nello storico.
    Scaduto -> 'sprecato'; ancora valido -> 'consumato' (e finisce nella lista della spesa)."""
    riga = cursor.execute("SELECT nome, data_scadenza FROM prodotti WHERE id=?", (id_prodotto,)).fetchone()
    if not riga:
        return
    nome, scadenza = riga
    esito = "sprecato" if scadenza and scadenza < _oggi() else "consumato"

    cursor.execute("DELETE FROM prodotti WHERE id=?", (id_prodotto,))
    cursor.execute("INSERT INTO storico (nome, data, esito) VALUES (?, ?, ?)", (nome, _oggi(), esito))
    if esito == "consumato" and alla_spesa:
        _aggiungi_alla_spesa(cursor, nome)


def elimina(id_prodotto):
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    _rimuovi_prodotto(cursor, id_prodotto)
    conn.commit()
    conn.close()


def ottieni_scaduti():
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, nome, qta, data_scadenza, unita FROM prodotti WHERE data_scadenza < ? ORDER BY data_scadenza ASC, nome ASC",
        (_oggi(),),
    )
    righe = cursor.fetchall()
    conn.close()
    return _righe_in_dizionari(righe)


def elimina_scaduti() -> int:
    """Elimina tutti i prodotti scaduti (contati come sprecati). Restituisce quanti sono stati tolti."""
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM prodotti WHERE data_scadenza < ?", (_oggi(),))
    ids = [r[0] for r in cursor.fetchall()]
    for id_prodotto in ids:
        _rimuovi_prodotto(cursor, id_prodotto, alla_spesa=False)
    conn.commit()
    conn.close()
    return len(ids)


def statistiche_spreco(giorni: int = 7):
    """(consumati_in_tempo, sprecati) negli ultimi `giorni` giorni."""
    da = (datetime.now() - timedelta(days=giorni - 1)).strftime("%Y-%m-%d")
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute("SELECT esito, COUNT(*) FROM storico WHERE data >= ? GROUP BY esito", (da,))
    conteggi = dict(cursor.fetchall())
    conn.close()
    return conteggi.get("consumato", 0), conteggi.get("sprecato", 0)


def aggiorna_qta(id_prodotto, nuova_qta):
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()

    if nuova_qta <= 0:
        _rimuovi_prodotto(cursor, id_prodotto)
    else:
        cursor.execute("UPDATE prodotti SET qta=? WHERE id=?", (int(nuova_qta), id_prodotto))

    conn.commit()
    conn.close()


# -------------------------------------------------------------------- ricette ---
def db_ricette():
    inizializza_db()


def salva_ricetta(titolo: str, testo_ricetta: str, report_scarico: list = None):
    inizializza_db()

    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()

    report_json = json.dumps(report_scarico) if report_scarico else None

    cursor.execute(
        "INSERT INTO ricette_salvate (titolo, testo_ricetta, report_scarico) VALUES (?, ?, ?)",
        (titolo, testo_ricetta, report_json),
    )
    conn.commit()
    conn.close()


def ottieni_ricette():
    inizializza_db()

    conn = sqlite3.connect(_percorso_db())
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM ricette_salvate ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()

    ricette = []
    for row in rows:
        r = dict(row)
        if r.get("report_scarico"):
            try:
                r["report_scarico"] = json.loads(r["report_scarico"])
            except Exception:
                r["report_scarico"] = []
        else:
            r["report_scarico"] = []
        ricette.append(r)

    return ricette


def elimina_ricetta(id_ricetta: int):
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute("DELETE FROM ricette_salvate WHERE id=?", (id_ricetta,))
    conn.commit()
    conn.close()


# ------------------------------------------- scarico ingredienti di una ricetta ---
def _trova_nel_report(voce: dict, prodotti_db: list):
    """Cerca il prodotto di una voce del report: prima per id (+ nome per sicurezza), poi solo per nome."""
    nome = (voce.get("nome") or "").lower().strip()

    if voce.get("id") is not None:
        trovato = next((p for p in prodotti_db if p["id"] == voce["id"]), None)
        if trovato and (not nome or trovato["nome"].lower().strip() == nome):
            return trovato

    if nome:
        return next((p for p in prodotti_db if p["nome"].lower().strip() == nome), None)
    return None


def ricetta_realizzabile(report_scarico: list) -> bool:
    if not report_scarico:
        return True

    prodotti_db = ottieni_prodotti()

    for voce in report_scarico:
        prodotto = _trova_nel_report(voce, prodotti_db)
        if not prodotto or prodotto["qta"] < voce.get("qta_usata", 0):
            return False
    return True


def scarica_report(report_scarico: list) -> int:
    """Toglie dalla dispensa le quantità usate da una ricetta. Restituisce quanti prodotti sono stati aggiornati."""
    prodotti_db = ottieni_prodotti()
    aggiornati = 0

    for voce in report_scarico or []:
        prodotto = _trova_nel_report(voce, prodotti_db)
        if not prodotto:
            continue
        nuova_qta = int(round(prodotto["qta"] - voce.get("qta_usata", 0)))
        aggiorna_qta(prodotto["id"], max(0, nuova_qta))
        aggiornati += 1

    return aggiornati


# --------------------------------------------------------------- lista della spesa ---
def ottieni_spesa():
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, fatto FROM spesa ORDER BY fatto ASC, id ASC")
    righe = cursor.fetchall()
    conn.close()
    return [{"id": r[0], "nome": r[1], "fatto": bool(r[2])} for r in righe]


def aggiungi_spesa(nome: str) -> bool:
    nome = (nome or "").strip()
    if not nome:
        return False
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    _aggiungi_alla_spesa(cursor, nome)
    conn.commit()
    conn.close()
    return True


def spunta_spesa(id_voce: int, fatto: bool):
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute("UPDATE spesa SET fatto=? WHERE id=?", (1 if fatto else 0, id_voce))
    conn.commit()
    conn.close()


def elimina_voce_spesa(id_voce: int):
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute("DELETE FROM spesa WHERE id=?", (id_voce,))
    conn.commit()
    conn.close()


def rimuovi_spuntati_spesa() -> int:
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute("DELETE FROM spesa WHERE fatto=1")
    n = cursor.rowcount
    conn.commit()
    conn.close()
    return n


# ------------------------------------------------------------ archivio chiave/valore ---
def leggi_kv(chiave: str, predefinito=None):
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    riga = cursor.execute("SELECT valore FROM kv WHERE chiave=?", (chiave,)).fetchone()
    conn.close()
    if not riga:
        return predefinito
    try:
        return json.loads(riga[0])
    except (TypeError, ValueError):
        return predefinito


def scrivi_kv(chiave: str, valore):
    conn = sqlite3.connect(_percorso_db())
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO kv (chiave, valore) VALUES (?, ?) ON CONFLICT(chiave) DO UPDATE SET valore=excluded.valore",
        (chiave, json.dumps(valore)),
    )
    conn.commit()
    conn.close()
