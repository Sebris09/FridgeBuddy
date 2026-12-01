import flet as ft
from datetime import datetime

if not hasattr(ft, "run"):
    raise RuntimeError(
        f"Versione Flet caricata: {getattr(ft, '__version__', 'sconosciuta')} "
        f"- percorso: {getattr(ft, '__file__', 'sconosciuto')}"
    )

from Lingua import imposta_lingua, leggi_lingua, t
from Database import inizializza_db, ottieni_3_prodotti, ottieni_prodotti
from Impostazioni import schermata_impostazioni, leggi_tema
from Dispensa import dispensa
from Ricetta import pagina_ricetta
from Carica_Scontrino import carica_scontrino
from Ricette_salvate import ricette_salvate
from Home_widgets import box_cena, box_consiglio, box_scaduti, box_spesa, box_spreco
from Tema import (
    GRADIENTE_HERO,
    applica_tema,
    badge,
    card,
    colore_stato,
    formatta_quantita,
    is_dark,
    pannello,
    stato_scadenza,
)


def main(page: ft.Page):

    inizializza_db()
    imposta_lingua(leggi_lingua())

    page.title = "FridgeBuddy"
    page.padding = 0
    page.spacing = 0
    applica_tema(page, leggi_tema())

    area_contenuto = ft.Container(expand=True)

    def aggiorna_home():
        """Ricostruisce la Home (dopo aver eliminato prodotti, scaricato ingredienti, ecc.)."""
        area_contenuto.content = mostra_home()
        page.update()

    def mostra_home():
        scuro = is_dark(page)
        prodotti = ottieni_3_prodotti()
        prodotti_tutti = ottieni_prodotti()
        totale_prodotti = len(prodotti_tutti)

        oggi = datetime.now().date()
        prodotti_in_scadenza = 0
        for p in prodotti_tutti:
            try:
                data_scad = datetime.strptime(p["scadenza"], "%Y-%m-%d").date()
                if (data_scad - oggi).days <= 3:
                    prodotti_in_scadenza += 1
            except Exception:
                pass

        allarme = prodotti_in_scadenza > 0

        logo = "/LogoW.png" if scuro else "/Logo.png"

        header = ft.Container(
            height=70,
            padding=10,
            content=ft.Stack(
                expand=True,
                controls=[
                    ft.Container(
                        alignment=ft.Alignment.CENTER,
                        content=ft.Image(src=logo, fit=ft.BoxFit.CONTAIN),
                    ),
                    ft.Container(
                        alignment=ft.Alignment.CENTER_RIGHT,
                        content=ft.IconButton(
                            icon=ft.Icons.SETTINGS_OUTLINED,
                            icon_size=26,
                            icon_color=ft.Colors.ON_SURFACE_VARIANT,
                            tooltip=t("imp_titolo"),
                            on_click=lambda e: naviga("impostazioni"),
                        ),
                    ),
                ],
            ),
        )

        def mini_statistica(icona, testo):
            return ft.Container(
                padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                border_radius=20,
                bgcolor=ft.Colors.with_opacity(0.22, ft.Colors.WHITE),
                content=ft.Row(
                    spacing=6,
                    tight=True,
                    controls=[
                        ft.Icon(icona, size=18, color=ft.Colors.WHITE),
                        ft.Text(testo, size=13, weight=ft.FontWeight.W_600, color=ft.Colors.WHITE),
                    ],
                ),
            )

        hero = ft.Container(
            margin=ft.Margin.only(left=12, right=12, top=6),
            padding=20,
            border_radius=26,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=GRADIENTE_HERO,
            ),
            shadow=ft.BoxShadow(
                blur_radius=18,
                color=ft.Colors.with_opacity(0.35, "#EF6C00"),
                offset=ft.Offset(0, 6),
            ),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        expand=True,
                        spacing=2,
                        controls=[
                            ft.Text(t("home_la_tua_dispensa"), size=14, weight=ft.FontWeight.W_500, color=ft.Colors.with_opacity(0.75, ft.Colors.WHITE)),
                            ft.Text(str(totale_prodotti), size=46, weight=ft.FontWeight.W_800, color=ft.Colors.WHITE),
                            ft.Text(
                                t("home_prodotto") if totale_prodotti == 1 else t("home_prodotti"),
                                size=14, color=ft.Colors.with_opacity(0.75, ft.Colors.WHITE),
                            ),
                        ],
                    ),
                    ft.Column(
                        spacing=8,
                        horizontal_alignment=ft.CrossAxisAlignment.END,
                        controls=[
                            ft.Icon(ft.Icons.KITCHEN_ROUNDED, size=44, color=ft.Colors.WHITE),
                            mini_statistica(
                                ft.Icons.WARNING_AMBER_ROUNDED if allarme else ft.Icons.CHECK_CIRCLE_OUTLINE,
                                t("home_in_scadenza", n=prodotti_in_scadenza) if allarme else t("home_tutto_ok"),
                            ),
                        ],
                    ),
                ],
            ),
        )

        if prodotti:
            righe = []
            for prodotto in prodotti:
                testo_scad, stato = stato_scadenza(prodotto["scadenza"])
                righe.append(
                    card(
                        ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Column(
                                    expand=True,
                                    spacing=4,
                                    controls=[
                                        ft.Text(prodotto["nome"], size=16, weight=ft.FontWeight.W_600),
                                        badge(testo_scad, colore_stato(stato, scuro)),
                                    ],
                                ),
                                ft.Text(
                                    formatta_quantita(prodotto["qta"], prodotto["unita"]),
                                    size=14,
                                    weight=ft.FontWeight.W_500,
                                    color=ft.Colors.ON_SURFACE_VARIANT,
                                ),
                            ],
                        )
                    )
                )
            lista_prodotti = ft.Column(spacing=8, controls=righe)
        else:
            lista_prodotti = ft.Container(
                padding=20,
                alignment=ft.Alignment.CENTER,
                content=ft.Column(
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=12,
                    controls=[
                        ft.Icon(ft.Icons.KITCHEN_OUTLINED, size=50, color=ft.Colors.PRIMARY),
                        ft.Text(t("home_vuota"), size=20, weight=ft.FontWeight.BOLD,
                                color=ft.Colors.ON_PRIMARY_CONTAINER, text_align=ft.TextAlign.CENTER),
                        ft.Text(t("home_vuota_hint"), size=14,
                                color=ft.Colors.ON_PRIMARY_CONTAINER, text_align=ft.TextAlign.CENTER),
                    ],
                ),
            )

        riquadro_scaduti = box_scaduti(page, aggiorna_home)

        box_scadenze = pannello(
            ft.Column(
                spacing=10,
                controls=[
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Icon(ft.Icons.TIMER_OUTLINED, size=20, color=ft.Colors.PRIMARY),
                            ft.Text(t("home_da_consumare"), size=18, weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.ON_PRIMARY_CONTAINER),
                        ],
                    ),
                    lista_prodotti,
                ],
            ),
        )

        return ft.SafeArea(
            expand=True,
            content=ft.Column(
                expand=True,
                spacing=0,
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    header,
                    hero,
                    *([riquadro_scaduti] if riquadro_scaduti else []),
                    box_spreco(page),
                    box_scadenze,
                    box_cena(page, aggiorna_home),
                    box_spesa(page),
                    box_consiglio(),
                    ft.Container(height=12),
                ],
            ),
        )

    # -------------------------------------------------------------- navigazione ---
    schede = {
        "dispensa": ("nav_dispensa", ft.Icons.KITCHEN_OUTLINED, ft.Icons.KITCHEN_ROUNDED),
        "scontrino": ("nav_scansiona", ft.Icons.RECEIPT_LONG_OUTLINED, ft.Icons.RECEIPT_LONG_ROUNDED),
        "ricetta": ("nav_ricetta", ft.Icons.RESTAURANT_MENU_OUTLINED, ft.Icons.RESTAURANT_MENU_ROUNDED),
        "ricette_salvate": ("nav_salvate", ft.Icons.MENU_BOOK_OUTLINED, ft.Icons.MENU_BOOK_ROUNDED),
    }
    voci_nav: dict[str, tuple[ft.Icon, ft.Text]] = {}

    def crea_voce_nav(chiave):
        chiave_testo, icona_off, _ = schede[chiave]
        icona = ft.Icon(icona_off, size=26, color=ft.Colors.ON_SURFACE_VARIANT)
        testo = ft.Text(t(chiave_testo), size=11, weight=ft.FontWeight.W_500, color=ft.Colors.ON_SURFACE_VARIANT)
        voci_nav[chiave] = (icona, testo)
        return ft.Container(
            expand=True,
            ink=True,
            border_radius=14,
            padding=ft.Padding.symmetric(vertical=6),
            on_click=lambda e, c=chiave: naviga(c),
            content=ft.Column(
                spacing=2,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[icona, testo],
            ),
        )

    def evidenzia(scheda_attiva):
        for chiave, (icona, testo) in voci_nav.items():
            attiva = chiave == scheda_attiva
            _, icona_off, icona_on = schede[chiave]
            icona.icon = icona_on if attiva else icona_off
            icona.color = ft.Colors.PRIMARY if attiva else ft.Colors.ON_SURFACE_VARIANT
            testo.color = ft.Colors.PRIMARY if attiva else ft.Colors.ON_SURFACE_VARIANT
            testo.weight = ft.FontWeight.W_700 if attiva else ft.FontWeight.W_500

    def naviga(nome_scheda):
        page.overlay.clear()

        if nome_scheda == "home":
            area_contenuto.content = mostra_home()
        elif nome_scheda == "dispensa":
            area_contenuto.content = dispensa(page)
        elif nome_scheda == "scontrino":
            area_contenuto.content = carica_scontrino(page)
        elif nome_scheda == "ricetta":
            area_contenuto.content = pagina_ricetta(page)
        elif nome_scheda == "ricette_salvate":
            area_contenuto.content = ricette_salvate(page)
        elif nome_scheda == "impostazioni":
            area_contenuto.content = schermata_impostazioni(page, applica_lingua)

        evidenzia(nome_scheda)
        page.update()

    def applica_lingua():
        """Aggiorna le etichette della barra e ricarica la schermata delle impostazioni nella nuova lingua."""
        for chiave, (_, testo) in voci_nav.items():
            testo.value = t(schede[chiave][0])
        btn_home.content.tooltip = t("nav_home")
        naviga("impostazioni")

    btn_home = ft.Container(
        width=62,
        height=62,
        shape=ft.BoxShape.CIRCLE,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=GRADIENTE_HERO[:2],
        ),
        shadow=ft.BoxShadow(blur_radius=12, color=ft.Colors.with_opacity(0.4, "#EF6C00"), offset=ft.Offset(0, 4)),
        content=ft.IconButton(
            icon=ft.Icons.HOME_ROUNDED,
            icon_color=ft.Colors.WHITE,
            icon_size=32,
            tooltip=t("nav_home"),
            on_click=lambda e: naviga("home"),
        ),
    )

    barra_navigazione = ft.Container(
        height=76,
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        padding=ft.Padding.symmetric(horizontal=6, vertical=4),
        border_radius=ft.BorderRadius.only(top_left=24, top_right=24),
        shadow=ft.BoxShadow(blur_radius=12, color=ft.Colors.with_opacity(0.12, ft.Colors.BLACK)),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_AROUND,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                crea_voce_nav("dispensa"),
                crea_voce_nav("scontrino"),
                btn_home,
                crea_voce_nav("ricetta"),
                crea_voce_nav("ricette_salvate"),
            ],
        ),
    )

    area_contenuto.content = mostra_home()
    evidenzia("home")

    page.add(
        ft.SafeArea(
            expand=True,
            avoid_intrusions_top=False,
            content=ft.Column(
                expand=True,
                spacing=0,
                controls=[area_contenuto, barra_navigazione],
            ),
        )
    )

    page.update()


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
