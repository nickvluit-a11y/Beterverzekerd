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

# Short, unmistakable plain-Dutch contract statuses
CONTRACT_UI: dict[str, tuple[str, str]] = {
    "gecontracteerd": ("Contract", "ok"),
    "gecontracteerd_met_plafond": ("Contract (plafond)", "ok"),
    "vergoed_als_contract": ("Wel vergoed (nog in gesprek)", "soft"),
    "in_onderhandeling": ("In gesprek", "wait"),
    "plafond_bereikt": ("Plafond bereikt", "no"),
    "geen_contract": ("Geen contract", "no"),
    "onbekend": ("Nog onbekend", "unknown"),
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
    """Render concise editorial masthead."""
    st.markdown(
        compact_html(
            f"""
            <header class="bv-masthead">
              <div class="bv-eyebrow">
                <span class="bv-eyebrow-brand">{ICONS["shield"]} Beterverzekerd · 2027</span>
                <span class="bv-eyebrow-trust">100% onafhankelijk — geen provisie</span>
              </div>
              <h1 class="bv-hero-title">Welk ziekenhuis in jouw buurt presteert aantoonbaar beter?</h1>
              <p class="bv-hero-lead">
                Vergelijk gemeten behandelresultaten en wachttijd — en zie direct welke zorgverzekering jouw keuze vergoedt.
              </p>
            </header>
            """
        ),
        unsafe_allow_html=True,
    )


def render_preview_strip(postcode_display: str, radius: int, proc_name: str) -> None:
    """Short 1-line indicator strip when showing the initial cold-start example view."""
    st.markdown(
        compact_html(
            f"""
            <div class="bv-preview-strip" role="status">
              <span class="bv-preview-tag">Voorbeeldweergave</span>
              <span>Utrecht ({esc(postcode_display)}, tot {int(radius)} km) — vul hierboven je eigen postcode in.</span>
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
    """Concise recovery card when 0 active hospitals exist within radius."""
    if nearest:
        dist_km = max(1, round(float(nearest["distance_km"])))
        sug = nearest.get("suggested_radius")
        radius_hint = (
            f" Kies <strong>tot {sug} km</strong> om deze locatie te tonen."
            if sug
            else " Kies <strong>tot 100 km</strong> om ruimer te zoeken."
        )
        nearest_html = (
            f"Dichtstbijzijnde locatie met cijfers: <strong>{esc(nearest['display_name'])}</strong> "
            f"(± <strong class=\"bv-num\">{dist_km} km</strong>).{radius_hint}"
        )
    else:
        nearest_html = "Kies hierboven een grotere reisafstand."

    st.markdown(
        compact_html(
            f"""
            <section class="bv-guidance-card" aria-live="polite">
              <p class="bv-guidance-title">{ICONS["info"]} Geen ziekenhuizen met cijfers binnen {int(radius)} km</p>
              <p style="margin:0;">{nearest_html}</p>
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
    """Single-line answer strip without meta-instruction clutter."""
    n_total = len(near)
    better = near[near["quality_verdict"] == "boven_gemiddeld"]
    n_good = len(better)

    total_phrase = (
        f"1 locatie (ziekenhuizen/klinieken) binnen {int(radius)} km"
        if n_total == 1
        else f"{n_total} ziekenhuizen en klinieken binnen {int(radius)} km"
    )
    if n_good > 0:
        good_phrase = (
            "1 scoort aantoonbaar beter dan gemiddeld"
            if n_good == 1
            else f"{n_good} scoren aantoonbaar beter dan gemiddeld"
        )
    else:
        good_phrase = "geen scoort aantoonbaar beter dan gemiddeld"

    pill_html = ""
    if chosen != ALL_INSURERS and n_good > 0:
        concern = directory["concern_of"].get(chosen, "")
        n_ok = n_talks = n_none = 0
        for r in better.itertuples():
            ck = contract_key(r.organisatie_agb, r.location_key)
            c_row = fast_contract_for(
                contract_index, ck, concern, chosen, location_key=r.location_key, procedure_id=procedure_id
            )
            st_key = normalized_contract_status(c_row)
            if st_key in ("gecontracteerd", "gecontracteerd_met_plafond", "vergoed_als_contract"):
                n_ok += 1
            elif st_key == "in_onderhandeling":
                n_talks += 1
            elif st_key in ("geen_contract", "plafond_bereikt"):
                n_none += 1
        bits: list[str] = []
        if n_ok:
            bits.append(f"<strong>{n_ok}</strong> vergoed")
        if n_talks:
            bits.append(f"<strong>{n_talks}</strong> in gesprek")
        if n_none:
            bits.append(f"<strong>{n_none}</strong> geen contract")
        summary_str = " · ".join(bits) if bits else "status nog onbekend"
        pill_html = f'<span class="bv-verdict-pill bv-num">{esc(chosen)}: {summary_str}</span>'

    st.markdown(
        compact_html(
            f"""
            <section class="bv-verdict-banner" aria-label="Samenvatting zoekresultaat">
              <p class="bv-verdict-lead bv-num">{esc(total_phrase)} — {esc(good_phrase)}.</p>
              {pill_html}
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
    """Render compact PyDeck map with co-located pin offsets and flush legend."""
    pts = apply_map_coordinate_offsets(near)
    pts["color"] = pts["quality_verdict"].map(lambda v: badges_catalog[v][3])

    def _row_tooltip(r: Any) -> str:
        v_txt = badges_catalog[r.quality_verdict][0]
        w_txt = ""
        if pd.notna(r.wait_weeks):
            wv = float(r.wait_weeks)
            wt = "< 1 week" if wv < 0.5 else f"± {round(wv)} wkn"
            w_txt = f" · {wt}"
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
                "tooltip_html": "<div style='font-weight:700;'>Jouw postcode</div>",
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
                "fontFamily": "Source Sans 3, sans-serif",
                "fontSize": "13.5px",
                "borderRadius": "8px",
                "padding": "8px 12px",
                "lineHeight": "1.4",
            },
        },
    )
    st.pydeck_chart(deck, height=245)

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

        body_inner = (
            "".join(fact_blocks)
            + trend_html
            + f'<p class="bv-drawer-note">Cijfers over {year} (Zorginstituut Nederland). '
            "Kleine verschillen kunnen toeval zijn; dan spreken we van rond het gemiddelde.</p>"
        )

    return (
        '<details class="bv-drawer">'
        '<summary class="bv-drawer-summary">'
        "<span>Waarom dit oordeel?</span>"
        f"{ICONS['chevron']}"
        "</summary>"
        f'<div class="bv-drawer-body">{body_inner}</div>'
        "</details>"
    )


def _contract_provenance_html(row: dict | None, chosen: str, fallback_url: str | None) -> str:
    if not row:
        link = _external_link(fallback_url, "Zorgzoeker")
        return f'<div class="bv-provenance">Status 2027 nog niet bekend. {link}</div>'

    origin = row.get("origin")
    who = (
        "Zorgzoeker verzekeraar"
        if origin == "verzekeraar"
        else "Ziekenhuis"
        if origin == "ziekenhuis"
        else "Gecontroleerd"
    )
    date_str = (
        f" ({esc(nice_date(row['peildatum']))})"
        if isinstance(row.get("peildatum"), str) and row["peildatum"].strip()
        else ""
    )
    bits: list[str] = [f"{who}{date_str}"]
    inherited = row.get("inherited_from")
    if inherited:
        bits.append(f"via hoofdmerk {esc(str(inherited))}")
    if row.get("status") == "plafond_bereikt":
        bits.append("let op: omzetplafond bereikt")
    elif has_plafond(row):
        bits.append("met omzetplafond")
    if origin == "verzekeraar":
        bits.append("gewone naturapolis")

    src_url = row.get("source_url") or fallback_url
    link = _external_link(src_url, "Check polis")
    return f'<div class="bv-provenance">{" · ".join(bits)} {link}</div>'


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
    """Render a compact, scannable .bv-card with zero duplicate boilerplate."""
    v_text, v_css, v_icon, _ = badges_catalog[row.quality_verdict]
    card_cls = "bv-card bv-card-good" if row.quality_verdict == "boven_gemiddeld" else "bv-card"

    vol_str = (
        f" · ± {int(round(float(row.volume))):,} operaties/jaar".replace(",", ".")
        if pd.notna(row.volume) and float(row.volume) > 0
        else ""
    )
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
        if getattr(row, "wait_type", "") == "behandeling":
            w_main = f"Wachttijd operatie: <strong>{esc(weeks_txt)}</strong>"
            w_qual = "(na 1e afspraak)"
        else:
            w_main = f"1e afspraak polikliniek: <strong>{esc(weeks_txt)}</strong>"
            w_qual = "(wachttijd operatie onbekend)"
        wait_html = (
            f'<div class="bv-wait">{ICONS["clock"]}'
            f'<div>{w_main} <span class="bv-wait-qual">{w_qual}</span></div></div>'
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
        for concern in concerns:
            main_lbl = main_label_by_concern.get(concern, concern)
            c_row = (
                fast_contract_for(
                    contract_index, ck, concern, main_lbl, location_key=row.location_key, procedure_id=procedure_id
                )
                if has_contracts
                else None
            )
            st_key = normalized_contract_status(c_row)
            st_label, st_css = CONTRACT_UI.get(st_key, CONTRACT_UI["onbekend"])
            b_name = brand_by_concern.get(concern, concern)
            src_url = (c_row or {}).get("source_url") or care_finders.get(concern)
            link_html = _external_link(src_url, "Bron")
            cells.append(
                f'<div class="bv-contract-cell {st_css}">'
                f'<div class="bv-contract-brand"><span>{esc(b_name)}</span>{link_html}</div>'
                f'<div class="bv-contract-status">{esc(st_label)}</div>'
                "</div>"
            )
        contracts_html = (
            '<div class="bv-contracts-strip">'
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
                  <div class="bv-meta">{esc(row.provider_kind)}{esc(vol_str)}</div>
                </div>
                <div class="bv-card-badges">
                  <span class="bv-distance">{esc(dist_txt)}</span>
                  <span class="bv-badge {esc(v_css)}">{v_icon}<span>{esc(v_text)}</span></span>
                </div>
              </div>
              {points_html}
              {wait_html}
              {contracts_html}
              {drawer_html}
            </article>
            """
        ),
        unsafe_allow_html=True,
    )


def _policy_name(label: object, polis: object) -> str:
    """'VGZ Eigen Keuze' rather than 'VGZ Eigen Keuze (VGZ)'; 'Zorgbewustpolis (CZ)' when the brand is missing."""
    label, polis = str(label), str(polis)
    return polis if label.lower() in polis.lower() else f"{polis} ({label})"


def _hospital_list(names: list[str]) -> str:
    """'Rivas Zorggroep, Beatrixziekenhuis, Gorinchem' + 'Park Medisch Centrum, Rotterdam' ->
    'Rivas Zorggroep, Beatrixziekenhuis (Gorinchem) en Park Medisch Centrum (Rotterdam)'."""
    shown = []
    for n in names:
        head, sep, place = str(n).rpartition(", ")
        shown.append(f"{head} ({place})" if sep and head else str(n))
    return shown[0] if len(shown) == 1 else ", ".join(shown[:-1]) + " en " + shown[-1]


_OUTCOME_ICON = {"betaald": ("ok", "check"), "vrij": ("ok", "check"), "gesprek": ("wait", "alert"),
                 "deels": ("wait", "alert"), "onbekend": ("unknown", "info")}


def _per_hospital_html(items: list[tuple]) -> str:
    """Fold-out with every better hospital and in plain words what this policy does there (problems first)."""
    rows = [tuple(i) + ("",) * (3 - len(i)) for i in items]
    if not rows:
        return ""
    order = {"deels": 0, "gesprek": 0, "onbekend": 1}
    rows.sort(key=lambda x: order.get(x[1], 2))
    lines = []
    for hospital, outcome, reason in rows:
        cls, icon = _OUTCOME_ICON.get(outcome, ("unknown", "info"))
        lines.append(f'<li class="{cls}">{ICONS[icon]}<span><strong>{esc(_hospital_list([hospital]))}</strong>'
                     f'{"<br>" + esc(reason) if reason else ""}</span></li>')
    n = len(rows)
    title = "Bekijk het ziekenhuis" if n == 1 else f"Bekijk de {n} ziekenhuizen"
    return (f'<details class="bv-policy-zoom"><summary>{title}</summary>'
            f'<ul>{"".join(lines)}</ul></details>')


def _policy_row_html(r: Any, highlight: bool = False) -> str:
    premie_amount = fmt_eur(float(r.premie)) if pd.notna(r.premie) else "Premie onbekend"
    premie_unit = " /mnd" if pd.notna(r.premie) else ""
    pct = pd.to_numeric(getattr(r, "vergoeding_niet_gecontracteerd_pct", None), errors="coerce")
    ptype_raw = str(getattr(r, "polis_type", "") or "")
    ptype_label = {
        "natura": "Naturapolis",
        "combinatie": "Vrije keuze",
        "budget": "Budgetpolis",
    }.get(ptype_raw, ptype_raw.capitalize() if ptype_raw else "Basis")

    # short plain labels (Kees en Annie read no long sentences); each hospital card shows its own status
    n = int(r.betere_ziekenhuizen)
    counts: dict[str, int] = {}
    names: dict[str, list[str]] = {}
    for hospital, outcome, *_ in getattr(r, "per_ziekenhuis", None) or []:
        counts[outcome] = counts.get(outcome, 0) + 1
        names.setdefault(outcome, []).append(hospital)
    # one short line naming the hospitals where something is up (only those; 'betaald' needs no names)
    extra_names = names.get("gesprek", []) + names.get("deels", [])
    which = []
    if extra_names:
        which.append(f"<strong>Bijbetalen bij:</strong> {esc(_hospital_list(extra_names))}")
    if names.get("onbekend"):
        which.append(f"<strong>Onbekend:</strong> {esc(_hospital_list(names['onbekend']))}")
    which_html = f'<div class="bv-policy-which">{" · ".join(which)}</div>' if which else ""
    which_html += _per_hospital_html(getattr(r, "per_ziekenhuis", None) or [])
    paid = counts.get("betaald", 0) + counts.get("vrij", 0)
    extra = counts.get("gesprek", 0) + counts.get("deels", 0)
    unknown = counts.get("onbekend", 0)

    def count_text(k: int, words: str) -> str:
        if n == 1:
            return words[0].upper() + words[1:]
        return f"Alle {k} {words}" if k == n and k > 1 else f"{k} {words}"

    pills: list[str] = []
    if paid:
        pills.append(f'<span class="bv-access-pill ok">{ICONS["check"]}<span>{esc(count_text(paid, "betaald"))}</span></span>')
    if extra:
        pills.append(f'<span class="bv-access-pill wait">{ICONS["alert"]}'
                     f'<span>{esc(count_text(extra, "misschien bijbetalen"))}</span></span>')
    if unknown:
        pills.append(f'<span class="bv-access-pill unknown">{ICONS["info"]}<span>{esc(count_text(unknown, "nog onbekend"))}</span></span>')

    collective_tag = str(getattr(r, "collective_tag", "") or "")
    collective_html = (
        f'<span class="bv-collective-tag">{esc(collective_tag)}</span>' if collective_tag else ""
    )
    src_link = _external_link(getattr(r, "source_url", None), "Bron")

    row_cls = "bv-policy-row mine" if highlight else "bv-policy-row"
    return (
        f'<div class="{row_cls}">'
        '<div class="bv-policy-ident">'
        f'<div class="bv-policy-name">{esc(str(r.label))} – {esc(str(r.polis))}</div>'
        f'<div class="bv-policy-meta"><span class="bv-ptype-tag">{esc(ptype_label)}</span>'
        f"{collective_html}{src_link}</div>"
        "</div>"
        f'<div class="bv-policy-access">{"".join(pills)}{which_html}</div>'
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
    """Compute concise 1-line summary callout."""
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

    best = signed_all if not signed_all.empty else contract_or_reimb if not contract_or_reimb.empty else any_full
    if not best.empty:
        b = best.iloc[0]
        chosen_best_premie = float(b.premie)
        chosen_covers_all = True
        primary = (f"{ICONS['check']} <strong>Alles betaald:</strong> {esc(_policy_name(b.label, b.polis))} · "
                   f"{fmt_eur(float(b.premie))} per maand")
    elif chosen != ALL_INSURERS and not pool.empty:
        b = pool.sort_values(["vergoed", "nog_in_gesprek", "premie"], ascending=[False, False, True]).iloc[0]
        if int(b.nog_in_gesprek) > 0 and int(b.echt_geen_contract) == 0:
            primary = (
                f"<strong>Status bij {esc(chosen)}:</strong> met <em>{esc(str(b.polis))}</em> "
                f"({fmt_eur(float(b.premie))} /mnd) lopen de gesprekken nog voor {int(b.nog_in_gesprek)} van {n_better} locaties."
            )
        else:
            primary = (
                f"<strong>Status bij {esc(chosen)}:</strong> geen enkele basispolis vergoedt momenteel alle {n_better} betere locaties volledig."
            )

    # a cheaper policy that does not pay everything: say plainly what you give up ('maar die 170 is toch goedkoper?')
    tradeoff = ""
    if chosen_best_premie is not None:
        cheaper = pool[pool["premie"].notna() & (pool["premie"] < chosen_best_premie - 0.5)].sort_values("premie")
        if not cheaper.empty:
            c = cheaper.iloc[-1]  # the cheaper policy closest in price: the real choice a visitor weighs
            groups: dict[str, list[str]] = {}
            for h, o, *_ in (getattr(c, "per_ziekenhuis", None) or []):
                groups.setdefault(o, []).append(h)
            extra = len(groups.get("gesprek", [])) + len(groups.get("deels", []))
            unknown = len(groups.get("onbekend", []))
            catch = (f"{extra} ziekenhuis{'' if extra == 1 else 'en'} misschien bijbetalen" if extra
                     else f"{unknown} ziekenhuis{'' if unknown == 1 else 'en'} nog onbekend" if unknown else "")
            if catch:
                tradeoff = (f"<br>{ICONS['alert']} <strong>Goedkoper:</strong> {esc(_policy_name(c.label, c.polis))} · {fmt_eur(float(c.premie))} "
                            f"per maand, maar {catch}")

    secondary = ""
    if chosen != ALL_INSURERS:
        open_other = all_table[(all_table["label"] != chosen) & (~all_table["is_closed_collective"]) & all_table["premie"].notna()]
        other_full = open_other[open_other["vergoed"] == n_better].sort_values("premie")
        if not other_full.empty:
            ob = other_full.iloc[0]
            if not chosen_covers_all or (chosen_best_premie is not None and float(ob.premie) + 0.50 < chosen_best_premie):
                secondary = (
                    f"<br>{ICONS['info']} <strong>Andere verzekeraar:</strong> {esc(_policy_name(ob.label, ob.polis))} · "
                    f"{fmt_eur(float(ob.premie))} per maand, ook alles betaald"
                )

    if not primary:
        return ""
    return f'<div class="bv-policy-callout bv-num">{primary}{tradeoff}{secondary}</div>'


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
    """Render concise zero-better guidance OR top-4 balanced policy comparison."""
    better = near[near["quality_verdict"] == "boven_gemiddeld"]
    n_better = len(better)

    if n_better == 0:
        if nearest_better:
            nb_dist = max(1, round(float(nearest_better["distance_km"])))
            nb_sug = nearest_better.get("suggested_radius")
            sug_txt = (
                f" — kies <strong>tot {nb_sug} km</strong> om deze mee te nemen."
                if nb_sug and nb_sug > radius
                else "."
            )
            nearest_better_txt = (
                f"Dichtstbijzijnde ziekenhuis dat wél aantoonbaar beter scoort: "
                f"<strong>{esc(nearest_better['display_name'])}</strong> (± <strong class=\"bv-num\">{nb_dist} km</strong>){sug_txt}"
            )
        else:
            nearest_better_txt = "Kies een grotere afstand om verderop te kijken."

        st.markdown(
            compact_html(
                f"""
                <section class="bv-guidance-card">
                  <p class="bv-guidance-title">{ICONS["info"]} <span>Wat betekent dit voor je zorgverzekering?</span></p>
                  <p style="margin:0;">
                    Binnen <strong class="bv-num">{int(radius)} km</strong> presteert geen ziekenhuis aantoonbaar beter dan gemiddeld —
                    een duurdere vrije-keuzepolis levert binnen deze straal dus geen aantoonbaar betere uitkomsten op.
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
                        De 2027-premie van <strong>{esc(chosen)}</strong> is nog niet op de eigen site bevestigd.
                        Op de kaarten zie je het contract van hoofdmerk <strong>{esc(main_brand)}</strong> (geldt meestal ook voor een naturapolis van {esc(chosen)}).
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
    callout_html = _build_policy_callout(table, all_table, n_better=n_better, chosen=chosen)

    initial_df, rest_df = select_balanced_policies(table, chosen=chosen, max_initial=4)
    rows_html = "".join(
        _policy_row_html(r, highlight=(chosen != ALL_INSURERS)) for r in initial_df.itertuples()
    )

    footnote = (
        "Eigen risico (€ 385) betaal je altijd zelf."
    )
    polis_uitleg = (
        "<details class=\"bv-policy-explain\"><summary><strong>Wat is het verschil tussen de polissen?</strong></summary>"
        "<p><strong>Naturapolis:</strong> alles betaald bij ziekenhuizen met contract. Zonder contract betaal je bij.</p>"
        "<p><strong>Vrije keuze:</strong> overal alles betaald. Wel duurder.</p>"
        "<p><strong>Budgetpolis:</strong> goedkoopst. Maar minder ziekenhuizen.</p></details>"
    )

    st.markdown(
        compact_html(
            f"""
            <section class="bv-policy-section">
              <h2 class="bv-policy-title">Welke polis{whose} vergoedt {esc(what)}?</h2>
              {callout_html}
              <div class="bv-policy-list">{rows_html}</div>
              <p class="bv-policy-footnote bv-num">{esc(footnote)}</p>
              {polis_uitleg}
            </section>
            """
        ),
        unsafe_allow_html=True,
    )

    if not rest_df.empty:
        with st.expander(f"Alle {len(table)} polissen bekijken"):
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
            max_initial=4,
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
    """Single compact footer bar with expandable methodology & patient-mix details (zero repetition)."""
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
            <footer class="bv-colophon" aria-label="Bronnen, methode en verantwoording">
              <p class="bv-colophon-bar bv-num">
                <strong>Directe bronnen:</strong> Zorginstituut ({esc(qual_year)}) · NZa wachttijden ({esc(wait_peil)}) ·
                Zorgzoekers 2027 ({esc(contract_peil)}) · PDOK &amp; AGB (bron: Vektis) · Geen medisch of financieel advies.
              </p>
              <details class="bv-footer-details">
                <summary><span>Hoe wij kwaliteit beoordelen &amp; patiëntenmix</span>{ICONS["chevron"]}</summary>
                <div class="bv-colophon-grid">
                  <div>
                    <h3 class="bv-colophon-title">Statistische drempels (geen ranglijst)</h3>
                    <p class="bv-colophon-text bv-num">
                      <strong>Beter dan gemiddeld</strong> vereist minstens 80%-zekerheid op ten minste één uitkomst en nergens slechter;
                      <strong>Slechter dan gemiddeld</strong> geldt pas bij een streng 95%-verschil na correctie voor spreiding.
                    </p>
                  </div>
                  <div>
                    <h3 class="bv-colophon-title">Patiëntenmix &amp; voorbereiding</h3>
                    <p class="bv-colophon-text">
                      Heroperaties en vragenlijsten (heup/knie) zijn gecorrigeerd voor leeftijd en gezondheid; infecties en staar niet.
                      Academische ziekenhuizen behandelen vaker complexe patiënten dan zelfstandige klinieken.
                      Bespreek met je arts wat bij je past en check vóór een afspraak de vergoeding bij je verzekeraar.
                    </p>
                  </div>
                </div>
              </details>
            </footer>
            """
        ),
        unsafe_allow_html=True,
    )
