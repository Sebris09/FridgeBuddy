import asyncio

import flet as ft

from ai import descrivi_errore, ricetta
from Lingua import t
from Database import db_ricette, ottieni_prodotti, salva_ricetta, scarica_report
from Tema import bottone_primario, sezione, titolo_pagina


def _campo(label: str) -> ft.TextField:
    return ft.TextField(
        label=label,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
        border_color=ft.Colors.OUTLINE_VARIANT,
        focused_border_color=ft.Colors.PRIMARY,
        border_radius=12,
    )


def pagina_ricetta(page: ft.Page):
    page.title = "FridgeBuddy"

    testo_tipo_piatto = _campo(t("ric_hint_tipo"))
    testo_allergie = _campo(t("ric_hint_allergie"))

    testo_persone = ft.Text("1", size=26, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_PRIMARY_CONTAINER)

    def diminuisci(e):
        valore_attuale = int(testo_persone.value)
        if valore_attuale > 1:
            testo_persone.value = str(valore_attuale - 1)
            page.update()

    def aumenta(e):
        testo_persone.value = str(int(testo_persone.value) + 1)
        page.update()

    counter = ft.Row(
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=16,
        controls=[
            ft.IconButton(icon=ft.Icons.REMOVE_CIRCLE_OUTLINE, icon_size=32, icon_color=ft.Colors.PRIMARY, on_click=diminuisci),
            testo_persone,
            ft.IconButton(icon=ft.Icons.ADD_CIRCLE_OUTLINE, icon_size=32, icon_color=ft.Colors.PRIMARY, on_click=aumenta),
        ],
    )

    testo_tempo = ft.Text(
        t("ric_tempo_max", n=30), size=14, weight=ft.FontWeight.W_500, color=ft.Colors.ON_PRIMARY_CONTAINER
    )

    def aggiorna_tempo(e):
        testo_tempo.value = t("ric_tempo_max", n=int(slider_tempo.value))
        page.update()

    slider_tempo = ft.Slider(
        min=5, max=120, divisions=23, value=30,
        label="{value} min",
        on_change=aggiorna_tempo,
    )

    tipi_diete = ["dieta_vegana", "dieta_vegetariana", "dieta_celiaca", "dieta_senza_lattosio", "dieta_chetogenica"]
    checkbox_diete = [ft.Checkbox(label=t(dieta), value=False) for dieta in tipi_diete]

    contenitore_ricetta = ft.Markdown(selectable=True)
    contenitore_dialog = ft.Container()

    report_scarico_corrente = []
    dati_ricetta_corrente = {"titolo": None, "testo": None}

    def scarica_prodotti(e):
        scarica_report(report_scarico_corrente)

        bottone_scarica.disabled = True
        bottone_scarica.content = ft.Text(t("ric_dispensa_aggiornata"))
        page.update()

    bottone_scarica = ft.FilledButton(
        content=ft.Text(t("ric_togli")),
        icon=ft.Icons.CHECK,
        on_click=scarica_prodotti,
        visible=False,
    )

    def salvataggio(e):
        db_ricette()
        titolo = dati_ricetta_corrente["titolo"]
        testo = dati_ricetta_corrente["testo"]

        if titolo and testo:
            salva_ricetta(titolo, testo, report_scarico_corrente)
            bottone_salva.disabled = True
            bottone_salva.content = ft.Text(t("ric_salvata"))
            page.update()

    bottone_salva = ft.OutlinedButton(
        content=ft.Text(t("ric_salva")),
        icon=ft.Icons.BOOKMARK_BORDER,
        on_click=salvataggio,
        disabled=True,
    )

    def chiudi_dialog(e):
        dialog_ricetta.open = False
        page.update()

    dialog_ricetta = ft.AlertDialog(
        title=ft.Row(controls=[
            ft.Icon(ft.Icons.RESTAURANT_MENU, color=ft.Colors.PRIMARY),
            ft.Text(t("ric_la_tua"), weight=ft.FontWeight.BOLD),
        ]),
        content=contenitore_dialog,
        actions=[ft.TextButton(t("comune_chiudi"), on_click=chiudi_dialog)],
        actions_alignment=ft.MainAxisAlignment.END,
        shape=ft.RoundedRectangleBorder(radius=22),
    )

    async def genera(e):
        nonlocal report_scarico_corrente
        report_scarico_corrente = []
        dati_ricetta_corrente["titolo"] = None
        dati_ricetta_corrente["testo"] = None

        bottone_scarica.visible = False
        bottone_scarica.disabled = False
        bottone_scarica.content = ft.Text(t("ric_togli"))
        bottone_salva.disabled = True
        bottone_salva.content = ft.Text(t("ric_salva"))

        larghezza_schermo = page.width if page.width else 400
        altezza_schermo = page.height if page.height else 600

        contenitore_dialog.width = min(larghezza_schermo * 0.85, 550)
        contenitore_dialog.height = altezza_schermo * 0.65

        contenitore_dialog.content = ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[ft.ProgressRing(), ft.Text(t("ric_generazione"), size=16)],
        )

        if dialog_ricetta not in page.overlay:
            page.overlay.append(dialog_ricetta)

        dialog_ricetta.open = True
        bottone_genera.disabled = True

        page.update()
        await asyncio.sleep(0.1)

        try:
            diete = [cb.label for cb in checkbox_diete if cb.value]
            stringa_dieta = ", ".join(diete)

            tipo_piatto = (testo_tipo_piatto.value or "").strip() or "Qualsiasi"
            allergie = (testo_allergie.value or "").strip()

            numero_persone = int(testo_persone.value)
            tempo = int(slider_tempo.value)

            prodotti = ottieni_prodotti()

            titolo_risposta, risposta_testo, report_scarico = await asyncio.to_thread(
                ricetta,
                prodotti_dispensa=prodotti,
                persone=numero_persone,
                tempo=tempo,
                dieta=stringa_dieta,
                tipo=tipo_piatto,
                allergie=allergie,
            )

            contenitore_ricetta.value = risposta_testo
            report_scarico_corrente = report_scarico

            if titolo_risposta and "Non è possibile creare" not in risposta_testo and t("ric_impossibile") not in risposta_testo:
                dati_ricetta_corrente["titolo"] = titolo_risposta
                dati_ricetta_corrente["testo"] = risposta_testo
                bottone_salva.disabled = False

            azioni_dialog = []
            if report_scarico_corrente:
                bottone_scarica.visible = True
                azioni_dialog.append(bottone_scarica)

            azioni_dialog.append(bottone_salva)
            azioni_dialog.append(ft.TextButton(t("comune_chiudi"), on_click=chiudi_dialog))

            dialog_ricetta.actions = azioni_dialog

        except Exception as err:
            contenitore_ricetta.value = t("ric_errore_gen", e=descrivi_errore(err))
            bottone_salva.disabled = True
            dialog_ricetta.actions = [ft.TextButton(t("comune_chiudi"), on_click=chiudi_dialog)]

        finally:
            contenitore_dialog.content = ft.Column(
                controls=[
                    contenitore_ricetta,
                    ft.Text(t("comune_ia_errori"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
                scroll=ft.ScrollMode.AUTO,
            )
            bottone_genera.disabled = False
            page.update()

    bottone_genera = bottone_primario(t("ric_genera"), genera, icona=ft.Icons.AUTO_AWESOME)
    bottone_genera.style = ft.ButtonStyle(
        shape=ft.RoundedRectangleBorder(radius=16),
        padding=ft.Padding.symmetric(vertical=18),
    )

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                titolo_pagina(ft.Icons.RESTAURANT_MENU_ROUNDED, t("ric_titolo")),
                sezione(t("ric_sez_tipo"), testo_tipo_piatto, ft.Icons.DINNER_DINING_OUTLINED),
                sezione(t("ric_sez_persone"), counter, ft.Icons.GROUP_OUTLINED),
                sezione(t("ric_sez_tempo"), ft.Column(spacing=5, controls=[testo_tempo, slider_tempo]), ft.Icons.TIMER_OUTLINED),
                sezione(t("ric_sez_dieta"), ft.Column(spacing=2, controls=checkbox_diete), ft.Icons.ECO_OUTLINED),
                sezione(t("ric_sez_allergie"), testo_allergie, ft.Icons.HEALTH_AND_SAFETY_OUTLINED),
                ft.Container(
                    margin=ft.Margin.only(left=12, right=12, top=4, bottom=16),
                    content=bottone_genera,
                ),
            ],
        ),
    )
