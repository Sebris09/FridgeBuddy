"""Riquadri della Home: prodotti scaduti, spreco evitato, idea per stasera, lista della spesa, consiglio del giorno."""

import asyncio
from datetime import datetime

import flet as ft

from ai import descrivi_errore, ricetta
from Database import (
    aggiungi_spesa,
    elimina_scaduti,
    elimina_voce_spesa,
    leggi_kv,
    ottieni_prodotti,
    ottieni_scaduti,
    ottieni_spesa,
    rimuovi_spuntati_spesa,
    scrivi_kv,
    spunta_spesa,
    statistiche_spreco,
)
from Dialoghi import apri_dialog_ricetta
from Lingua import consiglio_del_giorno, lingua_corrente, t
from Tema import card, is_dark, mostra_snack, pannello


def _titolo(icona, testo: str) -> ft.Row:
    return ft.Row(
        spacing=8,
        controls=[
            ft.Icon(icona, size=20, color=ft.Colors.PRIMARY),
            ft.Text(testo, size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_PRIMARY_CONTAINER, expand=True),
        ],
    )


# ------------------------------------------------------------------ scaduti ---
def box_scaduti(page: ft.Page, on_refresh):
    """Riquadro rosso con i prodotti già scaduti. None se non ce ne sono."""
    scaduti = ottieni_scaduti()
    if not scaduti:
        return None

    mostrati = scaduti[:5]
    nomi = [
        ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=3),
            border_radius=12,
            bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.ON_ERROR_CONTAINER),
            content=ft.Text(p["nome"], size=13, color=ft.Colors.ON_ERROR_CONTAINER),
        )
        for p in mostrati
    ]
    if len(scaduti) > len(mostrati):
        nomi.append(ft.Text(t("home_scaduti_altri", n=len(scaduti) - len(mostrati)), size=13,
                            color=ft.Colors.ON_ERROR_CONTAINER))

    def elimina_tutti(e):
        n = elimina_scaduti()
        mostra_snack(page, t("home_scaduti_eliminati", n=n), "ok")
        on_refresh()

    return ft.Container(
        margin=ft.Margin.symmetric(horizontal=12, vertical=8),
        padding=14,
        bgcolor=ft.Colors.ERROR_CONTAINER,
        border_radius=22,
        content=ft.Column(
            spacing=10,
            controls=[
                ft.Row(
                    spacing=8,
                    controls=[
                        ft.Icon(ft.Icons.REPORT_PROBLEM_ROUNDED, size=22, color=ft.Colors.ERROR),
                        ft.Text(
                            t("home_scaduti_titolo", n=len(scaduti)),
                            size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_ERROR_CONTAINER, expand=True,
                        ),
                    ],
                ),
                ft.Row(controls=nomi, wrap=True, spacing=6, run_spacing=6),
                ft.FilledButton(
                    content=ft.Text(t("home_scaduti_elimina"), weight=ft.FontWeight.BOLD),
                    icon=ft.Icons.DELETE_SWEEP_ROUNDED,
                    on_click=elimina_tutti,
                    style=ft.ButtonStyle(
                        bgcolor=ft.Colors.ERROR,
                        color=ft.Colors.ON_ERROR,
                        shape=ft.RoundedRectangleBorder(radius=12),
                    ),
                ),
            ],
        ),
    )


# ------------------------------------------------------------ spreco evitato ---
def box_spreco(page: ft.Page):
    consumati, sprecati = statistiche_spreco(7)
    scuro = is_dark(page)
    verde = ft.Colors.GREEN_300 if scuro else ft.Colors.GREEN_800
    rosso = ft.Colors.RED_300 if scuro else ft.Colors.RED_700

    if consumati == 0 and sprecati == 0:
        corpo = ft.Text(t("home_spreco_vuoto"), size=14, color=ft.Colors.ON_SURFACE_VARIANT)
    else:
        def numero(valore, etichetta, colore):
            return ft.Column(
                expand=True,
                spacing=0,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(str(valore), size=34, weight=ft.FontWeight.W_800, color=colore),
                    ft.Text(etichetta, size=12, color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
                ],
            )

        if consumati > 0:
            msg = t("home_spreco_msg_1") if consumati == 1 else t("home_spreco_msg_n", n=consumati)
        else:
            msg = t("home_spreco_zero")

        corpo = ft.Column(
            spacing=10,
            controls=[
                ft.Row(controls=[numero(consumati, t("home_spreco_ok"), verde),
                                 numero(sprecati, t("home_spreco_buttati"), rosso)]),
                ft.ProgressBar(
                    value=consumati / (consumati + sprecati),
                    color=verde,
                    bgcolor=ft.Colors.with_opacity(0.25, rosso),
                    bar_height=8,
                    border_radius=4,
                ),
                ft.Text(msg, size=14, weight=ft.FontWeight.W_500, text_align=ft.TextAlign.CENTER),
            ],
        )

    return pannello(
        ft.Column(
            spacing=10,
            controls=[
                ft.Row(
                    spacing=8,
                    controls=[
                        ft.Icon(ft.Icons.ECO_ROUNDED, size=20, color=ft.Colors.PRIMARY),
                        ft.Text(t("home_spreco_titolo"), size=18, weight=ft.FontWeight.BOLD,
                                color=ft.Colors.ON_PRIMARY_CONTAINER, expand=True),
                        ft.Text(t("home_spreco_sub"), size=12, color=ft.Colors.ON_PRIMARY_CONTAINER),
                    ],
                ),
                card(corpo),
            ],
        )
    )


