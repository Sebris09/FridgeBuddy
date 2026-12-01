"""Gestione della lingua dell'app: lettura/salvataggio della scelta e traduzioni."""

import configparser
import os

LINGUE = {
    "it": "Italiano",
    "en": "English",
    "es": "Español",
    "fr": "Français",
    "de": "Deutsch",
}
_ORDINE = ("it", "en", "es", "fr", "de")

# Nome della lingua usato nei prompt dell'IA (le istruzioni all'IA restano in italiano)
NOME_LINGUA_IA = {
    "it": "italiano",
    "en": "inglese",
    "es": "spagnolo",
    "fr": "francese",
    "de": "tedesco",
}

_corrente = ["it"]


def _percorso_config() -> str:
    base_dir = os.getenv("FLET_APP_STORAGE_DATA", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, "Lang.conf")


def leggi_lingua() -> str:
    cfg = configparser.ConfigParser()
    cfg.optionxform = str
    try:
        cfg.read(_percorso_config())
        codice = cfg.get("Lang", "Lang", fallback="it")
    except Exception:
        codice = "it"
    return codice if codice in LINGUE else "it"


def salva_lingua(codice: str) -> None:
    cfg = configparser.ConfigParser()
    cfg.optionxform = str
    cfg["Lang"] = {"Lang": codice if codice in LINGUE else "it"}
    with open(_percorso_config(), "w") as f:
        cfg.write(f)


def imposta_lingua(codice: str) -> None:
    _corrente[0] = codice if codice in LINGUE else "it"


def lingua_corrente() -> str:
    return _corrente[0]


def t(chiave: str, **kw) -> str:
    """Restituisce il testo tradotto nella lingua corrente (ripiega sull'italiano)."""
    voce = _STRINGHE.get(chiave)
    if voce is None:
        return chiave
    testo = voce[_ORDINE.index(_corrente[0])] or voce[0]
    return testo.format(**kw) if kw else testo


