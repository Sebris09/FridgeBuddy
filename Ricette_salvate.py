import flet as ft

from Lingua import t
from Database import (
    db_ricette,
    elimina_ricetta,
    ottieni_prodotti,
    ottieni_ricette,
    ricetta_realizzabile,
    scarica_report,
)
from Tema import card, pannello, titolo_pagina


def ricette_salvate(page: ft.Page):
    page.title = "FridgeBuddy"

    db_ricette()

    contenitore_ricetta = ft.Markdown(selectable=True)
    report_scarico_corrente = []

    def scarica(e):
        scarica_report(report_scarico_corrente)

        bottone_scarica.disabled = True
        page.update()
        ricarica_lista()

    bottone_scarica = ft.FilledButton(
        content=ft.Text(t("ric_togli")),
        icon=ft.Icons.CHECK,
        on_click=scarica,
        visible=False,
    )

    def chiudi_dialog(e):
        dialog.open = False
        page.update()

    dialog = ft.AlertDialog(
        title=ft.Row(controls=[
            ft.Icon(ft.Icons.RESTAURANT_MENU, color=ft.Colors.PRIMARY),
            ft.Text(t("rs_dettaglio"), weight=ft.FontWeight.BOLD),
        ]),
        content=ft.Container(
            content=ft.Column(
                controls=[
                    contenitore_ricetta,
                    ft.Text(t("comune_ia_errori"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
                scroll=ft.ScrollMode.AUTO,
            ),
            width=450, height=350,
        ),
        actions=[bottone_scarica, ft.TextButton(t("comune_chiudi"), on_click=chiudi_dialog)],
        actions_alignment=ft.MainAxisAlignment.END,
        shape=ft.RoundedRectangleBorder(radius=22),
    )

    def stato_vuoto():
        return ft.Container(
            padding=30,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.MENU_BOOK_OUTLINED, size=50, color=ft.Colors.PRIMARY),
                    ft.Text(
                        t("rs_vuote"),
                        size=16,
                        weight=ft.FontWeight.W_600,
                        color=ft.Colors.ON_PRIMARY_CONTAINER,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
        )

    def ricarica_lista():
        ricette_agg = ottieni_ricette()
        colonna_ricette.controls = [crea_card(r) for r in ricette_agg] if ricette_agg else [stato_vuoto()]
        page.update()

    def elimina(e, id_ricetta):
        elimina_ricetta(id_ricetta)
        ricarica_lista()

    def apri_ricetta(e, testo_ricetta, report_scarico):
        nonlocal report_scarico_corrente
        contenitore_ricetta.value = testo_ricetta
        report_scarico_corrente = report_scarico or []

        disponibile = ricetta_realizzabile(report_scarico_corrente)

        bottone_scarica.visible = bool(report_scarico_corrente)
        bottone_scarica.disabled = not disponibile
        bottone_scarica.content = ft.Text(
            t("ric_togli") if disponibile else t("rs_insufficienti")
        )

        if dialog not in page.overlay:
            page.overlay.append(dialog)

        dialog.open = True
        page.update()

    def crea_card(ricetta):
        id_ricetta = ricetta["id"]
        is_disponibile = ricetta_realizzabile(ricetta.get("report_scarico", []))

        icona_stato = ft.Icon(
            ft.Icons.CHECK_CIRCLE_OUTLINE if is_disponibile else ft.Icons.SHOPPING_BASKET_OUTLINED,
            size=16,
            color=ft.Colors.PRIMARY if is_disponibile else ft.Colors.ON_SURFACE_VARIANT,
        )
        testo_stato = ft.Text(
            t("rs_disponibili") if is_disponibile else t("rs_mancano"),
            size=12,
            color=ft.Colors.ON_SURFACE_VARIANT,
        )

        return card(
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.MENU_BOOK_ROUNDED,
                        icon_color=ft.Colors.PRIMARY,
                        style=ft.ButtonStyle(
                            bgcolor=ft.Colors.PRIMARY_CONTAINER,
                            shape=ft.RoundedRectangleBorder(radius=10),
                        ),
                        tooltip=t("rs_leggi"),
                        on_click=lambda e, r=ricetta: apri_ricetta(e, r["testo_ricetta"], r.get("report_scarico")),
                    ),
                    ft.Column(
                        expand=True,
                        spacing=3,
                        controls=[
                            ft.Text(ricetta["titolo"], weight=ft.FontWeight.BOLD, size=15),
                            ft.Row(spacing=4, controls=[icona_stato, testo_stato]),
                        ],
                    ),
                    ft.IconButton(
                        icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                        icon_color=ft.Colors.ERROR,
                        style=ft.ButtonStyle(
                            bgcolor=ft.Colors.ERROR_CONTAINER,
                            shape=ft.RoundedRectangleBorder(radius=10),
                        ),
                        tooltip=t("rs_elimina"),
                        on_click=lambda e: elimina(e, id_ricetta),
                    ),
                ],
            ),
            sfondo=ft.Colors.SURFACE_CONTAINER_LOWEST if is_disponibile else ft.Colors.SURFACE_CONTAINER_HIGHEST,
        )

    ricette_iniziali = ottieni_ricette()

    colonna_ricette = ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        scroll=ft.ScrollMode.AUTO,
        spacing=8,
        controls=[crea_card(r) for r in ricette_iniziali] if ricette_iniziali else [stato_vuoto()],
    )

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                titolo_pagina(ft.Icons.MENU_BOOK_ROUNDED, t("rs_titolo")),
                pannello(colonna_ricette, expand=True),
            ],
        ),
    )
