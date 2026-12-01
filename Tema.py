"""Tema grafico di FridgeBuddy: palette arancione e piccoli componenti riusabili."""

from datetime import datetime

import flet as ft

from Lingua import t

# ---------------------------------------------------------------- palette ---
ARANCIO = "#EF6C00"          # colore principale del brand
ARANCIO_CHIARO = "#FF9800"
ARANCIO_SCURO = "#D84315"

GRADIENTE_HERO = ["#FFA726", "#EF6C00", "#D84315"]


def tema_chiaro() -> ft.Theme:
    return ft.Theme(
        use_material3=True,
        color_scheme=ft.ColorScheme(
            primary=ARANCIO,
            on_primary="#FFFFFF",
            primary_container="#FFE8CC",
            on_primary_container="#4A2200",
            secondary="#8D5B2E",
            secondary_container="#FBE3CC",
            on_secondary_container="#3A2512",
            tertiary="#6B6A2A",
            error="#BA1A1A",
            error_container="#FFDAD6",
            on_error_container="#410002",
            surface="#FFFBF7",
            on_surface="#201A15",
            on_surface_variant="#51453A",
            outline="#85746A",
            outline_variant="#E6D3C3",
            surface_container_lowest="#FFFFFF",
            surface_container_low="#FFF6EE",
            surface_container="#FFF0E2",
            surface_container_high="#FCE7D3",
            surface_container_highest="#F7DEC8",
        ),
    )


def tema_scuro() -> ft.Theme:
    return ft.Theme(
        use_material3=True,
        color_scheme=ft.ColorScheme(
            primary="#FFB77C",
            on_primary="#4A2800",
            primary_container="#6B3A00",
            on_primary_container="#FFDCC1",
            secondary="#E2C0A0",
            secondary_container="#5A4129",
            on_secondary_container="#FFDCC1",
            tertiary="#D5D38A",
            error="#FFB4AB",
            error_container="#93000A",
            on_error_container="#FFDAD6",
            surface="#19120C",
            on_surface="#EFE0D5",
            on_surface_variant="#D7C3B5",
            outline="#9F8D80",
            outline_variant="#51453A",
            surface_container_lowest="#140D07",
            surface_container_low="#211A13",
            surface_container="#261E17",
            surface_container_high="#312821",
            surface_container_highest="#3C332B",
        ),
    )


def applica_tema(page: ft.Page, tema_scelto: str) -> None:
    """Imposta tema chiaro/scuro arancione sulla pagina."""
    page.theme = tema_chiaro()
    page.dark_theme = tema_scuro()
    page.theme_mode = ft.ThemeMode.LIGHT if tema_scelto == "LIGHT" else ft.ThemeMode.DARK
    page.bgcolor = ft.Colors.SURFACE


def is_dark(page: ft.Page) -> bool:
    return page.theme_mode == ft.ThemeMode.DARK


# ------------------------------------------------------------- formattazione ---
def formatta_quantita(qta, unita: str = "pz") -> str:
    """500 g -> '500 g', 1500 g -> '1,5 kg', 1000 ml -> '1 l', 6 pz -> '6 pz'."""
    try:
        valore = float(qta)
    except (TypeError, ValueError):
        return str(qta)

    unita = (unita or "pz").lower()
    if unita == "g" and valore >= 1000:
        valore, unita = valore / 1000, "kg"
    elif unita == "ml" and valore >= 1000:
        valore, unita = valore / 1000, "l"

    testo = f"{valore:.2f}".rstrip("0").rstrip(".").replace(".", ",")
    etichetta = t("unita_pz") if unita == "pz" else unita
    return f"{testo} {etichetta}"


def stato_scadenza(scadenza_iso: str):
    """Restituisce (testo, chiave_stato). chiave_stato: scaduto | urgente | presto | ok | sconosciuto."""
    try:
        dt = datetime.strptime(scadenza_iso, "%Y-%m-%d")
    except (ValueError, TypeError):
        return str(scadenza_iso), "sconosciuto"

    giorni = (dt.date() - datetime.now().date()).days
    data_breve = dt.strftime("%d/%m/%Y")

    if giorni < -1:
        return t("scad_scaduto_da", n=-giorni), "scaduto"
    if giorni == -1:
        return t("scad_ieri"), "scaduto"
    if giorni == 0:
        return t("scad_oggi"), "scaduto"
    if giorni == 1:
        return t("scad_domani"), "urgente"
    if giorni <= 3:
        return t("scad_tra", n=giorni), "urgente"
    if giorni <= 7:
        return t("scad_tra_data", n=giorni, d=dt.strftime("%d/%m")), "presto"
    return t("scad_il", d=data_breve), "ok"