# chiave: (it, en, es, fr, de)
_STRINGHE = {
    # ------------------------------------------------------------ comuni ---
    "comune_annulla": ("Annulla", "Cancel", "Cancelar", "Annuler", "Abbrechen"),
    "comune_salva": ("Salva", "Save", "Guardar", "Enregistrer", "Speichern"),
    "comune_chiudi": ("Chiudi", "Close", "Cerrar", "Fermer", "Schließen"),
    "comune_elimina": ("Elimina", "Delete", "Eliminar", "Supprimer", "Löschen"),
    "comune_ia_errori": (
        "L'IA può commettere errori",
        "AI can make mistakes",
        "La IA puede cometer errores",
        "L'IA peut faire des erreurs",
        "KI kann Fehler machen",
    ),
    # --------------------------------------------------------- navigazione ---
    "nav_dispensa": ("Dispensa", "Pantry", "Despensa", "Garde-manger", "Vorrat"),
    "nav_scansiona": ("Scansiona", "Scan", "Escanear", "Scanner", "Scannen"),
    "nav_ricetta": ("Ricetta", "Recipe", "Receta", "Recette", "Rezept"),
    "nav_salvate": ("Salvate", "Saved", "Guardadas", "Enregistrées", "Gespeichert"),
    "nav_home": ("Home", "Home", "Inicio", "Accueil", "Start"),
    # ---------------------------------------------------------------- home ---
    "home_la_tua_dispensa": ("La tua dispensa", "Your pantry", "Tu despensa", "Votre garde-manger", "Dein Vorrat"),
    "home_prodotto": ("prodotto", "product", "producto", "produit", "Produkt"),
    "home_prodotti": ("prodotti", "products", "productos", "produits", "Produkte"),
    "home_in_scadenza": (
        "{n} in scadenza",
        "{n} expiring soon",
        "{n} por caducar",
        "{n} bientôt périmés",
        "{n} laufen bald ab",
    ),
    "home_tutto_ok": (
        "Tutto sotto controllo",
        "All under control",
        "Todo bajo control",
        "Tout est sous contrôle",
        "Alles im Griff",
    ),
    "home_vuota": (
        "La tua dispensa è vuota",
        "Your pantry is empty",
        "Tu despensa está vacía",
        "Votre garde-manger est vide",
        "Dein Vorrat ist leer",
    ),
    "home_vuota_hint": (
        "Scansiona uno scontrino per aggiungere prodotti.",
        "Scan a receipt to add products.",
        "Escanea un ticket para añadir productos.",
        "Scannez un ticket pour ajouter des produits.",
        "Scanne einen Kassenbon, um Produkte hinzuzufügen.",
    ),
    "home_da_consumare": (
        "Da consumare presto",
        "Use soon",
        "Para consumir pronto",
        "À consommer bientôt",
        "Bald verbrauchen",
    ),
    # ------------------------------------------------- scadenze e unità ---
    "scad_scaduto_da": (
        "Scaduto da {n} giorni",
        "Expired {n} days ago",
        "Caducó hace {n} días",
        "Périmé depuis {n} jours",
        "Seit {n} Tagen abgelaufen",
    ),
    "scad_ieri": ("Scaduto ieri", "Expired yesterday", "Caducó ayer", "Périmé hier", "Gestern abgelaufen"),
    "scad_oggi": ("Scade oggi", "Expires today", "Caduca hoy", "Périme aujourd'hui", "Läuft heute ab"),
    "scad_domani": ("Scade domani", "Expires tomorrow", "Caduca mañana", "Périme demain", "Läuft morgen ab"),
    "scad_tra": (
        "Scade tra {n} giorni",
        "Expires in {n} days",
        "Caduca en {n} días",
        "Périme dans {n} jours",
        "Läuft in {n} Tagen ab",
    ),
    "scad_tra_data": (
        "Scade tra {n} giorni ({d})",
        "Expires in {n} days ({d})",
        "Caduca en {n} días ({d})",
        "Périme dans {n} jours ({d})",
        "Läuft in {n} Tagen ab ({d})",
    ),
    "scad_il": ("Scade il {d}", "Expires on {d}", "Caduca el {d}", "Périme le {d}", "Läuft am {d} ab"),
    "unita_pz": ("pz", "pcs", "uds", "pcs", "Stk"),
    "unita_pezzi": ("pezzi", "pieces", "unidades", "pièces", "Stück"),
    "unita_grammi": ("grammi", "grams", "gramos", "grammes", "Gramm"),
    # ------------------------------------------------------------ dispensa ---
    "disp_cerca": (
        "Cerca un prodotto...",
        "Search a product...",
        "Buscar un producto...",
        "Rechercher un produit...",
        "Produkt suchen...",
    ),
    "disp_nessun_risultato": (
        "Nessun prodotto corrisponde alla ricerca",
        "No product matches your search",
        "Ningún producto coincide con la búsqueda",
        "Aucun produit ne correspond à la recherche",
        "Kein Produkt entspricht der Suche",
    ),
    "disp_vuota": (
        "La tua dispensa è vuota, scansiona uno scontrino",
        "Your pantry is empty, scan a receipt",
        "Tu despensa está vacía, escanea un ticket",
        "Votre garde-manger est vide, scannez un ticket",
        "Dein Vorrat ist leer, scanne einen Kassenbon",
    ),
    "disp_n_1": ("{n} prodotto", "{n} product", "{n} producto", "{n} produit", "{n} Produkt"),
    "disp_n_n": ("{n} prodotti", "{n} products", "{n} productos", "{n} produits", "{n} Produkte"),
    "disp_modifica_qta": (
        "Modifica quantità: {nome}",
        "Edit quantity: {nome}",
        "Editar cantidad: {nome}",
        "Modifier la quantité : {nome}",
        "Menge ändern: {nome}",
    ),
    # ------------------------------------------------------------- scansione ---
    "scan_elaborazione": (
        "Immagine in elaborazione...",
        "Processing image...",
        "Procesando la imagen...",
        "Traitement de l'image...",
        "Bild wird verarbeitet...",
    ),
    "scan_avvio": (
        "Avvio fotocamera...",
        "Starting camera...",
        "Iniciando la cámara...",
        "Démarrage de l'appareil photo...",
        "Kamera wird gestartet...",
    ),
    "scan_inquadra": (
        "Inquadra lo scontrino o i prodotti",
        "Frame the receipt or the products",
        "Enfoca el ticket o los productos",
        "Cadrez le ticket ou les produits",
        "Richte die Kamera auf den Kassenbon oder die Produkte",
    ),
    "scan_nessuna_camera": (
        "Nessuna fotocamera disponibile.",
        "No camera available.",
        "Ninguna cámara disponible.",
        "Aucun appareil photo disponible.",
        "Keine Kamera verfügbar.",
    ),
    "scan_errore_camera": (
        "Errore fotocamera:\n{e}",
        "Camera error:\n{e}",
        "Error de cámara:\n{e}",
        "Erreur de l'appareil photo :\n{e}",
        "Kamerafehler:\n{e}",
    ),
    "scan_scatto": ("📸 Scatto...", "📸 Taking photo...", "📸 Capturando...", "📸 Prise de vue...", "📸 Aufnahme..."),
    "scan_non_pronta": (
        "⏳ Fotocamera non ancora pronta.",
        "⏳ Camera not ready yet.",
        "⏳ La cámara aún no está lista.",
        "⏳ L'appareil photo n'est pas encore prêt.",
        "⏳ Kamera noch nicht bereit.",
    ),
    "scan_no_immagine": (
        "La fotocamera non ha restituito l'immagine.",
        "The camera did not return the image.",
        "La cámara no devolvió la imagen.",
        "L'appareil photo n'a pas renvoyé l'image.",
        "Die Kamera hat kein Bild geliefert.",
    ),
    "scan_nessun_alimento": (
        "Nessun alimento riconosciuto: riprova con più luce e inquadrando bene lo scontrino.",
        "No food recognized: try again with more light and frame the receipt well.",
        "No se reconoció ningún alimento: inténtalo de nuevo con más luz y encuadrando bien el ticket.",
        "Aucun aliment reconnu : réessayez avec plus de lumière en cadrant bien le ticket.",
        "Keine Lebensmittel erkannt: versuche es mit mehr Licht und richte die Kamera gut auf den Kassenbon.",
    ),
    "scan_aggiunti_1": (
        "✅ Aggiunto 1 prodotto in dispensa",
        "✅ Added 1 product to the pantry",
        "✅ Añadido 1 producto a la despensa",
        "✅ 1 produit ajouté au garde-manger",
        "✅ 1 Produkt zum Vorrat hinzugefügt",
    ),
    "scan_aggiunti_n": (
        "✅ Aggiunti {n} prodotti in dispensa",
        "✅ Added {n} products to the pantry",
        "✅ Añadidos {n} productos a la despensa",
        "✅ {n} produits ajoutés au garde-manger",
        "✅ {n} Produkte zum Vorrat hinzugefügt",
    ),
    "scan_ignorati_1": (
        " (1 non alimentare ignorato)",
        " (1 non-food item ignored)",
        " (1 artículo no alimentario ignorado)",
        " (1 article non alimentaire ignoré)",
        " (1 Nicht-Lebensmittel ignoriert)",
    ),
    "scan_ignorati_n": (
        " ({n} non alimentari ignorati)",
        " ({n} non-food items ignored)",
        " ({n} artículos no alimentarios ignorados)",
        " ({n} articles non alimentaires ignorés)",
        " ({n} Nicht-Lebensmittel ignoriert)",
    ),
    "scan_scatta": ("Scatta una foto", "Take a photo", "Haz una foto", "Prenez une photo", "Foto aufnehmen"),
    "scan_scadenza": (
        "Scadenza: {d}",
        "Expiry: {d}",
        "Caducidad: {d}",
        "Péremption : {d}",
        "Ablaufdatum: {d}",
    ),
    "scan_nome_prodotto": ("Nome prodotto", "Product name", "Nombre del producto", "Nom du produit", "Produktname"),
    "scan_quantita": ("Quantità", "Quantity", "Cantidad", "Quantité", "Menge"),
    "scan_inserisci_nome": (
        "⚠️ Inserisci il nome del prodotto.",
        "⚠️ Enter the product name.",
        "⚠️ Introduce el nombre del producto.",
        "⚠️ Saisissez le nom du produit.",
        "⚠️ Gib den Produktnamen ein.",
    ),
    "scan_prodotto_aggiunto": (
        "✅ Prodotto aggiunto!",
        "✅ Product added!",
        "✅ ¡Producto añadido!",
        "✅ Produit ajouté !",
        "✅ Produkt hinzugefügt!",
    ),
    "scan_errore": ("❌ Errore: {e}", "❌ Error: {e}", "❌ Error: {e}", "❌ Erreur : {e}", "❌ Fehler: {e}"),
    "scan_aggiungi_manuale": (
        "Aggiungi manualmente",
        "Add manually",
        "Añadir manualmente",
        "Ajouter manuellement",
        "Manuell hinzufügen",
    ),
    "scan_hint_unita": (
        "Scegli pezzi (es. 6 uova) oppure grammi/ml (es. 500 g di pasta).",
        "Choose pieces (e.g. 6 eggs) or grams/ml (e.g. 500 g of pasta).",
        "Elige unidades (p. ej. 6 huevos) o gramos/ml (p. ej. 500 g de pasta).",
        "Choisissez des pièces (ex. 6 œufs) ou des grammes/ml (ex. 500 g de pâtes).",
        "Wähle Stück (z. B. 6 Eier) oder Gramm/ml (z. B. 500 g Nudeln).",
    ),
    "scan_cambia_data": (
        "Cambia data di scadenza",
        "Change expiry date",
        "Cambiar fecha de caducidad",
        "Changer la date de péremption",
        "Ablaufdatum ändern",
    ),
    "scan_btn_scansiona": (
        "Scansiona Scontrino o Prodotti",
        "Scan Receipt or Products",
        "Escanear ticket o productos",
        "Scanner ticket ou produits",
        "Kassenbon oder Produkte scannen",
    ),
    "scan_btn_scansiona_hint": (
        "Apri la fotocamera e fotografa lo scontrino oppure direttamente i prodotti",
        "Open the camera and photograph the receipt or the products directly",
        "Abre la cámara y fotografía el ticket o directamente los productos",
        "Ouvrez l'appareil photo et photographiez le ticket ou directement les produits",
        "Öffne die Kamera und fotografiere den Kassenbon oder direkt die Produkte",
    ),
    "scan_btn_manuale_hint": (
        "Inserisci direttamente un prodotto nella dispensa",
        "Add a product to the pantry directly",
        "Añade un producto directamente a la despensa",
        "Ajoutez un produit directement au garde-manger",
        "Füge ein Produkt direkt zum Vorrat hinzu",
    ),
    # --------------------------------------------------------------- ricetta ---
    "ric_titolo": (
        "Imposta la tua ricetta",
        "Set up your recipe",
        "Configura tu receta",
        "Configurez votre recette",
        "Stelle dein Rezept ein",
    ),
    "ric_hint_tipo": (
        "Es. Pasta, Riso, Secondo...",
        "E.g. Pasta, Rice, Main course...",
        "P. ej. Pasta, Arroz, Segundo plato...",
        "Ex. Pâtes, Riz, Plat principal...",
        "z. B. Nudeln, Reis, Hauptgericht...",
    ),
    "ric_hint_allergie": (
        "Es. Lattosio, Frutta a guscio...",
        "E.g. Lactose, Tree nuts...",
        "P. ej. Lactosa, Frutos secos...",
        "Ex. Lactose, Fruits à coque...",
        "z. B. Laktose, Schalenfrüchte...",
    ),
    "ric_tempo_max": (
        "Tempo massimo: {n} minuti",
        "Maximum time: {n} minutes",
        "Tiempo máximo: {n} minutos",
        "Temps maximum : {n} minutes",
        "Maximale Zeit: {n} Minuten",
    ),
    "ric_sez_tipo": ("Tipo di piatto", "Type of dish", "Tipo de plato", "Type de plat", "Art des Gerichts"),
    "ric_sez_persone": (
        "Numero di persone",
        "Number of people",
        "Número de personas",
        "Nombre de personnes",
        "Anzahl der Personen",
    ),
    "ric_sez_tempo": (
        "Tempo di preparazione",
        "Preparation time",
        "Tiempo de preparación",
        "Temps de préparation",
        "Zubereitungszeit",
    ),
    "ric_sez_dieta": ("Dieta", "Diet", "Dieta", "Régime", "Ernährung"),
    "ric_sez_allergie": ("Allergie", "Allergies", "Alergias", "Allergies", "Allergien"),
    "dieta_vegana": ("Vegana", "Vegan", "Vegana", "Végétalien", "Vegan"),
    "dieta_vegetariana": ("Vegetariana", "Vegetarian", "Vegetariana", "Végétarien", "Vegetarisch"),
    "dieta_celiaca": ("Celiaca", "Gluten-free", "Celíaca", "Sans gluten", "Glutenfrei"),
    "dieta_senza_lattosio": ("Senza Lattosio", "Lactose-free", "Sin lactosa", "Sans lactose", "Laktosefrei"),
    "dieta_chetogenica": ("Chetogenica", "Ketogenic", "Cetogénica", "Cétogène", "Ketogen"),
    "ric_togli": (
        "Togli dalla dispensa",
        "Remove from pantry",
        "Quitar de la despensa",
        "Retirer du garde-manger",
        "Aus dem Vorrat entfernen",
    ),
    "ric_dispensa_aggiornata": (
        "Dispensa aggiornata",
        "Pantry updated",
        "Despensa actualizada",
        "Garde-manger mis à jour",
        "Vorrat aktualisiert",
    ),
    "ric_salva": ("Salva ricetta", "Save recipe", "Guardar receta", "Enregistrer la recette", "Rezept speichern"),
    "ric_salvata": ("Ricetta salvata", "Recipe saved", "Receta guardada", "Recette enregistrée", "Rezept gespeichert"),
    "ric_la_tua": ("La tua ricetta", "Your recipe", "Tu receta", "Votre recette", "Dein Rezept"),
    "ric_generazione": (
        "Generazione ricetta in corso...",
        "Generating recipe...",
        "Generando la receta...",
        "Génération de la recette...",
        "Rezept wird erstellt...",
    ),
    "ric_errore_gen": (
        "Errore durante la generazione della ricetta:\n\n{e}",
        "Error while generating the recipe:\n\n{e}",
        "Error al generar la receta:\n\n{e}",
        "Erreur lors de la génération de la recette :\n\n{e}",
        "Fehler beim Erstellen des Rezepts:\n\n{e}",
    ),
    "ric_genera": ("Genera ricetta", "Generate recipe", "Generar receta", "Générer la recette", "Rezept erstellen"),
    "ric_vuota_msg": (
        "Non ci sono alimenti utilizzabili in dispensa (vuota o tutti scaduti).",
        "There are no usable foods in the pantry (empty or all expired).",
        "No hay alimentos utilizables en la despensa (vacía o todos caducados).",
        "Aucun aliment utilisable dans le garde-manger (vide ou tout est périmé).",
        "Im Vorrat gibt es keine verwendbaren Lebensmittel (leer oder alles abgelaufen).",
    ),
    "ric_impossibile": (
        "Non è possibile creare la ricetta selezionata con i prodotti nella dispensa",
        "It is not possible to create the selected recipe with the products in the pantry",
        "No es posible crear la receta seleccionada con los productos de la despensa",
        "Il n'est pas possible de créer la recette sélectionnée avec les produits du garde-manger",
        "Mit den Produkten im Vorrat lässt sich das gewählte Rezept nicht zubereiten",
    ),
    # ------------------------------------------------------ ricette salvate ---
    "rs_titolo": (
        "Le tue ricette salvate",
        "Your saved recipes",
        "Tus recetas guardadas",
        "Vos recettes enregistrées",
        "Deine gespeicherten Rezepte",
    ),
    "rs_dettaglio": ("Dettaglio ricetta", "Recipe details", "Detalle de la receta", "Détail de la recette", "Rezeptdetails"),
    "rs_vuote": (
        "Non hai ancora salvato nessuna ricetta",
        "You haven't saved any recipes yet",
        "Aún no has guardado ninguna receta",
        "Vous n'avez encore enregistré aucune recette",
        "Du hast noch keine Rezepte gespeichert",
    ),
    "rs_insufficienti": (
        "Prodotti insufficienti in dispensa",
        "Not enough products in the pantry",
        "Productos insuficientes en la despensa",
        "Produits insuffisants dans le garde-manger",
        "Nicht genug Produkte im Vorrat",
    ),
    "rs_disponibili": (
        "Ingredienti disponibili",
        "Ingredients available",
        "Ingredientes disponibles",
        "Ingrédients disponibles",
        "Zutaten verfügbar",
    ),
    "rs_mancano": (
        "Mancano alcuni ingredienti",
        "Some ingredients are missing",
        "Faltan algunos ingredientes",
        "Il manque des ingrédients",
        "Einige Zutaten fehlen",
    ),
    "rs_leggi": ("Leggi ricetta", "Read recipe", "Leer receta", "Lire la recette", "Rezept lesen"),
    "rs_elimina": ("Elimina ricetta", "Delete recipe", "Eliminar receta", "Supprimer la recette", "Rezept löschen"),
    # ----------------------------------------------------------- impostazioni ---
    "imp_titolo": ("Impostazioni", "Settings", "Ajustes", "Paramètres", "Einstellungen"),
    "imp_tema": ("Tema", "Theme", "Tema", "Thème", "Design"),
    "imp_chiaro": ("Chiaro", "Light", "Claro", "Clair", "Hell"),
    "imp_scuro": ("Scuro", "Dark", "Oscuro", "Sombre", "Dunkel"),
    "imp_lingua": ("Lingua", "Language", "Idioma", "Langue", "Sprache"),
    "imp_chiave_api": ("Chiave API", "API key", "Clave API", "Clé API", "API-Schlüssel"),
    "imp_inserisci_api": (
        "Inserisci qui la tua chiave API",
        "Enter your API key here",
        "Introduce aquí tu clave API",
        "Saisissez ici votre clé API",
        "Gib hier deinen API-Schlüssel ein",
    ),
    "imp_api_salvata": (
        "✅ Chiave API salvata",
        "✅ API key saved",
        "✅ Clave API guardada",
        "✅ Clé API enregistrée",
        "✅ API-Schlüssel gespeichert",
    ),
    "imp_errore_salvataggio": (
        "❌ Errore salvataggio: {e}",
        "❌ Save error: {e}",
        "❌ Error al guardar: {e}",
        "❌ Erreur d'enregistrement : {e}",
        "❌ Fehler beim Speichern: {e}",
    ),
    "imp_tema_errore": (
        "❌ Tema non salvato: {e}",
        "❌ Theme not saved: {e}",
        "❌ Tema no guardado: {e}",
        "❌ Thème non enregistré : {e}",
        "❌ Design nicht gespeichert: {e}",
    ),
    "imp_come_api": (
        "Come creare la tua API",
        "How to create your API key",
        "Cómo crear tu clave API",
        "Comment créer votre clé API",
        "So erstellst du deinen API-Schlüssel",
    ),
    "imp_guida_api": (
        "Accedi a Google AI Studio\nVai sul sito di Google AI Studio ed effettua l'accesso con il tuo account Google.\n\n"
        "Apri la sezione Chiavi API\nNel menu laterale a sinistra, clicca sulla voce Chiavi API.\n\n"
        "Crea la chiave\nClicca sul pulsante Create chiave API. Scegli se associarla a un progetto esistente o a un nuovo progetto predefinito.\n\n"
        "Copia e salva\nCopia la stringa generata e salvala dentro FridgeBuddy.\n\n"
        "Sicurezza\nTratta la chiave API come una password. Non condividerla pubblicamente.\n"
        "La tua chiave API viene salvata solamente in locale sul tuo dispositivo.",
        "Open Google AI Studio\nGo to the Google AI Studio website and sign in with your Google account.\n\n"
        "Open the API keys section\nIn the left-hand menu, click API keys.\n\n"
        "Create the key\nClick Create API key. Choose whether to link it to an existing project or to a new default project.\n\n"
        "Copy and save\nCopy the generated string and save it inside FridgeBuddy.\n\n"
        "Security\nTreat the API key like a password. Do not share it publicly.\n"
        "Your API key is stored only locally on your device.",
        "Accede a Google AI Studio\nVe al sitio de Google AI Studio e inicia sesión con tu cuenta de Google.\n\n"
        "Abre la sección de claves API\nEn el menú lateral izquierdo, haz clic en Claves API.\n\n"
        "Crea la clave\nHaz clic en Crear clave API. Elige si asociarla a un proyecto existente o a un nuevo proyecto predeterminado.\n\n"
        "Copia y guarda\nCopia la cadena generada y guárdala dentro de FridgeBuddy.\n\n"
        "Seguridad\nTrata la clave API como una contraseña. No la compartas públicamente.\n"
        "Tu clave API se guarda solo de forma local en tu dispositivo.",
        "Accédez à Google AI Studio\nRendez-vous sur le site de Google AI Studio et connectez-vous avec votre compte Google.\n\n"
        "Ouvrez la section Clés API\nDans le menu latéral à gauche, cliquez sur Clés API.\n\n"
        "Créez la clé\nCliquez sur Créer une clé API. Choisissez de l'associer à un projet existant ou à un nouveau projet par défaut.\n\n"
        "Copiez et enregistrez\nCopiez la chaîne générée et enregistrez-la dans FridgeBuddy.\n\n"
        "Sécurité\nTraitez la clé API comme un mot de passe. Ne la partagez pas publiquement.\n"
        "Votre clé API est enregistrée uniquement en local sur votre appareil.",
        "Öffne Google AI Studio\nGehe auf die Website von Google AI Studio und melde dich mit deinem Google-Konto an.\n\n"
        "Öffne den Bereich API-Schlüssel\nKlicke im Menü links auf API-Schlüssel.\n\n"
        "Erstelle den Schlüssel\nKlicke auf API-Schlüssel erstellen. Wähle, ob er mit einem bestehenden oder einem neuen Standardprojekt verknüpft werden soll.\n\n"
        "Kopieren und speichern\nKopiere die erzeugte Zeichenfolge und speichere sie in FridgeBuddy.\n\n"
        "Sicherheit\nBehandle den API-Schlüssel wie ein Passwort. Teile ihn nicht öffentlich.\n"
        "Dein API-Schlüssel wird nur lokal auf deinem Gerät gespeichert.",
    ),
    # ------------------------------------------------------------ errori IA ---
    "err_chiave_mancante": (
        "Chiave API mancante: inseriscila in Impostazioni.",
        "API key missing: enter it in Settings.",
        "Falta la clave API: introdúcela en Ajustes.",
        "Clé API manquante : saisissez-la dans les Paramètres.",
        "API-Schlüssel fehlt: Gib ihn in den Einstellungen ein.",
    ),
    "err_chiave_non_valida": (
        "Chiave API non valida: controllala in Impostazioni.",
        "Invalid API key: check it in Settings.",
        "Clave API no válida: revísala en Ajustes.",
        "Clé API invalide : vérifiez-la dans les Paramètres.",
        "Ungültiger API-Schlüssel: Prüfe ihn in den Einstellungen.",
    ),
    "err_limite": (
        "Limite di richieste IA raggiunto: riprova tra qualche minuto.",
        "AI request limit reached: try again in a few minutes.",
        "Límite de solicitudes de IA alcanzado: inténtalo de nuevo en unos minutos.",
        "Limite de requêtes IA atteinte : réessayez dans quelques minutes.",
        "KI-Anfragelimit erreicht: Versuche es in ein paar Minuten erneut.",
    ),
    "err_sovraccarico": (
        "Il servizio IA è momentaneamente sovraccarico: riprova tra poco.",
        "The AI service is temporarily overloaded: try again shortly.",
        "El servicio de IA está temporalmente sobrecargado: inténtalo de nuevo en breve.",
        "Le service IA est momentanément surchargé : réessayez dans un instant.",
        "Der KI-Dienst ist vorübergehend überlastet: Versuche es gleich noch einmal.",
    ),
    "err_rete": (
        "Impossibile contattare l'IA: controlla la connessione internet.",
        "Unable to reach the AI: check your internet connection.",
        "No se puede contactar con la IA: revisa tu conexión a internet.",
        "Impossible de contacter l'IA : vérifiez votre connexion internet.",
        "KI nicht erreichbar: Prüfe deine Internetverbindung.",
    ),
    "err_generico": ("Errore IA: {e}", "AI error: {e}", "Error de IA: {e}", "Erreur IA : {e}", "KI-Fehler: {e}"),
}

