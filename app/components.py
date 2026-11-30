"""Semantic HTML & Streamlit UI components for Beterverzekerd ("Polder & Papier").

All HTML blocks are passed through compact_html() into st.markdown(..., unsafe_allow_html=True)
so CommonMark never generates <pre><code> blocks and Streamlit AppTest.markdown sees all content.
"""

from __future__ import annotations

import html
import re
from typing import Any

import pandas as pd
import pydeck as pdk
import streamlit as st

from app.data_access import (
    ALL_INSURERS,
    apply_map_coordinate_offsets,
    enrich_policy_overview,
    fast_contract_for,
    fmt_eur,
    has_plafond,
    nice_date,
    normalized_contract_status,
    select_balanced_policies,
)
from app.theme import ICONS, MAP_COLORS, compact_html
from pipeline.explain import explain, trend_sentences
from pipeline.quality import domain_highlights, domain_of, domain_verdicts
from pipeline.score import contract_key, to_date

esc = html.escape

# Spelled-out plain-Dutch 6+1 contract statuses (zero cryptic symbol-only codes)
CONTRACT_UI: dict[str, tuple[str, str]] = {
    "gecontracteerd": ("Contract: volledig vergoed", "ok"),
    "gecontracteerd_met_plafond": ("Contract (met omzetplafond)", "ok"),
    "vergoed_als_contract": ("Wel vergoed (nog in gesprek)", "soft"),
    "in_onderhandeling": ("Nog in gesprek voor 2027", "wait"),
    "plafond_bereikt": ("Omzetplafond bereikt", "no"),
    "geen_contract": ("Geen contract (deels zelf betalen)", "no"),
    "onbekend": ("Contract 2027 nog niet bekend", "unknown"),
}


def get_verdict_catalog(show_worse: bool) -> tuple[dict[str, tuple[str, str, str, list[int]]], list[str]]:
    """Return (verdict_map, ordered_verdict_keys) respecting SHOW_WORSE."""
    full = {
        "boven_gemiddeld": (
            "Beter dan gemiddeld",
            "good",
            ICONS["check"],
            MAP_COLORS["boven_gemiddeld"],
        ),
        "gemiddeld": (
            "Geen duidelijk verschil",
            "avg",
            ICONS["minus"],
            MAP_COLORS["gemiddeld"],
        ),
        "gemengd": (
            "Deels beter, deels slechter",
            "mixed",
            ICONS["alert"],
            MAP_COLORS["gemengd"],
        ),
        "onder_gemiddeld": (
            "Slechter dan gemiddeld",
            "bad",
            ICONS["alert"],
            MAP_COLORS["onder_gemiddeld"],
        ),
        "geen_data": (
            "Geen vergelijkbare cijfers",
            "none",
            ICONS["info"],
            MAP_COLORS["geen_data"],
        ),
    }
    if not show_worse:
        cautious = {
            "boven_gemiddeld": full["boven_gemiddeld"],
            "niet_beter": (
                "Niet aantoonbaar beter",
                "avg",
                ICONS["minus"],
                MAP_COLORS["niet_beter"],
            ),
            "geen_data": full["geen_data"],
        }
        return cautious, list(cautious.keys())
    return full, list(full.keys())


def _safe_href(url: object) -> str | None:
    if not isinstance(url, str):
        return None
    u = url.strip()
    if u.startswith(("https://", "http://")):
        return esc(u, quote=True)
    return None


def _external_link(url: object, label_text: str) -> str:
    href = _safe_href(url)
    if not href:
        return ""
    return (
        f'<a class="bv-ext-link" href="{href}" target="_blank" rel="noopener noreferrer">'
        f"{esc(label_text)}{ICONS['external']}</a>"
    )


def render_masthead() -> None:
    """Render editorial masthead strip, Newsreader H1, and plain B1 Dutch lead."""
    st.markdown(
        compact_html(
            f"""
            <header class="bv-masthead">
              <div class="bv-eyebrow">
                <span class="bv-eyebrow-brand">{ICONS["shield"]} Beterverzekerd · Overzicht 2027</span>
                <span class="bv-eyebrow-trust">100% onafhankelijk — geen provisie · Officiële cijfers Zorginstituut &amp; NZa</span>
              </div>
              <h1 class="bv-hero-title">Welk ziekenhuis in jouw buurt presteert aantoonbaar beter voor jouw operatie?</h1>
              <p class="bv-hero-lead">
                Vergelijk ziekenhuizen en zelfstandige klinieken op gemeten behandelresultaten en wachttijd —
                en zie direct welke zorgverzekering jouw keuze in 2027 volledig vergoedt.
              </p>
            </header>
            """
        ),
        unsafe_allow_html=True,
    )


