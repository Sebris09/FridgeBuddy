"""Dialoghi riutilizzabili tra più schermate."""

import flet as ft

from Database import db_ricette, ricetta_realizzabile, salva_ricetta, scarica_report
from Lingua import t


def apri_dialog_ricetta(page: ft.Page, titolo: str, testo: str, report: list, on_modifica=None) -> None:
    """Mostra una ricetta con i pulsanti 'Togli dalla dispensa' e 'Salva ricetta'.
    on_modifica viene chiamata quando la dispensa cambia (per aggiornare la schermata sotto)."""
    report = report or []
    disponibile = ricetta_realizzabile(report)

    def chiudi(e=None):
        dialog.open = False
        page.update()

    def scarica(e):
        scarica_report(report)
        bottone_scarica.disabled = True
        bottone_scarica.content = ft.Text(t("ric_dispensa_aggiornata"))
        page.update()
        if on_modifica:
            on_modifica()

    def salva(e):
        db_ricette()
        salva_ricetta(titolo, testo, report)
        bottone_salva.disabled = True
        bottone_salva.content = ft.Text(t("ric_salvata"))
        page.update()

    bottone_scarica = ft.FilledButton(
        content=ft.Text(t("ric_togli") if disponibile else t("rs_insufficienti")),
        icon=ft.Icons.CHECK,
        on_click=scarica,
        disabled=not disponibile,
        visible=bool(report),
    )
    bottone_salva = ft.OutlinedButton(
        content=ft.Text(t("ric_salva")),
        icon=ft.Icons.BOOKMARK_BORDER,
        on_click=salva,
    )

    larghezza = min((page.width or 400) * 0.85, 550)
    altezza = (page.height or 600) * 0.6

    dialog = ft.AlertDialog(
        title=ft.Row(
            controls=[
                ft.Icon(ft.Icons.RESTAURANT_MENU, color=ft.Colors.PRIMARY),
                ft.Text(t("ric_la_tua"), weight=ft.FontWeight.BOLD),
            ]
        ),
        content=ft.Container(
            width=larghezza,
            height=altezza,
            content=ft.Column(
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    ft.Markdown(testo, selectable=True),
                    ft.Text(t("comune_ia_errori"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            ),
        ),
        actions=[bottone_scarica, bottone_salva, ft.TextButton(t("comune_chiudi"), on_click=chiudi)],
        actions_alignment=ft.MainAxisAlignment.END,
        shape=ft.RoundedRectangleBorder(radius=22),
    )

    page.overlay.append(dialog)
    dialog.open = True
    page.update()
