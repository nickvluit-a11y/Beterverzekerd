"""Beterverzekerd: which hospitals near you perform demonstrably better for your procedure,
and which Dutch health insurance policy reimburses your choice in 2027?

Entry point: streamlit run app/app.py
"""

from __future__ import annotations

import hmac
import os
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pipeline.geo  # noqa: E402
from app.components import (  # noqa: E402
    get_verdict_catalog,
    render_checklist_and_colophon,
    render_empty_radius_guidance,
    render_hospital_card,
    render_map_and_legend,
    render_masthead,
    render_policy_section,
    render_preview_strip,
    render_section_heading,
    render_verdict_banner,
)
from app.data_access import (  # noqa: E402
    ALL_INSURERS,
    enrich_all_locations,
    fetch_profiles_bulk,
    fetch_trends_bulk,
    find_nearest_better_hospital,
    find_nearest_hospital,
    format_insurer_option,
    get_contract_index,
    get_contracts,
    get_database,
    get_insurer_Directory,
    get_policies,
    get_procedures_df,
    get_waits,
)
from app.theme import PAGE_ICON_SVG, compact_html, inject_theme  # noqa: E402
from pipeline.db_queries import latest_judged, locations_for_procedure, quality_latest  # noqa: E402
from pipeline.geo import clean_postcode, locate  # noqa: E402, F401

NO_HOSPITAL_PICKED = "Typ of kies een ziekenhuis of kliniek..."

QUICK_REGIONS: dict[str, str] = {
    "Utrecht (3584 CX)": "3584 CX",
    "Amsterdam (1091 HA)": "1091 HA",
    "Rotterdam (3015 GD)": "3015 GD",
    "Eindhoven (5623 EJ)": "5623 EJ",
    "Groningen (9713 GZ)": "9713 GZ",
}

st.set_page_config(
    page_title="Beterverzekerd — Ziekenhuizen vergelijken op kwaliteit en zorgverzekering (2027)",
    page_icon=PAGE_ICON_SVG,
    layout="wide",
)
inject_theme()


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def cached_geocode(postcode: str) -> tuple[float, float] | None:
    """Cache live/fallback PDOK geocoding for 24 hours in production."""
    return pipeline.geo.locate(postcode)


def _safe_geocode(code: str | None) -> tuple[float, float] | None:
    if not code:
        return None
    try:
        fn = pipeline.geo.locate
        if getattr(fn, "__module__", "") == "pipeline.geo" and getattr(fn, "__name__", "") == "locate":
            return cached_geocode(code)
        return fn(code)
    except Exception:
        return None


password = os.environ.get("APP_PASSWORD")
if password and not st.session_state.get("authenticated"):
    entered = st.text_input("Wachtwoord", type="password")
    if entered and hmac.compare_digest(entered, password):
        st.session_state["authenticated"] = True
        st.rerun()
    st.caption("Beterverzekerd is nog in voorbereiding en alleen met wachtwoord te bekijken.")
    st.stop()

show_worse = os.environ.get("SHOW_WORSE", "true").lower() == "true"
badges_catalog, verdict_order = get_verdict_catalog(show_worse)


def _shown_verdict(verdict: str) -> str:
    if show_worse or verdict in ("boven_gemiddeld", "geen_data"):
        return verdict
    return "niet_beter"


# Dedicated per-run cursor keeps concurrent Streamlit sessions thread-safe on one cached DuckDB file
con = get_database().cursor()
procs = get_procedures_df()
proc_names = procs["name_nl"].tolist()
proc_id_by_name = dict(zip(procs["name_nl"], procs["procedure_id"]))
directory = get_insurer_Directory()
contracts = get_contracts(2027)
contract_index = get_contract_index(2027)

render_masthead()

if "_pending_postcode" in st.session_state:
    st.session_state["postcode_input"] = st.session_state.pop("_pending_postcode")
st.session_state.setdefault("postcode_input", "3584 CX")

with st.form("zoek", border=False):
    c1, c2, c3, c4 = st.columns([1.0, 1.55, 1.0, 1.65])
    postcode = c1.text_input("Jouw postcode", key="postcode_input", placeholder="bv. 3584 CX")
    proc_name = c2.selectbox("Welke operatie?", proc_names)
    radius = c3.selectbox(
        "Hoe ver wil je reizen?",
        [10, 15, 25, 50, 100],
        index=3,
        format_func=lambda km: f"tot {km} km",
    )
    insurer = c4.selectbox(
        "Bij wie ben je verzekerd?",
        [ALL_INSURERS] + directory["brand_choices"],
        format_func=lambda b: format_insurer_option(b, directory),
    )
    b_left, b_right = st.columns([1.65, 1.35])
    b_left.markdown(
        compact_html('<div class="bv-form-helper">Geen opslag van je postcode</div>'),
        unsafe_allow_html=True,
    )
    submitted = b_right.form_submit_button(
        "Vergelijk ziekenhuizen en vergoeding",
        type="primary",
        width="stretch",
    )

