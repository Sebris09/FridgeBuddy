import configparser
import os
import flet as ft

from Lingua import LINGUE, imposta_lingua, lingua_corrente, salva_lingua, t
from Tema import mostra_snack, sezione, titolo_pagina


def _percorsi_config():
    base_dir = os.getenv("FLET_APP_STORAGE_DATA", os.path.dirname(os.path.abspath(__file__)))
    return (
        os.path.join(base_dir, "Api.conf"),
        os.path.join(base_dir, "Theme.conf"),
    )


def _assicura_file_default():
    api_conf_path, theme_conf_path = _percorsi_config()

    if not os.path.exists(theme_conf_path):
        cfg = configparser.ConfigParser()
        cfg.optionxform = str
        cfg["Theme"] = {"Theme": "LIGHT"}
        with open(theme_conf_path, "w") as f:
            cfg.write(f)

    if not os.path.exists(api_conf_path):
        cfg = configparser.ConfigParser()
        cfg.optionxform = str
        cfg["Api"] = {"Api": ""}
        with open(api_conf_path, "w") as f:
            cfg.write(f)

    return api_conf_path, theme_conf_path


def leggi_api() -> str:
    api_conf_path, _ = _assicura_file_default()
    cfg = configparser.ConfigParser()
    cfg.optionxform = str
    cfg.read(api_conf_path)
    return cfg.get("Api", "Api", fallback="")


def leggi_tema() -> str:
    _, theme_conf_path = _assicura_file_default()
    cfg = configparser.ConfigParser()
    cfg.optionxform = str
    cfg.read(theme_conf_path)
    return cfg.get("Theme", "Theme", fallback="LIGHT")


def schermata_impostazioni(page: ft.Page, on_cambio_lingua=None):
    page.title = "FridgeBuddy"
    page.padding = 0

    api_conf_path, theme_conf_path = _assicura_file_default()

    tema_corrente = leggi_tema()
    api_corrente = leggi_api()
    indice_iniziale = 0 if tema_corrente == "LIGHT" else 1

    def cambio_tema(e: ft.Event[ft.CupertinoSlidingSegmentedButton]):
        nuovo_tema = "LIGHT" if e.control.selected_index == 0 else "DARK"
        page.theme_mode = ft.ThemeMode.LIGHT if nuovo_tema == "LIGHT" else ft.ThemeMode.DARK

        try:
            cfg = configparser.ConfigParser()
            cfg.optionxform = str
            cfg["Theme"] = {"Theme": nuovo_tema}
            with open(theme_conf_path, "w") as f:
                cfg.write(f)
        except Exception as ex:
            mostra_snack(page, t("imp_tema_errore", e=ex), "errore")

        page.update()

    def cambio_lingua(e):
        codice = e.control.value
        if not codice or codice == lingua_corrente():
            return

        try:
            salva_lingua(codice)
        except Exception as ex:
            mostra_snack(page, t("imp_errore_salvataggio", e=ex), "errore")

        imposta_lingua(codice)
        if on_cambio_lingua:
            on_cambio_lingua()  # ricarica barra e schermata nella nuova lingua
        else:
            page.update()

    dd_lingua = ft.Dropdown(
        value=lingua_corrente(),
        expand=True,
        border_radius=12,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
        border_color=ft.Colors.OUTLINE_VARIANT,
        focused_border_color=ft.Colors.PRIMARY,
        options=[ft.DropdownOption(key=codice, text=nome) for codice, nome in LINGUE.items()],
        on_select=cambio_lingua,
    )

    tf_api = ft.TextField(
        expand=True,
        value=api_corrente,
        password=True,
        can_reveal_password=True,
        label=t("imp_inserisci_api"),
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
        border_color=ft.Colors.OUTLINE_VARIANT,
        focused_border_color=ft.Colors.PRIMARY,
        border_radius=12,
    )

    def salva_API(e):
        chiave = (tf_api.value or "").strip()

        try:
            cfg = configparser.ConfigParser()
            cfg.optionxform = str
            cfg["Api"] = {"Api": chiave if chiave else ""}

            with open(api_conf_path, "w") as f:
                cfg.write(f)

            mostra_snack(page, t("imp_api_salvata"), "ok")
        except Exception as ex:
            mostra_snack(page, t("imp_errore_salvataggio", e=ex), "errore")

    testo = ft.Text(t("imp_guida_api"))

    def chiudi_dialog(e):
        info.open = False
        page.update()

    info = ft.AlertDialog(
        title=ft.Row(controls=[
            ft.Icon(ft.Icons.INFO_OUTLINE_ROUNDED, color=ft.Colors.PRIMARY),
            ft.Text(t("imp_come_api"), weight=ft.FontWeight.BOLD),
        ]),
        content=ft.Container(content=ft.Column(controls=[testo], scroll=ft.ScrollMode.AUTO), width=420),
        actions=[ft.TextButton(t("comune_chiudi"), on_click=chiudi_dialog)],
        actions_alignment=ft.MainAxisAlignment.END,
        shape=ft.RoundedRectangleBorder(radius=22),
    )
    page.overlay.append(info)

    def apri(e):
        info.open = True
        page.update()

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                titolo_pagina(ft.Icons.SETTINGS_ROUNDED, t("imp_titolo")),

                sezione(
                    t("imp_tema"),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[
                            ft.CupertinoSlidingSegmentedButton(
                                selected_index=indice_iniziale,
                                thumb_color=ft.Colors.PRIMARY_CONTAINER,
                                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                                on_change=cambio_tema,
                                controls=[ft.Text(t("imp_chiaro")), ft.Text(t("imp_scuro"))],
                            ),
                        ],
                    ),
                    ft.Icons.PALETTE_OUTLINED,
                ),

                sezione(
                    t("imp_lingua"),
                    ft.Row(controls=[dd_lingua]),
                    ft.Icons.LANGUAGE_ROUNDED,
                ),

                sezione(
                    t("imp_chiave_api"),
                    ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.IconButton(ft.Icons.INFO_OUTLINE_ROUNDED, icon_color=ft.Colors.PRIMARY, on_click=apri),
                            tf_api,
                            ft.IconButton(
                                icon=ft.Icons.SAVE_ROUNDED,
                                icon_color=ft.Colors.PRIMARY,
                                tooltip=t("comune_salva"),
                                on_click=salva_API,
                            ),
                        ],
                    ),
                    ft.Icons.KEY_ROUNDED,
                ),
            ],
        ),
    )
