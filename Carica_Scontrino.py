import asyncio
import os
import tempfile
from datetime import datetime, timedelta

import flet as ft
import flet_camera as fc

from ai import analisi, descrivi_errore, leggi_codice_barre
from Barcode import decodifica_ean
from OpenFoodFacts import ErroreRete, cerca_prodotto
from Lingua import t
from Database import inserisci_prodotto
from Tema import ARANCIO, GRADIENTE_HERO, mostra_snack

GIORNI_SCADENZA_DEFAULT = 7


def carica_scontrino(page: ft.Page):
    page.title = "FridgeBuddy"

    def scadenza_default():
        return datetime.now() + timedelta(days=GIORNI_SCADENZA_DEFAULT)

    data_selezionata = [scadenza_default()]

    mostra_messaggio = lambda testo, tipo="ok": mostra_snack(page, testo, tipo)

    testo_caricamento = ft.Text(
        t("scan_elaborazione"), size=16, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER
    )
    modalita = ["scontrino"]  # "scontrino" oppure "barcode"

    loading_dialog = ft.AlertDialog(
        modal=True,
        content=ft.Container(
            width=280,
            padding=25,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                tight=True,
                spacing=20,
                controls=[
                    ft.ProgressRing(width=50, height=50, stroke_width=4),
                    testo_caricamento,
                ],
            ),
        ),
    )
    page.overlay.append(loading_dialog)

    camera = fc.Camera(expand=True, preview_enabled=True)
    camera_view = None
    camera_pronta = [False]

    camera_status = ft.Text(
        t("scan_avvio"), color=ft.Colors.WHITE, size=15,
        weight=ft.FontWeight.W_500, text_align=ft.TextAlign.CENTER,
    )

    async def elabora_immagine(percorso):
        """Analizza la foto e salva in dispensa gli alimenti riconosciuti. Restituisce (aggiunti, ignorati)."""
        try:
            risultato = await asyncio.to_thread(analisi, percorso)

            for prod in risultato["prodotti"]:
                inserisci_prodotto(
                    nome=prod["nome"],
                    qta=prod["qta"],
                    unita=prod["unita"],
                    data_scadenza=prod["data_scadenza"],
                )

            return len(risultato["prodotti"]), risultato["scartati"]

        finally:
            try:
                if percorso and os.path.exists(percorso):
                    os.remove(percorso)
            except Exception:
                pass

    async def chiudi_camera(e=None):
        camera_pronta[0] = False

        try:
            await camera.pause_preview()
        except Exception:
            pass

        if page.views and page.views[-1] is camera_view:
            page.views.pop()

        page.update()

    async def inizializza_camera():
        try:
            camera_status.value = t("scan_avvio")
            page.update()

            camere = await camera.get_available_cameras()

            if not camere:
                camera_status.value = t("scan_nessuna_camera")
                page.update()
                return False

            camera_scelta = camere[0]

            for cam in camere:
                try:
                    if cam.lens_direction == fc.CameraLensDirection.BACK:
                        camera_scelta = cam
                        break
                except Exception:
                    pass

            await camera.initialize(
                description=camera_scelta,
                resolution_preset=fc.ResolutionPreset.HIGH,
                enable_audio=False,
                image_format_group=fc.ImageFormatGroup.JPEG,
            )

            camera_pronta[0] = True
            camera_status.value = t("scan_inquadra_barcode") if modalita[0] == "barcode" else t("scan_inquadra")
            page.update()
            return True

        except Exception as ex:
            camera_pronta[0] = False
            camera_status.value = t("scan_errore_camera", e=str(ex))
            page.update()
            return False

    async def gestisci_barcode(percorso):
        """Legge il codice a barre dalla foto, cerca il prodotto e apre il modulo precompilato."""
        testo_caricamento.value = t("scan_barcode_ricerca")
        loading_dialog.open = True
        page.update()

        prodotto = None
        codice = None
        try:
            codice = await asyncio.to_thread(decodifica_ean, percorso)
            if not codice:  # ripiego: l'IA legge le cifre sotto le barre (serve la chiave API)
                try:
                    codice = await asyncio.to_thread(leggi_codice_barre, percorso)
                except Exception:
                    codice = None

            if not codice:
                loading_dialog.open = False
                page.update()
                mostra_messaggio(t("scan_barcode_non_letto"), "avviso")
                return

            try:
                prodotto = await asyncio.to_thread(cerca_prodotto, codice)
            except ErroreRete:
                loading_dialog.open = False
                page.update()
                mostra_messaggio(t("scan_barcode_rete"), "errore")
                return
        finally:
            loading_dialog.open = False
            testo_caricamento.value = t("scan_elaborazione")
            try:
                if percorso and os.path.exists(percorso):
                    os.remove(percorso)
            except Exception:
                pass
            page.update()

        # apre il modulo di inserimento già compilato con ciò che è stato trovato
        if prodotto:
            tf_nome.value = prodotto["nome"]
            tf_quantita.value = str(prodotto["qta"])
            dd_unita.value = prodotto["unita"]
            data_selezionata[0] = datetime.now() + timedelta(days=prodotto["giorni"])
            testo_titolo_manuale.value = t("scan_barcode_trovato")
            nota_manuale.visible = True
        else:
            tf_nome.value = ""
            tf_quantita.value = ""
            dd_unita.value = "pz"
            data_selezionata[0] = scadenza_default()
            testo_titolo_manuale.value = t("scan_aggiungi_manuale")
            nota_manuale.visible = False
            mostra_messaggio(t("scan_barcode_sconosciuto", code=codice), "avviso")

        testo_data.value = testo_data_corrente()
        manuale.open = True
        page.update()

    async def scatta_foto(e=None):
        if not camera_pronta[0]:
            mostra_messaggio(t("scan_non_pronta"), "avviso")
            return

        try:
            camera_status.value = t("scan_scatto")
            page.update()

            foto = await camera.take_picture()

            if not foto:
                raise Exception(t("scan_no_immagine"))

            fd, percorso = tempfile.mkstemp(suffix=".jpg")
            os.close(fd)

            with open(percorso, "wb") as f:
                f.write(foto)

            camera_pronta[0] = False

            try:
                await camera.pause_preview()
            except Exception:
                pass

            if page.views and page.views[-1] is camera_view:
                page.views.pop()

            page.update()

            if modalita[0] == "barcode":
                await gestisci_barcode(percorso)
                return

            testo_caricamento.value = t("scan_elaborazione")
            loading_dialog.open = True
            page.update()

            try:
                aggiunti, ignorati = await elabora_immagine(percorso)
            finally:
                loading_dialog.open = False
                page.update()

            if aggiunti == 0:
                mostra_messaggio(
                    t("scan_nessun_alimento"),
                    "avviso",
                )
            else:
                testo = t("scan_aggiunti_1") if aggiunti == 1 else t("scan_aggiunti_n", n=aggiunti)
                if ignorati:
                    testo += t("scan_ignorati_1") if ignorati == 1 else t("scan_ignorati_n", n=ignorati)
                mostra_messaggio(testo, "ok")

        except Exception as ex:
            loading_dialog.open = False
            camera_pronta[0] = False
            page.update()
            mostra_messaggio(f"❌ {descrivi_errore(ex)}", "errore")

    pulsante_chiudi = ft.Container(
        width=48, height=48,
        bgcolor=ft.Colors.BLACK_54,
        border_radius=24,
        alignment=ft.Alignment.CENTER,
        content=ft.IconButton(icon=ft.Icons.CLOSE, icon_color=ft.Colors.WHITE, icon_size=27, on_click=chiudi_camera),
    )

    indicatore = ft.Container(
        padding=ft.Padding(left=18, right=18, top=8, bottom=8),
        bgcolor=ft.Colors.BLACK_54,
        border_radius=20,
        content=ft.Row(
            spacing=8, tight=True,
            controls=[ft.Icon(ft.Icons.RECEIPT_LONG, color=ft.Colors.WHITE, size=18), camera_status],
        ),
    )

    preview_camera = ft.Container(expand=True, bgcolor=ft.Colors.BLACK, alignment=ft.Alignment.CENTER, content=camera)

    header_camera = ft.Container(
        height=75,
        bgcolor=ft.Colors.BLACK,
        padding=ft.Padding(left=15, right=15, top=10, bottom=10),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(t("scan_scatta"), color=ft.Colors.WHITE, size=22, weight=ft.FontWeight.BOLD),
                pulsante_chiudi,
            ],
        ),
    )

    overlay_camera = ft.Container(expand=True, alignment=ft.Alignment.TOP_CENTER, padding=20, content=indicatore)

    area_camera = ft.Container(
        expand=True,
        bgcolor=ft.Colors.BLACK,
        content=ft.Stack(expand=True, controls=[preview_camera, overlay_camera]),
    )

    pulsante_scatto = ft.Container(
        width=82, height=82,
        bgcolor=ft.Colors.WHITE,
        border_radius=41,
        padding=5,
        content=ft.Container(
            bgcolor=ARANCIO,
            border_radius=36,
            alignment=ft.Alignment.CENTER,
            content=ft.IconButton(icon=ft.Icons.PHOTO_CAMERA, icon_color=ft.Colors.WHITE, icon_size=32, on_click=scatta_foto),
        ),
    )

    footer_camera = ft.Container(height=125, bgcolor=ft.Colors.BLACK, alignment=ft.Alignment.CENTER, content=pulsante_scatto)

    camera_view = ft.View(
        route="/camera",
        padding=0,
        bgcolor=ft.Colors.BLACK,
        controls=[header_camera, area_camera, footer_camera],
    )

    async def apri_camera(e=None):
        if camera_pronta[0]:
            return

        page.views.append(camera_view)
        page.update()

        ok = await inizializza_camera()

        if not ok:
            if page.views and page.views[-1] is camera_view:
                page.views.pop()
            page.update()

    async def apri_camera_scontrino(e=None):
        modalita[0] = "scontrino"
        await apri_camera()

    async def apri_camera_barcode(e=None):
        modalita[0] = "barcode"
        await apri_camera()

    # ------------------------------------------------------ inserimento manuale ---
    def testo_data_corrente():
        return t("scan_scadenza", d=data_selezionata[0].strftime("%d/%m/%Y"))

    testo_data = ft.Text(testo_data_corrente(), weight=ft.FontWeight.W_600, color=ft.Colors.PRIMARY)

    def data_cambiata(e):
        if date_picker.value:
            data_selezionata[0] = date_picker.value
            testo_data.value = testo_data_corrente()
            page.update()

    date_picker = ft.DatePicker(
        first_date=datetime.now() - timedelta(days=30),
        last_date=datetime.now() + timedelta(days=365 * 10),
        on_change=data_cambiata,
    )
    page.overlay.append(date_picker)

    def apri_datepicker(e):
        date_picker.open = True
        page.update()

    tf_nome = ft.TextField(
        label=t("scan_nome_prodotto"),
        capitalization=ft.TextCapitalization.SENTENCES,
        border_radius=12,
    )

    tf_quantita = ft.TextField(
        label=t("scan_quantita"),
        keyboard_type=ft.KeyboardType.NUMBER,
        border_radius=12,
        expand=True,
    )

    dd_unita = ft.Dropdown(
        value="pz",
        width=110,
        border_radius=12,
        options=[
            ft.DropdownOption(key="pz", text=t("unita_pezzi")),
            ft.DropdownOption(key="g", text=t("unita_grammi")),
            ft.DropdownOption(key="ml", text="ml"),
        ],
    )

    def salva_manuale(e):
        nome = tf_nome.value.strip() if tf_nome.value else ""

        if not nome:
            mostra_messaggio(t("scan_inserisci_nome"), "avviso")
            return

        try:
            quantita = int((tf_quantita.value or "").strip())
        except (ValueError, TypeError):
            quantita = 1
        if quantita <= 0:
            quantita = 1

        scadenza = data_selezionata[0].strftime("%Y-%m-%d")

        try:
            inserisci_prodotto(nome, quantita, dd_unita.value or "pz", scadenza)

            tf_nome.value = ""
            tf_quantita.value = ""
            dd_unita.value = "pz"
            data_selezionata[0] = scadenza_default()
            testo_data.value = testo_data_corrente()
            manuale.open = False
            page.update()

            mostra_messaggio(t("scan_prodotto_aggiunto"), "ok")

        except Exception as ex:
            mostra_messaggio(t("scan_errore", e=str(ex)), "errore")

    testo_titolo_manuale = ft.Text(t("scan_aggiungi_manuale"), weight=ft.FontWeight.BOLD)
    nota_manuale = ft.Text(
        t("scan_barcode_controlla_data"), size=12, italic=True, color=ft.Colors.PRIMARY, visible=False
    )

    def apri_manuale(e):
        testo_titolo_manuale.value = t("scan_aggiungi_manuale")
        nota_manuale.visible = False
        manuale.open = True
        page.update()

    def chiudi_manuale(e):
        manuale.open = False
        page.update()

    manuale = ft.AlertDialog(
        title=testo_titolo_manuale,
        content=ft.Container(
            width=400,
            content=ft.Column(
                tight=True,
                spacing=12,
                controls=[
                    tf_nome,
                    ft.Row(controls=[tf_quantita, dd_unita], spacing=8),
                    ft.Text(
                        t("scan_hint_unita"),
                        size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    ft.Divider(height=1),
                    ft.TextButton(t("scan_cambia_data"), icon=ft.Icons.CALENDAR_MONTH, on_click=apri_datepicker),
                    testo_data,
                    nota_manuale,
                ],
            ),
        ),
        actions=[
            ft.TextButton(t("comune_annulla"), on_click=chiudi_manuale),
            ft.FilledButton(t("comune_salva"), on_click=salva_manuale),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )
    page.overlay.append(manuale)

    bottone_scontrino = ft.Container(
        expand=True,
        border_radius=24,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=GRADIENTE_HERO,
        ),
        shadow=ft.BoxShadow(blur_radius=16, color=ft.Colors.with_opacity(0.3, ARANCIO), offset=ft.Offset(0, 6)),
        ink=True,
        on_click=apri_camera_scontrino,
        padding=14,
        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.CAMERA_ALT_ROUNDED, size=48, color=ft.Colors.WHITE),
                ft.Text(t("scan_btn_scansiona"), size=20, color=ft.Colors.WHITE,
                        weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                ft.Text(t("scan_btn_scansiona_hint"),
                        size=14, color=ft.Colors.with_opacity(0.75, ft.Colors.WHITE), text_align=ft.TextAlign.CENTER),
            ],
        ),
    )

    bottone_barcode = ft.Container(
        expand=True,
        border_radius=24,
        bgcolor=ft.Colors.PRIMARY_CONTAINER,
        ink=True,
        on_click=apri_camera_barcode,
        padding=14,
        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.QR_CODE_SCANNER_ROUNDED, size=48, color=ft.Colors.ON_PRIMARY_CONTAINER),
                ft.Text(t("scan_btn_barcode"), size=20, color=ft.Colors.ON_PRIMARY_CONTAINER,
                        weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                ft.Text(t("scan_btn_barcode_hint"),
                        size=14, color=ft.Colors.ON_PRIMARY_CONTAINER, text_align=ft.TextAlign.CENTER),
            ],
        ),
    )

    bottone_manuale = ft.Container(
        expand=True,
        border_radius=24,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        border=ft.Border.all(2, ft.Colors.PRIMARY),
        ink=True,
        on_click=apri_manuale,
        padding=14,
        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.EDIT_NOTE_ROUNDED, size=48, color=ft.Colors.PRIMARY),
                ft.Text(t("scan_aggiungi_manuale"), size=20, color=ft.Colors.PRIMARY,
                        weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                ft.Text(t("scan_btn_manuale_hint"),
                        size=14, color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
            ],
        ),
    )

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            spacing=10,
            controls=[
                ft.Container(expand=True, margin=ft.Margin.only(left=12, right=12, top=12), content=bottone_scontrino),
                ft.Container(expand=True, margin=ft.Margin.symmetric(horizontal=12), content=bottone_barcode),
                ft.Container(expand=True, margin=ft.Margin.only(left=12, right=12, bottom=12), content=bottone_manuale),
            ],
        ),
    )
