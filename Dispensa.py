import flet as ft

from Lingua import t
from Database import aggiorna_qta, elimina, inizializza_db, ottieni_prodotti
from Tema import (
    badge,
    card,
    colore_stato,
    formatta_quantita,
    is_dark,
    pannello,
    stato_scadenza,
    titolo_pagina,
)


def _conteggio(n: int) -> str:
    return t("disp_n_1" if n == 1 else "disp_n_n", n=n)


def dispensa(page: ft.Page):
    page.title = "FridgeBuddy"

    inizializza_db()
    scuro = is_dark(page)
    filtro = {"testo": ""}

    def passo(unita: str) -> int:
        return 1 if unita == "pz" else 50

    def stato_vuoto(messaggio: str):
        return ft.Container(
            padding=30,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.KITCHEN_OUTLINED, size=50, color=ft.Colors.PRIMARY),
                    ft.Text(
                        messaggio,
                        size=16,
                        weight=ft.FontWeight.W_600,
                        color=ft.Colors.ON_PRIMARY_CONTAINER,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
        )

    def ricarica_lista():
        tutti = ottieni_prodotti()
        testo = filtro["testo"].strip().lower()
        visibili = [p for p in tutti if testo in p["nome"].lower()] if testo else tutti

        if visibili:
            colonna_prodotti.controls = [crea_card(p) for p in visibili]
        elif tutti:
            colonna_prodotti.controls = [stato_vuoto(t("disp_nessun_risultato"))]
        else:
            colonna_prodotti.controls = [stato_vuoto(t("disp_vuota"))]

        conteggio.value = _conteggio(len(tutti))
        page.update()

    def elimina_prodotto(e, id_prodotto):
        elimina(id_prodotto)
        ricarica_lista()

    def crea_card(prodotto):
        id_prod = prodotto["id"]
        unita = prodotto["unita"]
        valore = [int(prodotto["qta"])]
        testo_scadenza, stato = stato_scadenza(prodotto["scadenza"])

        bottone_qta = ft.TextButton(
            content=ft.Text(formatta_quantita(valore[0], unita), weight=ft.FontWeight.BOLD, size=14),
            height=34,
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=6), shape=ft.RoundedRectangleBorder(radius=10)),
        )

        def apri_dialog_qta(e):
            tf_qta = ft.TextField(
                value=str(valore[0]),
                keyboard_type=ft.KeyboardType.NUMBER,
                autofocus=True,
                width=120,
                text_align=ft.TextAlign.CENTER,
                suffix=ft.Text(t("unita_pz") if unita == "pz" else unita),
                border_radius=12,
            )

            def salva_qta(e_salva):
                try:
                    nuova_qta = int(tf_qta.value)
                except (ValueError, TypeError):
                    return
                aggiorna_qta(id_prod, nuova_qta)
                dlg.open = False
                page.update()
                ricarica_lista()

            def chiudi_dialog(e_chiudi):
                dlg.open = False
                page.update()

            dlg = ft.AlertDialog(
                title=ft.Text(t("disp_modifica_qta", nome=prodotto["nome"])),
                content=ft.Container(content=tf_qta, alignment=ft.Alignment.CENTER, height=70),
                actions=[
                    ft.TextButton(t("comune_annulla"), on_click=chiudi_dialog),
                    ft.FilledButton(t("comune_salva"), on_click=salva_qta),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )

            page.overlay.append(dlg)
            dlg.open = True
            page.update()

        bottone_qta.on_click = apri_dialog_qta

        def diminuisci(e):
            nuovo = valore[0] - passo(unita)
            if nuovo <= 0:
                aggiorna_qta(id_prod, 0)
                ricarica_lista()
                return
            aggiorna_qta(id_prod, nuovo)
            valore[0] = nuovo
            bottone_qta.content.value = formatta_quantita(nuovo, unita)
            page.update()

        def aumenta(e):
            nuovo = valore[0] + passo(unita)
            aggiorna_qta(id_prod, nuovo)
            valore[0] = nuovo
            bottone_qta.content.value = formatta_quantita(nuovo, unita)
            page.update()

        counter = ft.Row(
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.IconButton(icon=ft.Icons.REMOVE_CIRCLE_OUTLINE, icon_color=ft.Colors.PRIMARY,
                              icon_size=22, style=ft.ButtonStyle(padding=0), on_click=diminuisci),
                bottone_qta,
                ft.IconButton(icon=ft.Icons.ADD_CIRCLE_OUTLINE, icon_color=ft.Colors.PRIMARY,
                              icon_size=22, style=ft.ButtonStyle(padding=0), on_click=aumenta),
            ],
        )

        return card(
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        expand=True,
                        spacing=5,
                        controls=[
                            ft.Text(prodotto["nome"], weight=ft.FontWeight.W_600, size=16),
                            badge(testo_scadenza, colore_stato(stato, scuro)),
                        ],
                    ),
                    counter,
                    ft.IconButton(
                        icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                        icon_color=ft.Colors.ERROR,
                        icon_size=22,
                        tooltip=t("comune_elimina"),
                        style=ft.ButtonStyle(
                            bgcolor=ft.Colors.ERROR_CONTAINER,
                            shape=ft.RoundedRectangleBorder(radius=10),
                        ),
                        on_click=lambda e: elimina_prodotto(e, id_prod),
                    ),
                ],
            )
        )

    colonna_prodotti = ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        scroll=ft.ScrollMode.AUTO,
        spacing=8,
        expand=True,
    )

    conteggio = ft.Text("", size=13, color=ft.Colors.ON_SURFACE_VARIANT)

    def cambia_ricerca(e):
        filtro["testo"] = e.control.value or ""
        ricarica_lista()

    campo_ricerca = ft.TextField(
        hint_text=t("disp_cerca"),
        prefix_icon=ft.Icons.SEARCH,
        border_radius=16,
        filled=True,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
        border_color=ft.Colors.OUTLINE_VARIANT,
        content_padding=ft.Padding.symmetric(horizontal=12, vertical=0),
        height=46,
        on_change=cambia_ricerca,
    )

    contenuto = ft.Column(
        expand=True,
        spacing=8,
        controls=[campo_ricerca, conteggio, colonna_prodotti],
    )

    ricarica_lista_iniziale = ottieni_prodotti()
    if ricarica_lista_iniziale:
        colonna_prodotti.controls = [crea_card(p) for p in ricarica_lista_iniziale]
    else:
        colonna_prodotti.controls = [stato_vuoto(t("disp_vuota"))]
    n = len(ricarica_lista_iniziale)
    conteggio.value = _conteggio(n)

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                titolo_pagina(ft.Icons.KITCHEN_ROUNDED, t("home_la_tua_dispensa")),
                pannello(contenuto, expand=True),
            ],
        ),
    )