# Regional quick-try pills placed strictly below st.form so at.button[0] stays the form submit button
picked_region = st.pills(
    "Snel een andere regio bekijken",
    list(QUICK_REGIONS.keys()),
    selection_mode="single",
    default=None,
    key="quick_region_pills",
)

if submitted:
    st.session_state["has_searched"] = True
    code = clean_postcode(postcode)
    coords = _safe_geocode(code)
    if not code or not coords:
        st.session_state.pop("search", None)
        st.error("Deze postcode konden we niet vinden. Vul een geldige Nederlandse postcode in, bijvoorbeeld 3584 CX.")
    else:
        fmt_pc = f"{code[:4]} {code[4:]}" if len(code) == 6 else code
        st.session_state["search"] = {
            "coords": coords,
            "postcode_display": fmt_pc,
            "radius": int(radius),
            "proc_name": proc_name,
            "insurer": insurer,
            "procedure_id": proc_id_by_name[proc_name],
            "is_preview": False,
        }
elif picked_region != st.session_state.get("_last_quick_region"):
    st.session_state["_last_quick_region"] = picked_region
    if picked_region in QUICK_REGIONS:
        q_pc = QUICK_REGIONS[picked_region]
        q_code = clean_postcode(q_pc)
        q_coords = _safe_geocode(q_code)
        if q_coords:
            st.session_state["has_searched"] = True
            st.session_state["search"] = {
                "coords": q_coords,
                "postcode_display": q_pc,
                "radius": int(radius),
                "proc_name": proc_name,
                "insurer": insurer,
                "procedure_id": proc_id_by_name[proc_name],
                "is_preview": False,
            }
            st.session_state["_pending_postcode"] = q_pc
            st.rerun()

active_search = st.session_state.get("search")
if active_search is None and not st.session_state.get("has_searched"):
    preview_coords = _safe_geocode("3584CX") or (52.0870, 5.1790)
    default_proc_name = proc_names[0]
    active_search = {
        "coords": preview_coords,
        "postcode_display": "3584 CX",
        "radius": 50,
        "proc_name": default_proc_name,
        "insurer": ALL_INSURERS,
        "procedure_id": proc_id_by_name[default_proc_name],
        "is_preview": True,
    }

near_for_footer: pd.DataFrame | None = None