# ------------------------------------------------------- cosa cucino stasera ---
def box_cena(page: ft.Page, on_refresh):
    oggi = datetime.now().strftime("%Y-%m-%d")
    salvata = leggi_kv("idea_cena") or {}
    di_oggi = salvata.get("data") == oggi
    stato = {
        "idea": salvata if (di_oggi and salvata.get("lingua") == lingua_corrente() and salvata.get("titolo")) else None,
        "scartate": list(salvata.get("scartate", [])) if di_oggi else [],
        "occupato": False,
        "msg": "",
    }
    corpo = ft.Column(spacing=10)

    def disegna():
        if stato["occupato"]:
            corpo.controls = [
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=12,
                    controls=[ft.ProgressRing(width=22, height=22, stroke_width=3), ft.Text(t("home_sera_attendi"))],
                )
            ]
            return

        if stato["idea"]:
            idea = stato["idea"]
            usati = ", ".join(v["nome"] for v in (idea.get("report") or [])[:5])
            righe = [ft.Text(idea["titolo"], size=17, weight=ft.FontWeight.BOLD)]
            if usati:
                righe.append(ft.Text(t("home_sera_usa", lista=usati), size=13, color=ft.Colors.ON_SURFACE_VARIANT))
            righe.append(
                ft.Row(
                    wrap=True,
                    spacing=8,
                    controls=[
                        ft.FilledButton(content=ft.Text(t("home_sera_vedi")), icon=ft.Icons.RESTAURANT_MENU,
                                        on_click=vedi),
                        ft.TextButton(content=ft.Text(t("home_sera_cambia")), icon=ft.Icons.REFRESH, on_click=genera),
                    ],
                )
            )
            corpo.controls = righe
            return

        righe = []
        if stato["msg"]:
            righe.append(ft.Text(stato["msg"], size=14, color=ft.Colors.ERROR))
        else:
            righe.append(ft.Text(t("home_sera_hint"), size=14, color=ft.Colors.ON_SURFACE_VARIANT))
        righe.append(
            ft.FilledButton(content=ft.Text(t("home_sera_btn")), icon=ft.Icons.AUTO_AWESOME, on_click=genera)
        )
        corpo.controls = righe

    def vedi(e):
        idea = stato["idea"]
        if idea:
            apri_dialog_ricetta(page, idea["titolo"], idea["testo"], idea.get("report") or [], on_modifica=on_refresh)

    async def genera(e):
        stato["occupato"] = True
        stato["msg"] = ""
        disegna()
        page.update()
        try:
            prodotti = ottieni_prodotti()
            titolo, testo, report = await asyncio.to_thread(
                ricetta, prodotti, 2, 30, "", "Qualsiasi", "", stato["scartate"] or None
            )
            if titolo:
                scartate = stato["scartate"] + [titolo]
                idea = {"data": oggi, "lingua": lingua_corrente(), "titolo": titolo, "testo": testo, "report": report}
                scrivi_kv("idea_cena", {**idea, "scartate": scartate})
                stato["idea"], stato["scartate"] = idea, scartate
            else:
                stato["idea"], stato["msg"] = None, testo
        except Exception as ex:
            stato["idea"], stato["msg"] = None, descrivi_errore(ex)
        finally:
            stato["occupato"] = False
            disegna()
            page.update()

    disegna()
    return pannello(
        ft.Column(
            spacing=10,
            controls=[_titolo(ft.Icons.DINNER_DINING_OUTLINED, t("home_sera_titolo")), card(corpo)],
        )
    )


