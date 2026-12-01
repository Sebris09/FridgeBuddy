"""Lettura di codici a barre EAN-13 / EAN-8 / UPC-A da una foto, in puro Python (solo Pillow).

Nessuna libreria nativa: funziona anche nella build Android di Flet. Il risultato è sempre
validato con la cifra di controllo, quindi una lettura sbagliata viene scartata.
"""

from PIL import Image, ImageOps

_L = ["0001101", "0011001", "0010011", "0111101", "0100011", "0110001", "0101111", "0111011", "0110111", "0001011"]
_G = ["0100111", "0110011", "0011011", "0100001", "0011101", "0111001", "0000101", "0010001", "0001001", "0010111"]
_PARITA = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG", "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"]


def _lunghezze(bits: str) -> list[int]:
    """'0001101' -> [3, 2, 1, 1] (lunghezze dei 4 tratti alternati)."""
    out, corrente, n = [], bits[0], 0
    for b in bits:
        if b == corrente:
            n += 1
        else:
            out.append(n)
            corrente, n = b, 1
    out.append(n)
    return out


# Le cifre di destra (R) hanno le stesse lunghezze delle cifre L (colori invertiti)
_RL_L = [_lunghezze(b) for b in _L]
_RL_G = [_lunghezze(b) for b in _G]
_SOGLIA_CIFRA = 1.1  # distanza massima accettata tra tratti letti e modello
_MODULO_MIN = 1.8  # larghezza minima (in pixel) di una barra sottile: sotto è quasi sempre rumore


def valida_ean(codice: str) -> bool:
    """True se il codice è un EAN-13, EAN-8 o UPC-A con cifra di controllo corretta."""
    if not codice or not codice.isdigit() or len(codice) not in (8, 12, 13):
        return False
    cifre = [int(c) for c in codice]
    somma = 0
    for i, c in enumerate(reversed(cifre[:-1])):
        somma += c * (3 if i % 2 == 0 else 1)
    return (10 - somma % 10) % 10 == cifre[-1]


def _distanza(norm, modello):
    return sum((a - b) ** 2 for a, b in zip(norm, modello))


def _cifra(tratti, lati):
    """Decodifica 4 tratti. lati: 'sx' (prova L e G) oppure 'dx' (solo R). Restituisce (cifra, tipo) o None."""
    totale = sum(tratti)
    if totale <= 0:
        return None
    norm = [t * 7.0 / totale for t in tratti]
    migliore = None
    insiemi = (("L", _RL_L), ("G", _RL_G)) if lati == "sx" else (("R", _RL_L),)
    for tipo, tabella in insiemi:
        for cifra, modello in enumerate(tabella):
            d = _distanza(norm, modello)
            if migliore is None or d < migliore[0]:
                migliore = (d, cifra, tipo)
    if migliore is None or migliore[0] > _SOGLIA_CIFRA:
        return None
    return migliore[1], migliore[2]


def _guardia_ok(tratti, modulo, tolleranza=0.9):
    return all(abs(t - modulo) <= modulo * tolleranza + 0.6 for t in tratti)


def _prova(runs, i):
    """Prova a leggere un codice con la guardia iniziale nel tratto i (runs = lunghezze alternate, i scuro)."""
    n = len(runs)
    r0, r1, r2 = runs[i], runs[i + 1], runs[i + 2]
    modulo = (r0 + r1 + r2) / 3.0
    if modulo < _MODULO_MIN or not _guardia_ok((r0, r1, r2), modulo, 0.6):
        return None

    # EAN-13 (e UPC-A): 3 + 24 + 5 + 24 + 3 tratti
    for cifre_lato, totale in ((6, 59), (4, 43)):
        if i + totale > n:
            continue
        pos = i + 3
        sx, parita = [], ""
        ok = True
        for _ in range(cifre_lato):
            ris = _cifra(runs[pos:pos + 4], "sx")
            if not ris:
                ok = False
                break
            sx.append(ris[0])
            parita += ris[1]
            pos += 4
        if not ok:
            continue

        centro = runs[pos:pos + 5]
        if not _guardia_ok(centro, modulo, 0.8):
            continue
        pos += 5

        dx = []
        for _ in range(cifre_lato):
            ris = _cifra(runs[pos:pos + 4], "dx")
            if not ris:
                ok = False
                break
            dx.append(ris[0])
            pos += 4
        if not ok:
            continue

        fine = runs[pos:pos + 3]
        if len(fine) < 3 or not _guardia_ok(fine, modulo, 0.8):
            continue
        dopo = runs[pos + 3] if pos + 3 < n else None  # zona di silenzio dopo il codice
        if dopo is not None and dopo < 2.5 * modulo:
            continue

        if cifre_lato == 6:
            if parita not in _PARITA:
                continue
            codice = str(_PARITA.index(parita)) + "".join(map(str, sx)) + "".join(map(str, dx))
        else:
            if parita != "LLLL":
                continue
            codice = "".join(map(str, sx)) + "".join(map(str, dx))

        if valida_ean(codice):
            return codice
    return None