if active_search:
    if active_search.get("is_preview"):
        render_preview_strip(
            active_search["postcode_display"],
            active_search["radius"],
            active_search["proc_name"],
        )

    proc = active_search["procedure_id"]
    chosen = active_search.get("insurer", ALL_INSURERS)
    if chosen != ALL_INSURERS and chosen not in directory["concern_of"]:
        chosen = ALL_INSURERS
    chosen_concern = directory["concern_of"].get(chosen, "")
    main_brand = directory["main_label_by_concern"].get(chosen_concern, chosen)
    has_contracts = not contracts.empty

    all_locs = enrich_all_locations(
        locs=locations_for_procedure(con, proc),
        verdicts=quality_latest(con, proc),
        waits=get_waits(proc),
        lat=active_search["coords"][0],
        lon=active_search["coords"][1],
        verdict_order=verdict_order,
        shown_verdict_fn=_shown_verdict,
    )
    near = (
        all_locs[all_locs["distance_km"] <= active_search["radius"]]
        .sort_values(["_order", "distance_km"])
        .reset_index(drop=True)
        if not all_locs.empty
        else pd.DataFrame()
    )
    near_for_footer = near if not near.empty else all_locs

    judged_all = latest_judged(con, proc)
    empty_judged = judged_all.iloc[0:0]
    judged_by_loc = {str(lk): grp for lk, grp in judged_all.groupby("location_key", sort=False)}
    profiles_by_loc: dict[str, pd.DataFrame] = {}
    trends_by_loc: dict[str, pd.DataFrame] = {}

    remaining_rows = pd.DataFrame()

    if near.empty:
        nearest = find_nearest_hospital(con, proc, *active_search["coords"])
        render_empty_radius_guidance(active_search["radius"], active_search["proc_name"], nearest)
    else:
        render_verdict_banner(
            near=near,
            radius=active_search["radius"],
            chosen=chosen,
            directory=directory,
            contract_index=contract_index,
            procedure_id=proc,
        )
        render_map_and_legend(
            near=near,
            coords=active_search["coords"],
            radius=active_search["radius"],
            badges_catalog=badges_catalog,
            order=verdict_order,
        )

        loc_keys = near["location_key"].tolist()
        profiles_by_loc = fetch_profiles_bulk(con, loc_keys, proc)
        trends_by_loc = fetch_trends_bulk(con, loc_keys, proc)

        policies = get_policies(2027)
        better_rows = near[near["quality_verdict"] == "boven_gemiddeld"]
        other_rows = near[near["quality_verdict"] != "boven_gemiddeld"]

        if not better_rows.empty:
            render_section_heading(
                f"Betere ziekenhuizen binnen {active_search['radius']} km ({len(better_rows)})",
                "Op minstens één gemeten uitkomst aantoonbaar beter en nergens slechter",
            )
            for row in better_rows.itertuples():
                render_hospital_card(
                    row=row,
                    judged_for_loc=judged_by_loc.get(row.location_key, empty_judged),
                    profile_for_loc=profiles_by_loc[row.location_key],
                    trend_for_loc=trends_by_loc[row.location_key],
                    badges_catalog=badges_catalog,
                    chosen=chosen,
                    directory=directory,
                    contract_index=contract_index,
                    has_contracts=has_contracts,
                    procedure_id=proc,
                    show_worse=show_worse,
                )

            render_policy_section(
                near=near,
                contracts=contracts,
                contract_index=contract_index,
                policies=policies,
                chosen=chosen,
                main_brand=main_brand,
                radius=active_search["radius"],
                procedure_id=proc,
                nearest_better=None,
            )
            remaining_rows = other_rows
        else:
            nearest_better = find_nearest_better_hospital(con, proc, *active_search["coords"])
            render_policy_section(
                near=near,
                contracts=contracts,
                contract_index=contract_index,
                policies=policies,
                chosen=chosen,
                main_brand=main_brand,
                radius=active_search["radius"],
                procedure_id=proc,
                nearest_better=nearest_better,
            )
            top_close = near.head(3)
            remaining_rows = near.iloc[3:]
            heading_lbl = (
                f"Dichtstbijzijnde ziekenhuizen binnen {active_search['radius']} km ({len(top_close)} van {len(near)})"
                if not remaining_rows.empty
                else f"Ziekenhuizen binnen {active_search['radius']} km ({len(top_close)})"
            )
            render_section_heading(heading_lbl, "Gesorteerd op kwaliteitsoordeel en reisafstand")
            for row in top_close.itertuples():
                render_hospital_card(
                    row=row,
                    judged_for_loc=judged_by_loc.get(row.location_key, empty_judged),
                    profile_for_loc=profiles_by_loc[row.location_key],
                    trend_for_loc=trends_by_loc[row.location_key],
                    badges_catalog=badges_catalog,
                    chosen=chosen,
                    directory=directory,
                    contract_index=contract_index,
                    has_contracts=has_contracts,
                    procedure_id=proc,
                    show_worse=show_worse,
                )

    if not all_locs.empty:
        render_section_heading(
            "Zoek een specifiek ziekenhuis",
            "Bekijk hoe jouw ziekenhuis of een kliniek elders in Nederland presteert",
        )
        lookup_by_label: dict[str, object] = {}
        for r in all_locs.itertuples():
            d_km = max(1, round(float(r.distance_km))) if float(r.distance_km) >= 0.5 else 0
            d_str = "< 1 km" if d_km == 0 else f"{d_km} km"
            lbl = f"{r.display_name} ({d_str} · {badges_catalog[r.quality_verdict][0]})"
            if lbl in lookup_by_label:
                lbl = f"{r.display_name} [{r.postcode}] ({d_str} · {badges_catalog[r.quality_verdict][0]})"
            lookup_by_label[lbl] = r

        picked_label = st.selectbox(
            "Zoek een specifiek ziekenhuis of kliniek",
            [NO_HOSPITAL_PICKED] + list(lookup_by_label.keys()),
            key="specific_hospital_lookup",
        )
        if picked_label != NO_HOSPITAL_PICKED and picked_label in lookup_by_label:
            picked_row = lookup_by_label[picked_label]
            picked_hosp = str(picked_row.location_key)
            if picked_hosp not in profiles_by_loc:
                profiles_by_loc.update(fetch_profiles_bulk(con, [picked_hosp], proc))
                trends_by_loc.update(fetch_trends_bulk(con, [picked_hosp], proc))
            render_hospital_card(
                row=picked_row,
                judged_for_loc=judged_by_loc.get(picked_hosp, empty_judged),
                profile_for_loc=profiles_by_loc[picked_hosp],
                trend_for_loc=trends_by_loc[picked_hosp],
                badges_catalog=badges_catalog,
                chosen=chosen,
                directory=directory,
                contract_index=contract_index,
                has_contracts=has_contracts,
                procedure_id=proc,
                show_worse=show_worse,
            )

    if not remaining_rows.empty:
        with st.expander(f"Bekijk overige {len(remaining_rows)} ziekenhuizen binnen {active_search['radius']} km"):
            st.markdown(
                compact_html(
                    f'<p class="bv-section-sub" style="margin:0 0 10px 0;">'
                    f"Overige ziekenhuizen binnen {active_search['radius']} km ({len(remaining_rows)})"
                    f"</p>"
                ),
                unsafe_allow_html=True,
            )
            for row in remaining_rows.itertuples():
                render_hospital_card(
                    row=row,
                    judged_for_loc=judged_by_loc.get(row.location_key, empty_judged),
                    profile_for_loc=profiles_by_loc[row.location_key],
                    trend_for_loc=trends_by_loc[row.location_key],
                    badges_catalog=badges_catalog,
                    chosen=chosen,
                    directory=directory,
                    contract_index=contract_index,
                    has_contracts=has_contracts,
                    procedure_id=proc,
                    show_worse=show_worse,
                )

render_checklist_and_colophon(near_for_footer, contracts)