# ----------------------------------------------------------- lista della spesa ---
def box_spesa(page: ft.Page):
    elenco = ft.Column(spacing=0)

    def riga(voce):
        def cambiata(e):
            spunta_spesa(voce["id"], bool(e.control.value))
            ricarica()

        def rimuovi(e):
            elimina_voce_spesa(voce["id"])
            ricarica()

        stile = ft.TextStyle(
            decoration=ft.TextDecoration.LINE_THROUGH if voce["fatto"] else None,
            color=ft.Colors.ON_SURFACE_VARIANT if voce["fatto"] else ft.Colors.ON_SURFACE,
        )
        return ft.Row(
            spacing=0,
            controls=[
                ft.Checkbox(label=voce["nome"], value=voce["fatto"], label_style=stile, on_change=cambiata,
                            expand=True),
                ft.IconButton(icon=ft.Icons.CLOSE_ROUNDED, icon_size=18, icon_color=ft.Colors.ON_SURFACE_VARIANT,
                              on_click=rimuovi),
            ],
        )

    def ricarica():
        voci = ottieni_spesa()
        if voci:
            elenco.controls = [riga(v) for v in voci]
        else:
            elenco.controls = [ft.Text(t("home_spesa_vuota"), size=14, color=ft.Colors.ON_SURFACE_VARIANT)]
        page.update()

    async def aggiungi(e=None):
        if aggiungi_spesa(campo.value):
            campo.value = ""
            ricarica()
            try:
                await campo.focus()  # tiene aperta la tastiera per inserire più articoli di fila
            except Exception:
                pass

    campo = ft.TextField(
        hint_text=t("home_spesa_hint"),
        expand=True,
        height=46,
        border_radius=14,
        filled=True,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
        border_color=ft.Colors.OUTLINE_VARIANT,
        content_padding=ft.Padding.symmetric(horizontal=12, vertical=0),
        capitalization=ft.TextCapitalization.SENTENCES,
        on_submit=aggiungi,
    )

    async def condividi(e):
        voci = [v["nome"] for v in ottieni_spesa() if not v["fatto"]]
        if not voci:
            return
        testo = t("home_spesa_titolo") + ":\n" + "\n".join(f"• {v}" for v in voci)
        try:
            await ft.Share().share_text(testo, title=t("home_spesa_titolo"))
        except Exception:
            try:
                await ft.Clipboard().set(testo)
                mostra_snack(page, t("home_spesa_copiata"), "ok")
            except Exception:
                pass

    def rimuovi_spuntati(e):
        rimuovi_spuntati_spesa()
        ricarica()

    # primo disegno (senza page.update: la schermata non è ancora montata)
    voci = ottieni_spesa()
    elenco.controls = (
        [riga(v) for v in voci]
        if voci
        else [ft.Text(t("home_spesa_vuota"), size=14, color=ft.Colors.ON_SURFACE_VARIANT)]
    )

    return pannello(
        ft.Column(
            spacing=10,
            controls=[
                _titolo(ft.Icons.SHOPPING_CART_OUTLINED, t("home_spesa_titolo")),
                card(
                    ft.Column(
                        spacing=8,
                        controls=[
                            ft.Row(
                                spacing=6,
                                controls=[
                                    campo,
                                    ft.IconButton(icon=ft.Icons.ADD_CIRCLE_ROUNDED, icon_size=32,
                                                  icon_color=ft.Colors.PRIMARY, on_click=aggiungi),
                                ],
                            ),
                            elenco,
                            ft.Row(
                                wrap=True,
                                spacing=8,
                                controls=[
                                    ft.OutlinedButton(content=ft.Text(t("home_spesa_condividi")),
                                                      icon=ft.Icons.SHARE_OUTLINED, on_click=condividi),
                                    ft.TextButton(content=ft.Text(t("home_spesa_rimuovi")),
                                                  icon=ft.Icons.DONE_ALL_ROUNDED, on_click=rimuovi_spuntati),
                                ],
                            ),
                        ],
                    )
                ),
            ],
        )
    )


# ------------------------------------------------------------ consiglio del giorno ---
def box_consiglio():
    return pannello(
        ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.START,
            spacing=12,
            controls=[
                ft.Container(
                    width=40, height=40, border_radius=20,
                    bgcolor=ft.Colors.PRIMARY,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Icon(ft.Icons.LIGHTBULB_OUTLINE_ROUNDED, size=22, color=ft.Colors.ON_PRIMARY),
                ),
                ft.Column(
                    expand=True,
                    spacing=4,
                    controls=[
                        ft.Text(t("home_consiglio_titolo"), size=16, weight=ft.FontWeight.BOLD,
                                color=ft.Colors.ON_PRIMARY_CONTAINER),
                        ft.Text(consiglio_del_giorno(), size=14, color=ft.Colors.ON_PRIMARY_CONTAINER),
                    ],
                ),
            ],
        )
    )