_STRINGHE.update({
    # ------------------------------------------------- home: prodotti scaduti ---
    "home_scaduti_titolo": (
        "Prodotti scaduti ({n})",
        "Expired products ({n})",
        "Productos caducados ({n})",
        "Produits périmés ({n})",
        "Abgelaufene Produkte ({n})",
    ),
    "home_scaduti_elimina": ("Elimina tutti", "Delete all", "Eliminar todos", "Tout supprimer", "Alle löschen"),
    "home_scaduti_eliminati": (
        "Prodotti scaduti eliminati: {n}",
        "Expired products deleted: {n}",
        "Productos caducados eliminados: {n}",
        "Produits périmés supprimés : {n}",
        "Abgelaufene Produkte gelöscht: {n}",
    ),
    "home_scaduti_altri": ("+{n} altri", "+{n} more", "+{n} más", "+{n} autres", "+{n} weitere"),
    # --------------------------------------------------- home: spreco evitato ---
    "home_spreco_titolo": (
        "Spreco evitato",
        "Waste avoided",
        "Desperdicio evitado",
        "Gaspillage évité",
        "Verschwendung vermieden",
    ),
    "home_spreco_sub": ("Ultimi 7 giorni", "Last 7 days", "Últimos 7 días", "7 derniers jours", "Letzte 7 Tage"),
    "home_spreco_msg_1": (
        "Questa settimana hai consumato 1 prodotto prima della scadenza",
        "This week you used 1 product before it expired",
        "Esta semana has consumido 1 producto antes de que caducara",
        "Cette semaine, vous avez consommé 1 produit avant sa péremption",
        "Diese Woche hast du 1 Produkt vor dem Ablauf verbraucht",
    ),
    "home_spreco_msg_n": (
        "Questa settimana hai consumato {n} prodotti prima della scadenza",
        "This week you used {n} products before they expired",
        "Esta semana has consumido {n} productos antes de que caducaran",
        "Cette semaine, vous avez consommé {n} produits avant leur péremption",
        "Diese Woche hast du {n} Produkte vor dem Ablauf verbraucht",
    ),
    "home_spreco_zero": (
        "Negli ultimi 7 giorni nessun prodotto è stato consumato in tempo",
        "No products were used in time over the last 7 days",
        "En los últimos 7 días ningún producto se consumió a tiempo",
        "Aucun produit n'a été consommé à temps ces 7 derniers jours",
        "In den letzten 7 Tagen wurde kein Produkt rechtzeitig verbraucht",
    ),
    "home_spreco_vuoto": (
        "Ancora nessun dato: i prodotti che finisci o butti compariranno qui.",
        "No data yet: products you finish or throw away will appear here.",
        "Aún no hay datos: aquí aparecerán los productos que termines o tires.",
        "Pas encore de données : les produits que vous finissez ou jetez apparaîtront ici.",
        "Noch keine Daten: Produkte, die du aufbrauchst oder wegwirfst, erscheinen hier.",
    ),
    "home_spreco_ok": (
        "finiti in tempo",
        "used in time",
        "consumidos a tiempo",
        "consommés à temps",
        "rechtzeitig verbraucht",
    ),
    "home_spreco_buttati": (
        "scaduti buttati",
        "expired and thrown away",
        "caducados tirados",
        "périmés jetés",
        "abgelaufen weggeworfen",
    ),
    # ------------------------------------------------ home: cosa cucino stasera ---
    "home_sera_titolo": (
        "Cosa cucino stasera?",
        "What shall I cook tonight?",
        "¿Qué cocino esta noche?",
        "Que cuisiner ce soir ?",
        "Was koche ich heute Abend?",
    ),
    "home_sera_hint": (
        "Un'idea al giorno con ciò che hai in dispensa, partendo da quello che scade prima.",
        "One idea a day with what you have in the pantry, starting from what expires first.",
        "Una idea al día con lo que tienes en la despensa, empezando por lo que caduca antes.",
        "Une idée par jour avec ce que vous avez en réserve, en commençant par ce qui périme en premier.",
        "Eine Idee pro Tag mit dem, was im Vorrat ist – zuerst, was früher abläuft.",
    ),
    "home_sera_btn": (
        "Suggeriscimi un'idea",
        "Suggest an idea",
        "Sugiéreme una idea",
        "Proposez-moi une idée",
        "Gib mir eine Idee",
    ),
    "home_sera_cambia": ("Cambia idea", "Another idea", "Otra idea", "Autre idée", "Andere Idee"),
    "home_sera_vedi": ("Vedi ricetta", "View recipe", "Ver receta", "Voir la recette", "Rezept ansehen"),
    "home_sera_usa": (
        "Usa: {lista}",
        "Uses: {lista}",
        "Usa: {lista}",
        "Utilise : {lista}",
        "Verwendet: {lista}",
    ),
    "home_sera_attendi": (
        "Sto pensando a un'idea...",
        "Thinking of an idea...",
        "Pensando en una idea...",
        "Je réfléchis à une idée...",
        "Ich überlege mir eine Idee...",
    ),
    # --------------------------------------------------- home: lista della spesa ---
    "home_spesa_titolo": (
        "Lista della spesa",
        "Shopping list",
        "Lista de la compra",
        "Liste de courses",
        "Einkaufsliste",
    ),
    "home_spesa_hint": (
        "Aggiungi un articolo...",
        "Add an item...",
        "Añade un artículo...",
        "Ajouter un article...",
        "Artikel hinzufügen...",
    ),
    "home_spesa_vuota": (
        "La lista è vuota: i prodotti che finisci compariranno qui da soli.",
        "The list is empty: products you finish will show up here on their own.",
        "La lista está vacía: los productos que termines aparecerán aquí solos.",
        "La liste est vide : les produits que vous finissez apparaîtront ici automatiquement.",
        "Die Liste ist leer: Produkte, die du aufbrauchst, erscheinen hier automatisch.",
    ),
    "home_spesa_condividi": ("Condividi", "Share", "Compartir", "Partager", "Teilen"),
    "home_spesa_rimuovi": (
        "Rimuovi spuntati",
        "Remove checked",
        "Quitar marcados",
        "Retirer les cochés",
        "Erledigte entfernen",
    ),
    "home_spesa_copiata": (
        "Lista copiata negli appunti",
        "List copied to clipboard",
        "Lista copiada al portapapeles",
        "Liste copiée dans le presse-papiers",
        "Liste in die Zwischenablage kopiert",
    ),
    "home_consiglio_titolo": ("Consiglio del giorno", "Tip of the day", "Consejo del día", "Astuce du jour", "Tipp des Tages"),
    # ----------------------------------------------------- scanner codice a barre ---
    "scan_btn_barcode": (
        "Scansiona codice a barre",
        "Scan barcode",
        "Escanear código de barras",
        "Scanner un code-barres",
        "Barcode scannen",
    ),
    "scan_btn_barcode_hint": (
        "Inquadra il codice di un prodotto e lo aggiungo",
        "Frame a product's barcode and I'll add it",
        "Enfoca el código de un producto y lo añado",
        "Cadrez le code d'un produit et je l'ajoute",
        "Richte die Kamera auf den Barcode eines Produkts, ich füge es hinzu",
    ),
    "scan_inquadra_barcode": (
        "Inquadra il codice a barre",
        "Frame the barcode",
        "Enfoca el código de barras",
        "Cadrez le code-barres",
        "Richte die Kamera auf den Barcode",
    ),
    "scan_barcode_ricerca": (
        "Cerco il prodotto...",
        "Looking up the product...",
        "Buscando el producto...",
        "Recherche du produit...",
        "Produkt wird gesucht...",
    ),
    "scan_barcode_non_letto": (
        "Codice a barre non letto: avvicinati, tieni fermo il telefono e riprova.",
        "Barcode not read: move closer, hold the phone steady and try again.",
        "Código de barras no leído: acércate, mantén quieto el móvil e inténtalo de nuevo.",
        "Code-barres non lu : rapprochez-vous, gardez le téléphone stable et réessayez.",
        "Barcode nicht gelesen: Geh näher heran, halte das Handy ruhig und versuche es erneut.",
    ),
    "scan_barcode_trovato": (
        "Prodotto riconosciuto",
        "Product recognized",
        "Producto reconocido",
        "Produit reconnu",
        "Produkt erkannt",
    ),
    "scan_barcode_sconosciuto": (
        "Codice {code} non trovato nel database: inserisci i dati a mano.",
        "Code {code} not found in the database: enter the details manually.",
        "Código {code} no encontrado en la base de datos: introduce los datos a mano.",
        "Code {code} introuvable dans la base : saisissez les données à la main.",
        "Code {code} nicht in der Datenbank gefunden: Gib die Daten von Hand ein.",
    ),
    "scan_barcode_rete": (
        "Impossibile contattare il database dei prodotti: controlla la connessione.",
        "Unable to reach the product database: check your connection.",
        "No se puede contactar con la base de datos de productos: revisa tu conexión.",
        "Impossible de joindre la base de produits : vérifiez votre connexion.",
        "Produktdatenbank nicht erreichbar: Prüfe deine Verbindung.",
    ),
    "scan_barcode_controlla_data": (
        "Controlla la data di scadenza stampata sulla confezione.",
        "Check the expiry date printed on the package.",
        "Revisa la fecha de caducidad impresa en el envase.",
        "Vérifiez la date de péremption imprimée sur l'emballage.",
        "Prüfe das auf der Verpackung aufgedruckte Ablaufdatum.",
    ),
    # --------------------------------------------------- consigli del giorno ---
    "consiglio_1": (
        "Il basilico non ama il frigo: tienilo a temperatura ambiente con gli steli in un bicchiere d'acqua. Prezzemolo e coriandolo invece stanno bene in frigo, sempre con gli steli in acqua.",
        "Basil doesn't like the fridge: keep it at room temperature with the stems in a glass of water. Parsley and coriander do fine in the fridge, also with the stems in water.",
        "A la albahaca no le gusta la nevera: tenla a temperatura ambiente con los tallos en un vaso de agua. El perejil y el cilantro, en cambio, aguantan bien en la nevera, también con los tallos en agua.",
        "Le basilic n'aime pas le frigo : gardez-le à température ambiante, les tiges dans un verre d'eau. Le persil et la coriandre se conservent bien au frais, eux aussi les tiges dans l'eau.",
        "Basilikum mag den Kühlschrank nicht: Bewahre ihn bei Zimmertemperatur auf, die Stiele in einem Glas Wasser. Petersilie und Koriander halten sich dagegen gut im Kühlschrank, ebenfalls mit den Stielen im Wasser.",
    ),
    "consiglio_2": (
        "Tieni le patate in un luogo fresco, buio e asciutto, e separate dalle cipolle: vicine, germogliano più in fretta.",
        "Keep potatoes somewhere cool, dark and dry, away from onions: stored together, they sprout faster.",
        "Guarda las patatas en un lugar fresco, oscuro y seco, separadas de las cebollas: juntas, brotan más rápido.",
        "Conservez les pommes de terre au frais, au sec et à l'abri de la lumière, loin des oignons : ensemble, elles germent plus vite.",
        "Lagere Kartoffeln kühl, dunkel und trocken, getrennt von Zwiebeln: Zusammen keimen sie schneller.",
    ),
    "consiglio_3": (
        "Banane troppo mature? Sbucciale, tagliale a pezzi e congelale: sono perfette per frullati e dolci.",
        "Bananas too ripe? Peel them, cut them into pieces and freeze them: perfect for smoothies and baking.",
        "¿Plátanos demasiado maduros? Pélalos, córtalos en trozos y congélalos: son perfectos para batidos y postres.",
        "Des bananes trop mûres ? Épluchez-les, coupez-les en morceaux et congelez-les : parfaites pour les smoothies et les gâteaux.",
        "Bananen zu reif? Schäle sie, schneide sie in Stücke und friere sie ein: ideal für Smoothies und Kuchen.",
    ),
    "consiglio_4": (
        "Il pane si congela bene a fette: ne tiri fuori solo quante ne servono e le scaldi nel tostapane.",
        "Bread freezes well in slices: take out only what you need and heat it in the toaster.",
        "El pan se congela bien en rebanadas: sacas solo las que necesitas y las calientas en la tostadora.",
        "Le pain se congèle bien en tranches : sortez seulement celles dont vous avez besoin et réchauffez-les au grille-pain.",
        "Brot lässt sich scheibenweise gut einfrieren: Nimm nur heraus, was du brauchst, und wärme es im Toaster auf.",
    ),
    "consiglio_5": (
        "Dopo l'apertura, tieni il latte nella parte interna del frigo e non nello sportello: lì la temperatura cambia spesso.",
        "Once opened, keep milk toward the back of the fridge rather than in the door, where the temperature changes often.",
        "Una vez abierta, guarda la leche en el interior de la nevera y no en la puerta, donde la temperatura cambia a menudo.",
        "Une fois ouvert, gardez le lait à l'intérieur du frigo et non dans la porte, où la température varie souvent.",
        "Bewahre geöffnete Milch im Inneren des Kühlschranks statt in der Tür auf, wo die Temperatur oft schwankt.",
    ),
    "consiglio_6": (
        "Metti carne e pesce crudi sul ripiano più basso del frigo, dentro un contenitore: così non gocciolano sugli altri alimenti.",
        "Put raw meat and fish on the bottom shelf of the fridge, in a container, so they can't drip onto other food.",
        "Coloca la carne y el pescado crudos en la balda más baja de la nevera, dentro de un recipiente, para que no goteen sobre otros alimentos.",
        "Rangez la viande et le poisson crus sur l'étagère du bas du frigo, dans un récipient, pour qu'ils ne gouttent pas sur les autres aliments.",
        "Lege rohes Fleisch und rohen Fisch in einer Dose auf die unterste Ablage des Kühlschranks, damit nichts auf andere Lebensmittel tropft.",
    ),
    "consiglio_7": (
        "“Da consumarsi entro” è una scadenza di sicurezza: dopo non si mangia. “Da consumarsi preferibilmente entro” riguarda la qualità: spesso il prodotto è ancora buono.",
        "“Use by” is a safety date: don't eat the food after it. “Best before” is about quality: the product is often still fine.",
        "«Fecha de caducidad» es un límite de seguridad: después no se come. «Consumir preferentemente antes de» se refiere a la calidad: el producto suele estar todavía bien.",
        "« À consommer jusqu'au » est une date de sécurité : au-delà, on ne mange pas. « À consommer de préférence avant » concerne la qualité : le produit est souvent encore bon.",
        "„Verbrauchsdatum“ ist eine Sicherheitsgrenze: Danach isst man das Lebensmittel nicht mehr. „Mindesthaltbar bis“ betrifft die Qualität: Das Produkt ist oft noch gut.",
    ),
    "consiglio_8": (
        "Gli avanzi vanno in frigo entro un paio d'ore dalla cottura e consumati in 3-4 giorni.",
        "Put leftovers in the fridge within a couple of hours of cooking and eat them within 3-4 days.",
        "Guarda las sobras en la nevera en un par de horas tras cocinarlas y consúmelas en 3-4 días.",
        "Mettez les restes au frigo dans les deux heures après la cuisson et consommez-les en 3 à 4 jours.",
        "Stelle Reste innerhalb von etwa zwei Stunden nach dem Kochen in den Kühlschrank und iss sie innerhalb von 3–4 Tagen.",
    ),
    "consiglio_9": (
        "Mele e banane emettono etilene, un gas che fa maturare in fretta la frutta e la verdura vicine: tienile separate dal resto.",
        "Apples and bananas give off ethylene, a gas that ripens nearby fruit and vegetables faster: keep them apart from the rest.",
        "Las manzanas y los plátanos emiten etileno, un gas que madura más rápido la fruta y la verdura cercanas: guárdalas aparte.",
        "Les pommes et les bananes émettent de l'éthylène, un gaz qui fait mûrir plus vite les fruits et légumes voisins : gardez-les à part.",
        "Äpfel und Bananen setzen Ethylen frei, ein Gas, das Obst und Gemüse in der Nähe schneller reifen lässt: Lagere sie getrennt vom Rest.",
    ),
    "consiglio_10": (
        "Per far durare di più l'insalata, metti nel contenitore un foglio di carta assorbente: assorbe l'umidità che la fa appassire.",
        "To keep salad fresh longer, put a sheet of paper towel in the container: it absorbs the moisture that makes it wilt.",
        "Para que la ensalada dure más, pon una hoja de papel de cocina en el recipiente: absorbe la humedad que la marchita.",
        "Pour que la salade se conserve plus longtemps, glissez une feuille de papier absorbant dans la boîte : elle absorbe l'humidité qui la fait flétrir.",
        "Damit Salat länger frisch bleibt, lege ein Blatt Küchenpapier in die Dose: Es nimmt die Feuchtigkeit auf, die ihn welk macht.",
    ),
    "consiglio_11": (
        "I pomodori maturi stanno meglio a temperatura ambiente: in frigo perdono sapore e consistenza.",
        "Ripe tomatoes are better at room temperature: in the fridge they lose flavor and texture.",
        "Los tomates maduros están mejor a temperatura ambiente: en la nevera pierden sabor y textura.",
        "Les tomates mûres se gardent mieux à température ambiante : au frigo, elles perdent saveur et texture.",
        "Reife Tomaten halten sich bei Zimmertemperatur besser: Im Kühlschrank verlieren sie Geschmack und Konsistenz.",
    ),
    "consiglio_12": (
        "Il riso cotto va raffreddato in fretta e messo in frigo: lasciato a lungo a temperatura ambiente può diventare rischioso.",
        "Cooked rice should be cooled quickly and refrigerated: left out for long at room temperature, it can become unsafe.",
        "El arroz cocido debe enfriarse rápido y guardarse en la nevera: si se deja mucho tiempo a temperatura ambiente, puede ser peligroso.",
        "Le riz cuit doit être refroidi rapidement et mis au frigo : laissé longtemps à température ambiante, il peut devenir risqué.",
        "Gekochter Reis sollte schnell abgekühlt und in den Kühlschrank gestellt werden: Lange bei Zimmertemperatur kann er gesundheitsschädlich werden.",
    ),
})

NUMERO_CONSIGLI = 12


def consiglio_del_giorno() -> str:
    """Un consiglio di conservazione diverso ogni giorno, a rotazione."""
    from datetime import date

    return t(f"consiglio_{date.today().toordinal() % NUMERO_CONSIGLI + 1}")


# controllo di coerenza: ogni voce deve avere una traduzione per ognuna delle lingue
for _chiave, _voce in _STRINGHE.items():
    assert len(_voce) == len(_ORDINE), f"Traduzioni incomplete per '{_chiave}'"