def colore_stato(stato: str, scuro: bool = False) -> str:
    if scuro:
        mappa = {
            "scaduto": ft.Colors.RED_300,
            "urgente": ft.Colors.DEEP_ORANGE_300,
            "presto": ft.Colors.AMBER_300,
            "ok": ft.Colors.GREEN_300,
        }
    else:
        mappa = {
            "scaduto": ft.Colors.RED_700,
            "urgente": ft.Colors.DEEP_ORANGE_800,
            "presto": ft.Colors.AMBER_900,
            "ok": ft.Colors.GREEN_800,
        }
    return mappa.get(stato, ft.Colors.ON_SURFACE_VARIANT)


# ------------------------------------------------------------------ componenti ---
def titolo_pagina(icona, testo: str) -> ft.Container:
    return ft.Container(
        padding=ft.Padding.only(top=18, bottom=6),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
            controls=[
                ft.Container(
                    width=38, height=38,
                    border_radius=12,
                    gradient=ft.LinearGradient(
                        begin=ft.Alignment.TOP_LEFT,
                        end=ft.Alignment.BOTTOM_RIGHT,
                        colors=GRADIENTE_HERO[:2],
                    ),
                    alignment=ft.Alignment.CENTER,
                    content=ft.Icon(icona, size=22, color=ft.Colors.WHITE),
                ),
                ft.Text(testo, size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE),
            ],
        ),
    )


def pannello(contenuto: ft.Control, expand: bool = False) -> ft.Container:
    """Pannello morbido color pesca che contiene le card."""
    return ft.Container(
        expand=expand,
        margin=ft.Margin.symmetric(horizontal=12, vertical=8),
        padding=10,
        bgcolor=ft.Colors.PRIMARY_CONTAINER,
        border_radius=22,
        content=contenuto,
    )


def card(contenuto: ft.Control, sfondo=None) -> ft.Container:
    """Card bianca/scura con bordo sottile, usata dentro i pannelli."""
    return ft.Container(
        bgcolor=sfondo or ft.Colors.SURFACE_CONTAINER_LOWEST,
        border_radius=16,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        padding=ft.Padding.symmetric(vertical=12, horizontal=14),
        shadow=ft.BoxShadow(blur_radius=6, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK), offset=ft.Offset(0, 2)),
        content=contenuto,
    )


def sezione(titolo: str, contenuto: ft.Control, icona=None) -> ft.Container:
    intestazione = [ft.Text(titolo, size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_PRIMARY_CONTAINER)]
    if icona:
        intestazione.insert(0, ft.Icon(icona, size=20, color=ft.Colors.PRIMARY))
    return ft.Container(
        margin=ft.Margin.symmetric(horizontal=12, vertical=6),
        padding=16,
        bgcolor=ft.Colors.PRIMARY_CONTAINER,
        border_radius=20,
        content=ft.Column(
            spacing=10,
            controls=[ft.Row(spacing=8, controls=intestazione), contenuto],
        ),
    )


def badge(testo: str, colore: str) -> ft.Container:
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=8, vertical=2),
        border_radius=10,
        bgcolor=ft.Colors.with_opacity(0.14, colore),
        content=ft.Text(testo, size=12, weight=ft.FontWeight.W_600, color=colore),
    )


def bottone_primario(testo: str, on_click, icona=None, expand: bool = False, **kwargs) -> ft.FilledButton:
    return ft.FilledButton(
        content=ft.Text(testo, size=16, weight=ft.FontWeight.BOLD),
        icon=icona,
        on_click=on_click,
        expand=expand,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=14),
            padding=ft.Padding.symmetric(horizontal=20, vertical=16),
        ),
        **kwargs,
    )


def mostra_snack(page: ft.Page, testo: str, tipo: str = "ok") -> None:
    colori = {
        "ok": ft.Colors.GREEN_700,
        "errore": ft.Colors.RED_700,
        "avviso": ft.Colors.DEEP_ORANGE_700,
    }
    snack = ft.SnackBar(
        content=ft.Text(testo, color=ft.Colors.WHITE),
        bgcolor=colori.get(tipo, ft.Colors.GREEN_700),
        behavior=ft.SnackBarBehavior.FLOATING,
        shape=ft.RoundedRectangleBorder(radius=12),
    )
    page.overlay.append(snack)
    snack.open = True
    page.update()