def _soglia_otsu(riga: bytes) -> int:
    istogramma = [0] * 256
    for v in riga:
        istogramma[v] += 1
    totale = len(riga)
    somma = sum(i * c for i, c in enumerate(istogramma))
    somma_b = peso_b = 0
    migliore, soglia = -1.0, 127
    for t in range(256):
        peso_b += istogramma[t]
        if peso_b == 0:
            continue
        peso_f = totale - peso_b
        if peso_f == 0:
            break
        somma_b += t * istogramma[t]
        media_b = somma_b / peso_b
        media_f = (somma - somma_b) / peso_f
        varianza = peso_b * peso_f * (media_b - media_f) ** 2
        if varianza > migliore:
            migliore, soglia = varianza, t
    return soglia


def _tratti(riga: bytes, soglia: int):
    """Converte la riga in tratti (lunghezze alternate) partendo dal primo tratto SCURO. Restituisce lista di int."""
    out = []
    scuro_prima = None
    corrente = None
    n = 0
    for v in riga:
        scuro = v < soglia
        if corrente is None:
            corrente = scuro
            n = 1
        elif scuro == corrente:
            n += 1
        else:
            if scuro_prima is None and not corrente:
                # scarta il primo tratto chiaro iniziale (margine)
                scuro_prima = True
                out = []
            else:
                if scuro_prima is None:
                    scuro_prima = True
                out.append(n)
            corrente, n = scuro, 1
    out.append(n)
    return out


def _runs_con_colore(riga: bytes, soglia: int):
    """Lista di (scuro, lunghezza)."""
    out = []
    corrente = riga[0] < soglia
    n = 0
    for v in riga:
        s = v < soglia
        if s == corrente:
            n += 1
        else:
            out.append((corrente, n))
            corrente, n = s, 1
    out.append((corrente, n))
    return out


def _decodifica_riga(riga: bytes):
    if len(riga) < 60:
        return None
    lo, hi = min(riga), max(riga)
    if hi - lo < 40:  # riga senza contrasto
        return None

    soglie = {_soglia_otsu(riga), (lo + hi) // 2}
    for soglia in soglie:
        colorati = _runs_con_colore(riga, soglia)
        if len(colorati) < 43:
            continue
        for sequenza in (colorati, colorati[::-1]):  # dritto e capovolto
            lunghezze = [r[1] for r in sequenza]
            for i in range(1, len(sequenza) - 42):
                if not sequenza[i][0]:  # la guardia iniziale inizia con una barra scura
                    continue
                # zona di silenzio chiara prima del codice
                if lunghezze[i - 1] < max(4, 3 * (lunghezze[i] + lunghezze[i + 1] + lunghezze[i + 2]) / 3.0):
                    continue
                codice = _prova(lunghezze, i)
                if codice:
                    return codice
    return None


def _scansiona(im: Image.Image, conferme: int = 2):
    """Legge molte righe dell'immagine: un codice è valido solo se lo stesso numero esce da più righe diverse
    (un vero codice a barre è alto decine di pixel, il rumore non produce due volte lo stesso numero)."""
    larghezza, altezza = im.size
    dati = im.tobytes()
    frazioni = [0.5]
    for k in range(1, 19):
        frazioni += [0.5 - 0.025 * k, 0.5 + 0.025 * k]
    visti: dict[str, int] = {}
    for f in frazioni:
        y = min(altezza - 1, max(0, int(altezza * f)))
        riga = dati[y * larghezza:(y + 1) * larghezza]
        codice = _decodifica_riga(riga)
        if codice:
            visti[codice] = visti.get(codice, 0) + 1
            if visti[codice] >= conferme:
                return codice
    return None


def decodifica_ean(percorso: str):
    """Cerca un codice EAN/UPC nella foto. Restituisce la stringa di cifre oppure None."""
    img = Image.open(percorso)
    img = ImageOps.exif_transpose(img).convert("L")
    if max(img.size) > 1600:
        img.thumbnail((1600, 1600))
    img = ImageOps.autocontrast(img, cutoff=1)

    for orientamento in (0, 90):
        base = img if orientamento == 0 else img.rotate(90, expand=True)
        for angolo in (0, -3, 3, -6, 6, -10, 10, -15, 15):
            im = base if angolo == 0 else base.rotate(angolo, resample=Image.BILINEAR, expand=True, fillcolor=255)
            codice = _scansiona(im)
            if codice:
                return codice
    return None