def render_preview_strip(postcode_display: str, radius: int, proc_name: str) -> None:
    """Subtle indicator strip when showing the initial cold-start example view."""
    st.markdown(
        compact_html(
            f"""
            <div class="bv-preview-strip" role="status">
              <span class="bv-preview-tag">Voorbeeldweergave</span>
              <span>
                Voorbeeldweergave voor Utrecht ({esc(postcode_display)}, tot {int(radius)} km · {esc(proc_name)}) —
                vul hierboven je eigen postcode en operatie in of kies een regio.
              </span>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


def render_empty_radius_guidance(
    radius: int,
    proc_name: str,
    nearest: dict[str, Any] | None,
) -> None:
    """Helpful dead-end recovery card when 0 active hospitals exist within radius."""
    if nearest:
        dist_km = max(1, round(float(nearest["distance_km"])))
        sug = nearest.get("suggested_radius")
        radius_hint = (
            f" Kies hierboven <strong>tot {sug} km</strong> om deze locatie mee te nemen."
            if sug
            else " Kies hierboven <strong>tot 100 km</strong> om ruimer te zoeken."
        )
        nearest_html = (
            f"De dichtstbijzijnde locatie met openbare cijfers voor <strong>{esc(proc_name.lower())}</strong> is "
            f"<strong>{esc(nearest['display_name'])}</strong> op circa "
            f"<strong class=\"bv-num\">{dist_km} km</strong>.{radius_hint}"
        )
    else:
        nearest_html = "Kies hierboven een grotere reisafstand om ziekenhuizen in de regio te bekijken."

    st.markdown(
        compact_html(
            f"""
            <section class="bv-guidance-card" aria-live="polite">
              <p class="bv-guidance-title">{ICONS["info"]} Geen ziekenhuizen met cijfers binnen {int(radius)} km</p>
              <p style="margin:0 0 8px 0;">
                Binnen <strong class="bv-num">{int(radius)} km</strong> hebben wij geen locatie gevonden die deze operatie
                uitvoert of hierover cijfers aanlevert. {nearest_html}
              </p>
              <p style="margin:0; font-size:0.875rem;">
                Goed om te weten: ziekenhuisgroepen met meerdere vestigingen leveren hun kwaliteitsdata bij
                Zorginstituut Nederland vaak aan op het adres van de hoofdlocatie.
              </p>
            </section>
            """
        ),
        unsafe_allow_html=True,
    )


def render_verdict_banner(
    near: pd.DataFrame,
    radius: int,
    chosen: str,
    directory: dict[str, Any],
    contract_index: dict[str, Any],
    procedure_id: str,
) -> None:
    """Answer-first summary banner connecting hospital quality to chosen insurer coverage."""
    n_total = len(near)
    better = near[near["quality_verdict"] == "boven_gemiddeld"]
    n_good = len(better)

    total_phrase = (
        f"1 ziekenhuis of kliniek binnen {int(radius)} km (overzicht van ziekenhuizen)"
        if n_total == 1
        else f"{n_total} ziekenhuizen en klinieken binnen {int(radius)} km"
    )
    if n_good > 0:
        good_phrase = (
            "1 scoort aantoonbaar beter dan gemiddeld"
            if n_good == 1
            else f"{n_good} scoren aantoonbaar beter dan gemiddeld"
        )
        top_items: list[str] = []
        for r in better.head(2).itertuples():
            w_part = ""
            if pd.notna(r.wait_weeks) and getattr(r, "wait_type", "") == "behandeling":
                wv = float(r.wait_weeks)
                w_str = "< 1 wk" if wv < 0.5 else f"± {round(wv)} wk wachttijd"
                w_part = f", {w_str}"
            top_items.append(f"<strong>{esc(r.display_name)}</strong> ({round(float(r.distance_km))} km{w_part})")
        sub_text = "Dichtstbijzijnde betere keuze: " + " en ".join(top_items) + "."
    else:
        good_phrase = "geen daarvan scoort aantoonbaar beter dan gemiddeld"
        sub_text = (
            "De ziekenhuizen binnen deze afstand presteren vergelijkbaar met het landelijk gemiddelde, "
            "of hebben nog geen afzonderlijk beoordeelde uitkomsten."
        )

    if chosen != ALL_INSURERS and n_good > 0:
        concern = directory["concern_of"].get(chosen, "")
        n_signed = n_soft = n_talks = n_none = 0
        for r in better.itertuples():
            ck = contract_key(r.organisatie_agb, r.location_key)
            c_row = fast_contract_for(
                contract_index, ck, concern, chosen, location_key=r.location_key, procedure_id=procedure_id
            )
            st_key = normalized_contract_status(c_row)
            if st_key in ("gecontracteerd", "gecontracteerd_met_plafond"):
                n_signed += 1
            elif st_key == "vergoed_als_contract":
                n_soft += 1
            elif st_key == "in_onderhandeling":
                n_talks += 1
            elif st_key in ("geen_contract", "plafond_bereikt"):
                n_none += 1

        target_lbl = "dit betere ziekenhuis" if n_good == 1 else f"de {n_good} betere ziekenhuizen"
        parts_cov: list[str] = []
        if n_signed:
            parts_cov.append(f"<strong>{n_signed}</strong> met vastgelegd contract")
        if n_soft:
            parts_cov.append(f"<strong>{n_soft}</strong> wel vergoed terwijl gesprekken voor 2027 lopen")
        if n_talks:
            parts_cov.append(f"<strong>{n_talks}</strong> nog in onderhandeling")
        if n_none:
            parts_cov.append(f"<strong>{n_none}</strong> zonder contract")
        if not parts_cov:
            cov_detail = "de contractstatus voor 2027 is nog niet gepubliceerd."
        else:
            cov_detail = ", ".join(parts_cov) + "."

        insurer_box = (
            f"<strong>Jouw verzekeraar ({esc(chosen)}):</strong> voor {target_lbl} geldt op dit moment: "
            f"{cov_detail} Bekijk per kaart of er een omzetplafond of budgetpolis-uitzondering geldt."
        )
    elif n_good > 0:
        insurer_box = (
            "<strong>Vergoeding 2027:</strong> zie op elke kaart direct de status bij "
            "Zilveren Kruis, VGZ, CZ en Menzis, of vergelijk de bijbehorende polissen direct onder de betere ziekenhuizen."
        )
    else:
        insurer_box = (
            "<strong>Zorgverzekering:</strong> lees hieronder wat dit betekent voor je polis in 2027 "
            "en welk ziekenhuis buiten deze straal wél aantoonbaar beter scoort."
        )

    st.markdown(
        compact_html(
            f"""
            <section class="bv-verdict-banner" aria-label="Samenvatting zoekresultaat">
              <div class="bv-verdict-grid">
                <div>
                  <p class="bv-verdict-lead bv-num">{esc(total_phrase)} — {esc(good_phrase)}.</p>
                  <p class="bv-verdict-sub bv-num">{sub_text}</p>
                </div>
                <div class="bv-verdict-insurer bv-num">{insurer_box}</div>
              </div>
            </section>
            """
        ),
        unsafe_allow_html=True,
    )


def render_map_and_legend(
    near: pd.DataFrame,
    coords: tuple[float, float],
    radius: int,
    badges_catalog: dict[str, tuple[str, str, str, list[int]]],
    order: list[str],
) -> None:
    """Render framed PyDeck map with co-located pin offsets, white strokes, HTML tooltips, and flush legend."""
    pts = apply_map_coordinate_offsets(near)
    pts["color"] = pts["quality_verdict"].map(lambda v: badges_catalog[v][3])

    def _row_tooltip(r: Any) -> str:
        v_txt = badges_catalog[r.quality_verdict][0]
        w_txt = ""
        if pd.notna(r.wait_weeks):
            wv = float(r.wait_weeks)
            wt = "< 1 week" if wv < 0.5 else f"± {round(wv)} wkn"
            w_txt = f" · Wachttijd: {wt}"
        return (
            f"<div style='font-weight:700;margin-bottom:2px;'>{esc(r.display_name)}</div>"
            f"<div>{esc(v_txt)} · {round(float(r.distance_km))} km{esc(w_txt)}</div>"
        )

    pts["tooltip_html"] = [_row_tooltip(r) for r in pts.itertuples()]
    you = pd.DataFrame(
        [
            {
                "map_lat": float(coords[0]),
                "map_lon": float(coords[1]),
                "tooltip_html": "<div style='font-weight:700;'>Jouw gekozen postcode</div>",
            }
        ]
    )

    zoom = 11.0 if radius <= 10 else 10.2 if radius <= 15 else 9.3 if radius <= 25 else 8.2 if radius <= 50 else 7.2
    deck = pdk.Deck(
        map_style="light",
        initial_view_state=pdk.ViewState(latitude=float(coords[0]), longitude=float(coords[1]), zoom=zoom),
        layers=[
            pdk.Layer(
                "ScatterplotLayer",
                pts,
                get_position="[map_lon, map_lat]",
                get_fill_color="color",
                get_line_color=[255, 255, 255],
                stroked=True,
                line_width_min_pixels=2,
                get_radius=950,
                radius_min_pixels=8,
                radius_max_pixels=16,
                pickable=True,
            ),
            pdk.Layer(
                "ScatterplotLayer",
                you,
                get_position="[map_lon, map_lat]",
                get_fill_color=MAP_COLORS["you"],
                get_line_color=[255, 255, 255],
                stroked=True,
                line_width_min_pixels=2.5,
                get_radius=500,
                radius_min_pixels=7,
                radius_max_pixels=12,
                pickable=True,
            ),
        ],
        tooltip={
            "html": "{tooltip_html}",
            "style": {
                "backgroundColor": "#142321",
                "color": "#FAF8F4",
                "fontFamily": "Plus Jakarta Sans, sans-serif",
                "fontSize": "13.5px",
                "borderRadius": "8px",
                "padding": "8px 12px",
                "lineHeight": "1.4",
            },
        },
    )
    st.pydeck_chart(deck, height=295)

    present = set(near["quality_verdict"])
    shown_kinds = [v for v in order if v in present]
    legend_items = "".join(
        f'<span class="bv-legend-item">'
        f'<span class="bv-legend-dot" style="background:rgb({",".join(map(str, badges_catalog[v][3]))})"></span>'
        f"{esc(badges_catalog[v][0])}</span>"
        for v in shown_kinds
    )
    you_rgb = ",".join(map(str, MAP_COLORS["you"]))
    st.markdown(
        compact_html(
            f"""
            <div class="bv-map-legend" aria-label="Kaartlegenda">
              {legend_items}
              <span class="bv-legend-item">
                <span class="bv-legend-dot" style="background:rgb({you_rgb})"></span>Jouw postcode
              </span>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


def _clean_drawer_title(title: str) -> str:
    return title.replace("Heroperatie binnen drie jaar", "Heroperatie binnen 3 jaar")


def _clean_drawer_measured(title: str, measured: str) -> str:
    text = measured
    if title == "Herstel volgens patiënten" and text.startswith("Patiënten: "):
        text = text[len("Patiënten: ") :]
        if text[:1].islower():
            text = text[0].upper() + text[1:]
    # Clean double parentheses '(schaal 0 tot 48) (landelijk 19)' -> 'op schaal 0–48 (landelijk 19)'
    text = re.sub(
        r"\(schaal\s+(\d+)\s+tot\s+(\d+)\)\s*\((landelijk\s+[^)]+)\)",
        r"op schaal \1–\2 (\3)",
        text,
    )
    return text


def _clean_drawer_verdict(verdict_str: str) -> str:
    return verdict_str.lstrip("✓✗ ").strip()


def _build_drawer_html(
    row: Any,
    profile: pd.DataFrame,
    trend: pd.DataFrame,
    show_worse: bool,
) -> str:
    """Build integrated <details class='bv-drawer'> HTML without extra SQL queries or emoji leaks."""
    shown = profile[profile["verdict"].isin(["beter", "slechter", "gemiddeld"])].copy()

    if shown.empty:
        reasons = profile["position"].dropna().astype(str).tolist() if "position" in profile.columns else []
        joined_r = " ".join(reasons).lower()
        if "respons" in joined_r:
            detail_why = (
                "Voor deze locatie zijn over dit verslagjaar geen vergelijkbare uitkomstcijfers beschikbaar, "
                "onder meer omdat minder dan de helft van de patiënten vooraf de vragenlijst invulde."
            )
        elif "20 patiënten" in joined_r or "te weinig" in joined_r:
            detail_why = (
                "Voor deze locatie was het aantal standaardoperaties in deze groep te klein om eerlijk met het "
                "landelijk gemiddelde te vergelijken."
            )
        else:
            detail_why = (
                "Voor deze locatie zijn over dit verslagjaar geen onderling vergelijkbare uitkomstcijfers gepubliceerd "
                "(bijvoorbeeld doordat een ziekenhuis vooral complexe verwijs- of hersteloperaties uitvoert)."
            )
        vol_note = ""
        if pd.notna(row.volume) and float(row.volume) > 0:
            vol_fmt = f"{int(round(float(row.volume))):,}".replace(",", ".")
            vol_note = f" Op deze locatie vonden ± {vol_fmt} van deze operaties plaats."
        body_inner = (
            f'<p class="bv-drawer-note" style="margin-top:0 !important;">'
            f"{esc(detail_why)} Dit betekent <strong>niet</strong> dat de zorg op deze locatie minder goed is.{esc(vol_note)}"
            f"</p>"
        )
    else:
        has_concrete_prom = shown["indicator"].astype(str).str.contains(
            "functie van de|pijn|eigen gezondheidscijfer", na=False
        ).any()
        # Filter abstract 0-1 EQ-5D 'algemene gezondheid' BEFORE both indicator rendering AND trend_sentences()
        if has_concrete_prom:
            shown = shown[~shown["indicator"].astype(str).str.contains("algemene gezondheid", na=False)].copy()

        domains = domain_verdicts(shown.assign(indicator_nl=shown["indicator"]))
        groups: dict[str, list[str]] = {}
        for r in shown.to_dict("records"):
            raw_title, raw_measured, (css, raw_verdict) = explain(r)
            title = _clean_drawer_title(raw_title)
            measured = _clean_drawer_measured(raw_title, raw_measured)
            verdict = _clean_drawer_verdict(raw_verdict)
            domain = domain_of(r["indicator"])
            if css in ("beter", "slechter") and domain and domains.get(domain) not in (css,):
                tone = "iets gunstiger" if css == "beter" else "iets minder gunstig"
                css, verdict = "avg", f"op dit punt {tone}, maar over het geheel geen duidelijk verschil"
            if not show_worse and css == "slechter":
                css, verdict = "avg", "niet duidelijk beter"

            n = pd.to_numeric(r.get("denominator"), errors="coerce")
            size = f" · {int(n):,} patiënten".replace(",", ".") if pd.notna(n) and n > 0 else ""
            groups.setdefault(title, []).append(
                f'<div class="bv-fact-row">{esc(measured)}{esc(size)} · '
                f'<span class="bv-fact-verdict {esc(css)}">{esc(verdict)}</span></div>'
            )

        fact_blocks = [
            f'<div class="bv-fact-group"><div class="bv-fact-title">{esc(title)}</div>{"".join(items)}</div>'
            for title, items in groups.items()
        ]

        unjudged = profile[
            profile["indicator"].astype(str).str.startswith("Verbetering volgens patiënt na 12")
            & profile["verdict"].isna()
            & profile["position"].notna()
        ]
        if not unjudged.empty and "Herstel volgens patiënten" not in groups:
            reason = str(unjudged["position"].iloc[0]).lower()
            why = (
                "te weinig patiënten vulden vooraf of achteraf de vragenlijst in"
                if "respons" in reason or "patiënten" in reason
                else "de aangeleverde cijfers waren niet onderling vergelijkbaar"
            )
            fact_blocks.append(
                '<div class="bv-fact-group"><div class="bv-fact-title">Herstel volgens patiënten</div>'
                f'<div class="bv-fact-row"><span class="bv-fact-verdict avg">geen oordeel: {esc(why)}</span></div></div>'
            )

        year = int(shown["verslagjaar"].max())
        trend_filtered = trend
        if not trend_filtered.empty:
            if has_concrete_prom:
                trend_filtered = trend_filtered[
                    ~trend_filtered["indicator"].astype(str).str.contains("algemene gezondheid", na=False)
                ]
            if not trend_filtered.empty:
                last_yr = trend_filtered.groupby("indicator")["verslagjaar"].transform("max")
                trend_filtered = trend_filtered[
                    (last_yr == year) & trend_filtered["indicator"].isin(shown["indicator"])
                ]

        sentences = trend_sentences(trend_filtered)
        if not show_worse:
            sentences = [s for s in sentences if "slechter" not in s]

        trend_html = ""
        if sentences:
            t_items = "".join(
                f'<div class="bv-trend-item">{ICONS["trend"]}<span>{esc(s)}</span></div>'
                for s in sentences
            )
            trend_html = f'<div class="bv-trend-list">{t_items}</div>'

        vol_line = ""
        if pd.notna(row.volume) and float(row.volume) > 0:
            vol_fmt = f"{int(round(float(row.volume))):,}".replace(",", ".")
            vol_line = f" Op deze locatie vonden ± {vol_fmt} van deze operaties per jaar plaats."

        body_inner = (
            "".join(fact_blocks)
            + trend_html
            + f'<p class="bv-drawer-note">Cijfers over {year}, bron: Zorginstituut Nederland (Zorginzicht). '
            "Kleine verschillen kunnen door toeval of gewone spreiding ontstaan; dan spreken we van "
            f'"rond het gemiddelde" of "niet duidelijk anders".{esc(vol_line)}</p>'
        )

    return (
        '<details class="bv-drawer">'
        '<summary class="bv-drawer-summary">'
        "<span>Waarom dit oordeel? Bekijk gemeten uitkomsten en toelichting</span>"
        f"{ICONS['chevron']}"
        "</summary>"
        f'<div class="bv-drawer-body">{body_inner}</div>'
        "</details>"
    )


def _contract_provenance_html(row: dict | None, chosen: str, fallback_url: str | None) -> str:
    if not row:
        link = _external_link(fallback_url, "Controleer zorgzoeker")
        return (
            f'<div class="bv-provenance">Contractstatus 2027 voor deze locatie is nog niet bevestigd. '
            f"{link}</div>"
        )

    origin = row.get("origin")
    who = (
        "zorgzoeker van de verzekeraar"
        if origin == "verzekeraar"
        else "website van het ziekenhuis"
        if origin == "ziekenhuis"
        else "gecontroleerde opgave"
    )
    date_str = (
        f" (peildatum {esc(nice_date(row['peildatum']))})"
        if isinstance(row.get("peildatum"), str) and row["peildatum"].strip()
        else ""
    )
    notes: list[str] = [f"Bron: {who}{date_str}."]
    inherited = row.get("inherited_from")
    if inherited:
        notes.append(
            f"Volgt het contract van hoofdmerk {esc(str(inherited))} "
            f"(geldt bij een gewone naturapolis meestal ook voor {esc(chosen)})."
        )
    if row.get("status") == "plafond_bereikt":
        notes.append("Let op: omzetplafond bereikt (vraag vooraf of nieuwe patiënten terechtkunnen).")
    elif has_plafond(row):
        notes.append("Let op: er geldt een omzetplafond (kan later in het jaar vol raken voor nieuwe patiënten).")
    if origin == "verzekeraar":
        notes.append("Geldt voor de gewone naturapolis; bij een budgetpolis doen soms minder locaties mee.")

    src_url = row.get("source_url") or fallback_url
    link = _external_link(src_url, "Controleer bij verzekeraar")
    return f'<div class="bv-provenance">{" ".join(notes)} {link}</div>'


def render_hospital_card(
    row: Any,
    judged_for_loc: pd.DataFrame,
    profile_for_loc: pd.DataFrame,
    trend_for_loc: pd.DataFrame,
    badges_catalog: dict[str, tuple[str, str, str, list[int]]],
    chosen: str,
    directory: dict[str, Any],
    contract_index: dict[str, Any],
    has_contracts: bool,
    procedure_id: str,
    show_worse: bool,
) -> None:
    """Render a cohesive .bv-card with clinical highlights, spelled-out contracts, and flush <details> drawer."""
    v_text, v_css, v_icon, _ = badges_catalog[row.quality_verdict]
    card_cls = "bv-card bv-card-good" if row.quality_verdict == "boven_gemiddeld" else "bv-card"

    vol_str = (
        f" · ± {int(round(float(row.volume))):,} operaties/jaar".replace(",", ".")
        if pd.notna(row.volume) and float(row.volume) > 0
        else ""
    )
    year_str = f" · cijfers {int(row.verslagjaar)}" if pd.notna(row.verslagjaar) else ""
    dist_val = max(1, round(float(row.distance_km))) if float(row.distance_km) >= 0.5 else 0
    dist_txt = "< 1 km" if dist_val == 0 else f"{dist_val} km"

    highlights = [
        (v, s)
        for v, s in domain_highlights(judged_for_loc)
        if show_worse or v == "beter"
    ]
    points_html = ""
    if highlights:
        li_items = "".join(
            f'<li class="{esc(v)}">{ICONS["check"] if v == "beter" else ICONS["alert"]}<span>{esc(s)}</span></li>'
            for v, s in highlights
        )
        points_html = f'<ul class="bv-points">{li_items}</ul>'

    wait_html = ""
    if pd.notna(row.wait_weeks):
        w_val = float(row.wait_weeks)
        weeks_txt = "< 1 week" if w_val < 0.5 else f"± {round(w_val)} {'week' if round(w_val) == 1 else 'weken'}"
        old = (pd.Timestamp.now() - pd.Timestamp(row.wait_date)).days > 120 if pd.notna(row.wait_date) else False
        date_lbl = nice_date(row.wait_date) if pd.notna(row.wait_date) else ""
        old_lbl = " · oudere meting" if old else ""
        if getattr(row, "wait_type", "") == "behandeling":
            w_main = f"Wachttijd tot operatie: <strong>{esc(weeks_txt)}</strong>"
            w_qual = f"(na eerste gesprek op polikliniek · opgave ziekenhuis via NZa, {esc(date_lbl)}{old_lbl})"
        else:
            w_main = f"Eerste afspraak polikliniek: <strong>{esc(weeks_txt)}</strong>"
            w_qual = f"(wachttijd operatie niet gemeld · opgave ziekenhuis via NZa, {esc(date_lbl)}{old_lbl})"
        wait_html = (
            f'<div class="bv-wait">{ICONS["clock"]}'
            f'<div>{w_main} <span class="bv-wait-qual">{w_qual}</span></div></div>'
        )

    casemix_html = ""
    if row.provider_kind == "Academisch ziekenhuis":
        casemix_html = (
            '<div class="bv-casemix-note">Patiëntenmix: academisch ziekenhuis — behandelt vaker patiënten '
            "met complexe klachten, bijkomende aandoeningen of hersteloperaties.</div>"
        )
    elif row.provider_kind == "Zelfstandige kliniek":
        casemix_html = (
            '<div class="bv-casemix-note">Patiëntenmix: zelfstandige kliniek — richt zich op planbare zorg; '
            "patiënten met hogere medische risico's worden soms doorverwezen naar een ziekenhuis.</div>"
        )

    ck = contract_key(row.organisatie_agb, row.location_key)
    concerns = directory["concerns"]
    brand_by_concern = directory["brand_by_concern"]
    main_label_by_concern = directory["main_label_by_concern"]
    care_finders = directory["care_finder_by_concern"]

    if chosen != ALL_INSURERS:
        chosen_concern = directory["concern_of"].get(chosen, "")
        mine = (
            fast_contract_for(
                contract_index, ck, chosen_concern, chosen, location_key=row.location_key, procedure_id=procedure_id
            )
            if has_contracts
            else None
        )
        st_key = normalized_contract_status(mine)
        st_label, st_css = CONTRACT_UI.get(st_key, CONTRACT_UI["onbekend"])
        badge_cls = {
            "ok": "good",
            "soft": "good",
            "wait": "warn",
            "no": "bad",
            "unknown": "none",
        }.get(st_css, "none")
        prov_html = _contract_provenance_html(mine, chosen, care_finders.get(chosen_concern))
        contracts_html = (
            '<div class="bv-contracts-strip">'
            '<div class="bv-contract-single">'
            f'<span class="bv-badge {badge_cls}">{esc(chosen)} · {esc(st_label)}</span>'
            "</div>"
            f"{prov_html}"
            "</div>"
        )
    else:
        cells: list[str] = []
        latest_dates: list[pd.Timestamp] = []
        for concern in concerns:
            main_lbl = main_label_by_concern.get(concern, concern)
            c_row = (
                fast_contract_for(
                    contract_index, ck, concern, main_lbl, location_key=row.location_key, procedure_id=procedure_id
                )
                if has_contracts
                else None
            )
            if c_row and c_row.get("peildatum"):
                ts = to_date(c_row.get("peildatum"))
                if pd.notna(ts):
                    latest_dates.append(ts)
            st_key = normalized_contract_status(c_row)
            st_label, st_css = CONTRACT_UI.get(st_key, CONTRACT_UI["onbekend"])
            b_name = brand_by_concern.get(concern, concern)
            src_url = (c_row or {}).get("source_url") or care_finders.get(concern)
            link_html = _external_link(src_url, "Zorgzoeker")
            cells.append(
                f'<div class="bv-contract-cell {st_css}">'
                f'<div class="bv-contract-brand"><span>{esc(b_name)}</span>{link_html}</div>'
                f'<div class="bv-contract-status">{esc(st_label)}</div>'
                "</div>"
            )
        peil_note = (
            f" · peildatum {esc(nice_date(max(latest_dates)))}"
            if latest_dates
            else ""
        )
        contracts_html = (
            '<div class="bv-contracts-strip">'
            f'<div class="bv-contracts-label">Contractstatus 2027 per hoofdmerk (gewone naturapolis{peil_note})</div>'
            f'<div class="bv-contract-grid">{"".join(cells)}</div>'
            "</div>"
        )

    drawer_html = _build_drawer_html(row, profile_for_loc, trend_for_loc, show_worse=show_worse)

    st.markdown(
        compact_html(
            f"""
            <article class="{card_cls}">
              <div class="bv-card-header">
                <div class="bv-card-heading-group">
                  <h3 class="bv-card-title">{esc(row.display_name)}</h3>
                  <div class="bv-meta">{esc(row.provider_kind)}{esc(vol_str)}{esc(year_str)}</div>
                </div>
                <div class="bv-card-badges">
                  <span class="bv-distance">{esc(dist_txt)}</span>
                  <span class="bv-badge {esc(v_css)}">{v_icon}<span>{esc(v_text)}</span></span>
                </div>
              </div>
              {points_html}
              {wait_html}
              {casemix_html}
              {contracts_html}
              {drawer_html}
            </article>
            """
        ),
        unsafe_allow_html=True,
    )


def _policy_row_html(r: Any, highlight: bool = False) -> str:
    premie_amount = fmt_eur(float(r.premie)) if pd.notna(r.premie) else "Premie onbekend"
    premie_unit = " /mnd" if pd.notna(r.premie) else ""
    pct = pd.to_numeric(getattr(r, "vergoeding_niet_gecontracteerd_pct", None), errors="coerce")
    ptype_raw = str(getattr(r, "polis_type", "") or "")
    ptype_label = {
        "natura": "Naturapolis",
        "combinatie": "Combinatiepolis (vrije keuze*)",
        "budget": "Budgetpolis (selectief netwerk)",
    }.get(ptype_raw, ptype_raw.capitalize() if ptype_raw else "Basisverzekering")

    n = int(r.betere_ziekenhuizen)
    of = (lambda k: "" if n == 1 else f"{int(k)} van {n} ")

    pills: list[str] = []
    if r.echt_contract:
        plafond_suffix = (
            f" ({int(r.met_plafond)} met plafond)" if getattr(r, "met_plafond", 0) else ""
        )
        pills.append(
            f'<span class="bv-access-pill ok">{ICONS["check"]}'
            f"<span>{esc(of(r.echt_contract))}Contract: volledig vergoed{esc(plafond_suffix)}</span></span>"
        )
    if r.vergoed_in_gesprek:
        pills.append(
            f'<span class="bv-access-pill soft">{ICONS["check"]}'
            f"<span>{esc(of(r.vergoed_in_gesprek))}Wel vergoed (nog in gesprek)</span></span>"
        )
    if r.vrij:
        pills.append(
            f'<span class="bv-access-pill ok">{ICONS["check"]}'
            f"<span>{esc(of(r.vrij))}Vergoed zonder contract*</span></span>"
        )
    if r.nog_in_gesprek:
        pills.append(
            f'<span class="bv-access-pill wait">{ICONS["clock"]}'
            f"<span>{esc(of(r.nog_in_gesprek))}Nog in gesprek voor 2027</span></span>"
        )
    if r.echt_geen_contract:
        pct_txt = f" (max. {int(pct)}%)" if pd.notna(pct) else ""
        pills.append(
            f'<span class="bv-access-pill no">{ICONS["alert"]}'
            f"<span>{esc(of(r.echt_geen_contract))}Geen contract: deels zelf betalen{esc(pct_txt)}</span></span>"
        )
    if r.onbekend:
        lbl_unk = (
            f"{of(r.onbekend)}Budgetnetwerk nog niet bekend"
            if ptype_raw == "budget"
            else f"{of(r.onbekend)}Contract 2027 nog niet bekend"
        )
        pills.append(
            f'<span class="bv-access-pill unknown">{ICONS["info"]}<span>{esc(lbl_unk)}</span></span>'
        )

    collective_tag = str(getattr(r, "collective_tag", "") or "")
    collective_html = (
        f'<span class="bv-collective-tag">{esc(collective_tag)}</span>' if collective_tag else ""
    )
    src_link = _external_link(getattr(r, "source_url", None), "Premiebron")
    conf = getattr(r, "confirmed", None)
    unconf_txt = (
        "<span>Premie nog niet op eigen site bevestigd</span>"
        if conf is not None and not pd.isna(conf) and not conf
        else ""
    )

    row_cls = "bv-policy-row mine" if highlight else "bv-policy-row"
    return (
        f'<div class="{row_cls}">'
        '<div class="bv-policy-ident">'
        f'<div class="bv-policy-name">{esc(str(r.label))} – {esc(str(r.polis))}</div>'
        f'<div class="bv-policy-meta"><span class="bv-ptype-tag">{esc(ptype_label)}</span>'
        f"{collective_html}{src_link}{unconf_txt}</div>"
        "</div>"
        f'<div class="bv-policy-access">{"".join(pills)}</div>'
        '<div class="bv-policy-price">'
        f'<span class="bv-price-amount">{esc(premie_amount)}</span>'
        f'<span class="bv-price-unit">{esc(premie_unit)}</span>'
        "</div>"
        "</div>"
    )


def _build_policy_callout(
    table: pd.DataFrame,
    all_table: pd.DataFrame,
    n_better: int,
    chosen: str,
) -> str:
    """Compute honest primary summary callout from `table` (selected insurer when chosen != ALL_INSURERS,
    excluding closed employer collectives from the general public winner)."""
    what = "het betere ziekenhuis" if n_better == 1 else f"de {n_better} betere ziekenhuizen"
    pool = table if chosen != ALL_INSURERS else table[~table["is_closed_collective"]]
    if pool.empty:
        pool = table

    signed_all = pool[(pool["echt_contract"] == n_better) & pool["premie"].notna()].sort_values("premie")
    contract_or_reimb = pool[(pool["volledig"] == n_better) & pool["premie"].notna()].sort_values("premie")
    any_full = pool[(pool["vergoed"] == n_better) & pool["premie"].notna()].sort_values("premie")

    primary = ""
    chosen_best_premie: float | None = None
    chosen_covers_all = False

    if not signed_all.empty:
        b = signed_all.iloc[0]
        chosen_best_premie = float(b.premie)
        chosen_covers_all = True
        prefix = f"Voordeligste polis van {esc(chosen)}" if chosen != ALL_INSURERS else "Voordeligste open polis"
        primary = (
            f"<strong>{prefix} met vastgelegd contract voor {what}:</strong> "
            f"{esc(str(b.label))} – {esc(str(b.polis))} ({fmt_eur(float(b.premie))} /mnd)."
        )
    elif not contract_or_reimb.empty:
        b = contract_or_reimb.iloc[0]
        chosen_best_premie = float(b.premie)
        chosen_covers_all = True
        prefix = f"Voordeligste polis van {esc(chosen)}" if chosen != ALL_INSURERS else "Voordeligste open polis"
        primary = (
            f"<strong>{prefix} die {what} volledig vergoedt:</strong> "
            f"{esc(str(b.label))} – {esc(str(b.polis))} ({fmt_eur(float(b.premie))} /mnd; "
            "gesprekken voor 2027 lopen deels nog, maar vergoeding is toegezegd)."
        )
    elif not any_full.empty:
        b = any_full.iloc[0]
        chosen_best_premie = float(b.premie)
        chosen_covers_all = True
        prefix = f"Voordeligste polis van {esc(chosen)}" if chosen != ALL_INSURERS else "Voordeligste open polis"
        primary = (
            f"<strong>{prefix} waarmee je bij {what} terechtkunt:</strong> "
            f"{esc(str(b.label))} – {esc(str(b.polis))} ({fmt_eur(float(b.premie))} /mnd, "
            "via vrije ziekenhuiskeuze tot het marktconforme tarief*)."
        )
    elif chosen != ALL_INSURERS and not pool.empty:
        b = pool.sort_values(["vergoed", "nog_in_gesprek", "premie"], ascending=[False, False, True]).iloc[0]
        if int(b.nog_in_gesprek) > 0 and int(b.echt_geen_contract) == 0:
            primary = (
                f"<strong>Status bij {esc(chosen)}:</strong> met <em>{esc(str(b.polis))}</em> "
                f"({fmt_eur(float(b.premie))} /mnd) zijn voor {int(b.nog_in_gesprek)} van {n_better} "
                "betere ziekenhuizen de contractgesprekken voor 2027 nog bezig."
            )
        else:
            primary = (
                f"<strong>Status bij {esc(chosen)}:</strong> geen enkele basispolis van {esc(chosen)} "
                f"vergoedt op dit moment alle {n_better} betere ziekenhuizen volledig."
            )

    secondary = ""
    if chosen != ALL_INSURERS:
        open_other = all_table[(all_table["label"] != chosen) & (~all_table["is_closed_collective"]) & all_table["premie"].notna()]
        other_full = open_other[open_other["vergoed"] == n_better].sort_values("premie")
        if not other_full.empty:
            ob = other_full.iloc[0]
            if not chosen_covers_all:
                secondary = (
                    f" Wil je zeker bij {what} terechtkunnen? Dan biedt bijvoorbeeld "
                    f"<strong>{esc(str(ob.label))} – {esc(str(ob.polis))}</strong> ({fmt_eur(float(ob.premie))} /mnd) wel volledige dekking."
                )
            elif chosen_best_premie is not None and float(ob.premie) + 0.50 < chosen_best_premie:
                secondary = (
                    f" Ter vergelijking: bij andere verzekeraars is volledige dekking voor {what} beschikbaar vanaf "
                    f"{fmt_eur(float(ob.premie))} /mnd ({esc(str(ob.label))} – {esc(str(ob.polis))})."
                )

    if not primary:
        return ""
    return f'<div class="bv-policy-callout bv-num">{primary}{secondary}</div>'


def render_policy_section(
    near: pd.DataFrame,
    contracts: pd.DataFrame,
    contract_index: dict[str, Any],
    policies: pd.DataFrame,
    chosen: str,
    main_brand: str,
    radius: int,
    procedure_id: str,
    nearest_better: dict[str, Any] | None,
) -> None:
    """Render honest zero-better-hospital insurance guidance OR balanced quality-first policy comparison."""
    better = near[near["quality_verdict"] == "boven_gemiddeld"]
    n_better = len(better)

    if n_better == 0:
        if nearest_better:
            nb_dist = max(1, round(float(nearest_better["distance_km"])))
            nb_sug = nearest_better.get("suggested_radius")
            sug_txt = (
                f" — kies hierboven <strong>tot {nb_sug} km</strong> om dit ziekenhuis mee te nemen."
                if nb_sug and nb_sug > radius
                else "."
            )
            nearest_better_txt = (
                f"Het dichtstbijzijnde ziekenhuis dat landelijk wél aantoonbaar beter scoort voor deze operatie is "
                f"<strong>{esc(nearest_better['display_name'])}</strong> op circa "
                f"<strong class=\"bv-num\">{nb_dist} km</strong>{sug_txt}"
            )
        else:
            nearest_better_txt = (
                "Kies een grotere reisafstand om te bekijken of verderop een ziekenhuis aantoonbaar beter scoort."
            )

        st.markdown(
            compact_html(
                f"""
                <section class="bv-guidance-card">
                  <p class="bv-guidance-title">{ICONS["info"]} <span>Wat betekent dit voor je zorgverzekering?</span></p>
                  <p style="margin:0 0 8px 0;">
                    Binnen <strong class="bv-num">{int(radius)} km</strong> scoort geen enkel ziekenhuis aantoonbaar
                    beter dan het landelijk gemiddelde voor deze operatie. Een duurdere polis met vrije ziekenhuiskeuze
                    is binnen deze afstand dus niet nodig voor aantoonbaar betere gemeten behandelresultaten.
                  </p>
                  <p style="margin:0;">
                    Controleer op de ziekenhuiskaarten hieronder of jouw voorkeursziekenhuis een contract voor 2027 heeft.
                    {nearest_better_txt}
                  </p>
                </section>
                """
            ),
            unsafe_allow_html=True,
        )
        return

    all_table = enrich_policy_overview(near, contracts, contract_index, policies, procedure_id=procedure_id)
    if chosen != ALL_INSURERS:
        table = all_table[all_table["label"] == chosen].reset_index(drop=True)
        if table.empty:
            st.markdown(
                compact_html(
                    f"""
                    <section class="bv-policy-section">
                      <h2 class="bv-policy-title">Kun je met {esc(chosen)} naar de betere ziekenhuizen?</h2>
                      <p class="bv-policy-lead" style="margin-bottom:0;">
                        De afzonderlijke 2027-premies van <strong>{esc(chosen)}</strong> zijn nog niet rechtstreeks op de
                        eigen website van het merk bevestigd. Op de ziekenhuiskaarten hierboven en hieronder zie je de
                        contracten van hoofdmerk <strong>{esc(main_brand)}</strong>; voor een gewone naturapolis gelden die
                        doorgaans ook voor {esc(chosen)}. Controleer voor de zekerheid altijd de polisvoorwaarden van {esc(chosen)}.
                      </p>
                    </section>
                    """
                ),
                unsafe_allow_html=True,
            )
            return
    else:
        table = all_table

    what = "het betere ziekenhuis" if n_better == 1 else f"de {n_better} betere ziekenhuizen"
    whose = "" if chosen == ALL_INSURERS else f" van {esc(chosen)}"
    lead_note = (
        "Hieronder zie je zowel reguliere naturapolissen als combinatiepolissen met vrije keuze, "
        "gesorteerd op dekking van de betere ziekenhuizen en maandpremie."
        if chosen == ALL_INSURERS
        else f"Overzicht van alle gecontroleerde 2027-basispolissen van {esc(chosen)}."
    )
    callout_html = _build_policy_callout(table, all_table, n_better=n_better, chosen=chosen)

    initial_df, rest_df = select_balanced_policies(table, chosen=chosen, max_initial=8)
    rows_html = "".join(
        _policy_row_html(r, highlight=(chosen != ALL_INSURERS)) for r in initial_df.itertuples()
    )

    caveats: list[str] = [
        "Verplicht eigen risico: voor ziekenhuiszorg betaal je altijd eerst je eigen risico (€ 385 in 2027), ook bij een volledig gecontracteerd ziekenhuis."
    ]
    has_better_zbc = (better["provider_kind"] == "Zelfstandige kliniek").any()
    if all_table["vrij"].sum() > 0:
        zbc_extra = (
            " Let extra op bij een zelfstandige kliniek zonder contract: vraag vooraf of het tarief binnen dat marktconforme bedrag valt."
            if has_better_zbc
            else ""
        )
        caveats.append(
            "* Combinatiepolis zonder contract: vergoedt niet-gecontracteerde ziekenhuiszorg tot het gebruikelijke (marktconforme) tarief."
            + zbc_extra
        )
    if (all_table["polis_type"].astype(str) == "budget").any():
        caveats.append(
            "Budgetpolis (selectief netwerk): verzekeraars sluiten voor budgetpolissen vaak met minder ziekenhuizen een contract dan hun algemene zorgzoeker toont. Controleer dit altijd vóór het afsluiten."
        )
    if all_table["nog_in_gesprek"].sum() > 0:
        caveats.append(
            "Nog in gesprek voor 2027: tussen november en januari ronden verzekeraars en ziekenhuizen veel jaarcontracten nog af. Dit overzicht wordt twee keer per week bijgewerkt."
        )
    caveats_html = '<ul class="bv-caveat-list">' + "".join(f"<li>{esc(c)}</li>" for c in caveats) + "</ul>"

    st.markdown(
        compact_html(
            f"""
            <section class="bv-policy-section">
              <h2 class="bv-policy-title">Welke polis{whose} vergoedt {esc(what)}?</h2>
              <p class="bv-policy-lead">{esc(lead_note)}</p>
              {callout_html}
              <div class="bv-policy-list">{rows_html}</div>
              {caveats_html}
            </section>
            """
        ),
        unsafe_allow_html=True,
    )

    if not rest_df.empty:
        with st.expander(f"Toon alle {len(table)} gecontroleerde polissen (inclusief budget- en werkgeverspolissen)"):
            st.markdown(
                compact_html(
                    '<div class="bv-policy-list">'
                    + "".join(_policy_row_html(r) for r in rest_df.itertuples())
                    + "</div>"
                ),
                unsafe_allow_html=True,
            )

    if chosen != ALL_INSURERS:
        other_open, _ = select_balanced_policies(
            all_table[all_table["label"] != chosen].reset_index(drop=True),
            chosen=ALL_INSURERS,
            max_initial=8,
        )
        if not other_open.empty:
            with st.expander("Vergelijk met polissen van andere verzekeraars"):
                st.markdown(
                    compact_html(
                        '<div class="bv-policy-list">'
                        + "".join(_policy_row_html(r) for r in other_open.itertuples())
                        + "</div>"
                    ),
                    unsafe_allow_html=True,
                )


def render_section_heading(title: str, subtitle: str = "") -> None:
    sub_html = f'<span class="bv-section-sub">{esc(subtitle)}</span>' if subtitle else ""
    st.markdown(
        compact_html(
            f"""
            <div class="bv-section-header">
              <h2 class="bv-section-title">{esc(title)}</h2>
              {sub_html}
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


def render_checklist_and_colophon(
    near: pd.DataFrame | None,
    contracts: pd.DataFrame,
) -> None:
    """Render 3-step patient preparation checklist + 3-column official sources/methodology/trust colophon."""
    qual_year = "2025"
    wait_peil = "recentste opgave"
    if near is not None and not near.empty:
        if "verslagjaar" in near.columns and near["verslagjaar"].notna().any():
            qual_year = str(int(near["verslagjaar"].dropna().max()))
        if "wait_date" in near.columns and near["wait_date"].notna().any():
            wait_peil = nice_date(near["wait_date"].dropna().max())

    contract_peil = "nov 2026"
    if not contracts.empty and "peildatum" in contracts.columns:
        c_dates = contracts["peildatum"].map(to_date).dropna()
        if not c_dates.empty:
            contract_peil = nice_date(c_dates.max())

    st.markdown(
        compact_html(
            f"""
            <section class="bv-checklist" aria-label="Checklist voor je gesprek">
              <h2 class="bv-colophon-title" style="font-size:1.3rem !important;">Goed voorbereid naar arts en verzekeraar</h2>
              <div class="bv-checklist-grid">
                <div class="bv-step-item">
                  <div class="bv-step-num">Stap 1 · Medische keuze</div>
                  <div class="bv-step-title">Bespreek met je (huis)arts wat bij je past</div>
                  <div class="bv-step-body">
                    Vraag of een zelfstandige kliniek past bij jouw algehele gezondheid, of dat een algemeen of
                    academisch ziekenhuis verstandiger is voor de verwijzing.
                  </div>
                </div>
                <div class="bv-step-item">
                  <div class="bv-step-num">Stap 2 · Vergoeding checken</div>
                  <div class="bv-step-title">Controleer polis en eventueel plafond</div>
                  <div class="bv-step-body">
                    Check vóór je eerste afspraak bij je verzekeraar of jouw polis (zeker bij een budgetpolis)
                    deze locatie in 2027 vergoedt en of er geen patiëntenstop geldt.
                  </div>
                </div>
                <div class="bv-step-item">
                  <div class="bv-step-num">Stap 3 · Eigen kosten</div>
                  <div class="bv-step-title">Houd rekening met het eigen risico</div>
                  <div class="bv-step-body bv-num">
                    Voor een operatie of polikliniekbezoek betaal je altijd eerst je verplichte eigen risico
                    (€ 385 in 2027), ook als het ziekenhuis volledig gecontracteerd is.
                  </div>
                </div>
              </div>
            </section>

            <footer class="bv-colophon" aria-label="Bronnen, methode en verantwoording">
              <div class="bv-colophon-grid">
                <div>
                  <h3 class="bv-colophon-title">Directe officiële bronnen</h3>
                  <ul class="bv-colophon-list bv-num">
                    <li><strong>Behandelresultaten:</strong> Zorginstituut Nederland (Zorginzicht openbare data, verslagjaar {esc(qual_year)}).</li>
                    <li><strong>Wachttijden:</strong> Nederlandse Zorgautoriteit (NZa open data, peildatum {esc(wait_peil)}; ziekenhuisopgave).</li>
                    <li><strong>Contracten &amp; premies 2027:</strong> Eigen zorgzoekers en polisvoorwaarden van Zilveren Kruis, VGZ, CZ en Menzis (peildatum {esc(contract_peil)}).</li>
                    <li><strong>Locaties &amp; registratie:</strong> PDOK Locatieserver en AGB-register (bron: Vektis). Wij gebruiken geen commerciële vergelijkers of reviewplatforms.</li>
                  </ul>
                </div>
                <div>
                  <h3 class="bv-colophon-title">Hoe wij kwaliteit beoordelen</h3>
                  <p class="bv-colophon-text bv-num">
                    Wij tonen geen misleidende ranglijst, maar statistische bandbreedtes per grootteklasse:
                    <strong>Beter dan gemiddeld</strong> vereist minstens 80%-zekerheid op ten minste één uitkomst en nergens slechter;
                    <strong>Slechter dan gemiddeld</strong> geldt pas bij een streng 95%-verschil na correctie voor gewone spreiding.
                  </p>
                  <p class="bv-colophon-text" style="margin-bottom:0 !important;">
                    <strong>Patiëntenmix:</strong> bij heup- en knieprothesen zijn heroperaties en vragenlijsten gecorrigeerd voor leeftijd en gezondheid, maar wondinfecties en staar niet. Academische ziekenhuizen behandelen vaker complexe patiënten dan zelfstandige klinieken.
                  </p>
                </div>
                <div>
                  <h3 class="bv-colophon-title">Onafhankelijk &amp; geen advies</h3>
                  <p class="bv-colophon-text">
                    <strong>100% onafhankelijk — geen provisie:</strong> Beterverzekerd ontvangt geen vergoeding van verzekeraars of klinieken en slaat je ingevulde postcode niet op.
                  </p>
                  <p class="bv-colophon-text" style="margin-bottom:0 !important;">
                    <strong>Disclaimer:</strong> dit overzicht biedt feitelijke brondata en is geen medisch of financieel advies. Bespreek je behandelkeuze met je arts en controleer vóór een afspraak altijd bij je zorgverzekeraar of de zorg volledig wordt vergoed.
                  </p>
                </div>
              </div>
            </footer>
            """
        ),
        unsafe_allow_html=True,
    )
