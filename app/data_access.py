"""Data access, caching, bulk DuckDB queries, hospital naming, and contract/policy helpers.

Eliminates the N+1 DuckDB/CSV bottleneck while preserving 100% compatibility with the
read-only pipeline/* modules and tests/test_pipeline.py contracts.
"""

from __future__ import annotations

import math
import re
from typing import Any

import duckdb
import pandas as pd
import streamlit as st

from pipeline.build_db import connect
from pipeline.db_queries import locations_for_procedure, quality_latest
from pipeline.reference import labels, procedures, scope
from pipeline.score import (
    ACCESS_ORDER,
    attach_organisation,
    contract_key,
    haversine_km,
    latest_waits,
    load_contracts,
    load_policies,
    to_date,
    truthy,
)

MONTHS_NL = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]
ALL_INSURERS = "Weet ik niet / alle verzekeraars"

# Unverified or out-of-scope ONVZ transition brands excluded from consumer dropdown
EXCLUDED_BRANDS = {"ONVZ", "PNOzorg", "jaaah", "Zorgzaam", "Bewuzt"}

# Closed employer-only collectives that general consumers cannot freely join
CLOSED_COLLECTIVES: dict[str, str] = {
    "IZA": "Alleen via werkgever (gemeente, provincie of waterschap)",
    "UMC Zorgverzekering": "Alleen voor medewerkers van een UMC",
    "IZZ": "Alleen voor medewerkers in de zorg",
}

# Merged 2027 consumer brands surfaced directly in dropdown labels
MERGED_BRAND_ALIASES: dict[str, str] = {
    "Menzis": "Menzis (ook Anderzorg)",
    "Univé": "Univé (ook ZEKUR, onderdeel van VGZ)",
    "De christelijke zorgverzekeraar": "De christelijke zorgverzekeraar / Pro Life (onderdeel van Zilveren Kruis)",
}

# Dutch lowercase prepositions/articles inside multi-word place names
_DUTCH_LOWER_WORDS = {
    "a/d",
    "aan",
    "bij",
    "de",
    "den",
    "der",
    "het",
    "in",
    "op",
    "ten",
    "ter",
    "van",
    "voor",
    "en",
}


def nice_date(value: object) -> str:
    """Format '2026-11-10' -> '10 nov 2026'."""
    try:
        d = pd.Timestamp(value)
        if pd.isna(d):
            return str(value)
        return f"{d.day} {MONTHS_NL[d.month - 1]} {d.year}"
    except (ValueError, TypeError):
        return str(value)


def fmt_eur(val: float) -> str:
    """Format monthly Euro premium in Dutch notation: 164.95 -> '€ 164,95'."""
    return f"€ {val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@st.cache_resource
def get_database() -> duckdb.DuckDBPyConnection:
    return connect()


@st.cache_data(show_spinner=False)
def get_procedures_df() -> pd.DataFrame:
    """Only procedures with judged quality figures: a new procedure appears once its indicator rules
    are set and the data run has filled it, never as an empty choice."""
    procs = procedures()
    try:
        judged = {r[0] for r in get_database().execute(
            "SELECT DISTINCT procedure_id FROM quality_indicator WHERE verdict IN ('beter', 'slechter', 'gemiddeld')"
        ).fetchall()}
    except Exception:  # no database yet: show what is configured
        return procs
    shown = procs[procs["procedure_id"].isin(judged)]
    return shown if not shown.empty else procs


@st.cache_data(show_spinner=False)
def get_insurer_Directory() -> dict[str, Any]:
    """Return verified in-scope insurer metadata, brand choices, and care-finder URLs."""
    sc = scope()
    brand_by_concern = dict(zip(sc["concern"], sc["brand"]))
    main_label_by_concern = dict(zip(sc["concern"], sc["label"]))
    care_finder_by_concern = (
        dict(zip(sc["concern"], sc["care_finder"])) if "care_finder" in sc.columns else {}
    )

    lbl = labels()
    verified_mask = lbl["verified"].astype(str).str.strip().str.lower() == "true"
    in_scope = lbl[
        lbl["concern"].isin(sc["concern"])
        & verified_mask
        & ~lbl["label"].isin(EXCLUDED_BRANDS)
    ]
    concern_of = dict(zip(in_scope["label"], in_scope["concern"]))
    main_brands = list(sc["label"])
    sub_brands = sorted(set(concern_of) - set(main_brands), key=str.lower)
    brand_choices = main_brands + sub_brands

    return {
        "concerns": list(sc["concern"]),
        "brand_by_concern": brand_by_concern,
        "main_label_by_concern": main_label_by_concern,
        "care_finder_by_concern": care_finder_by_concern,
        "concern_of": concern_of,
        "main_brands": main_brands,
        "brand_choices": brand_choices,
    }


def format_insurer_option(brand: str, directory: dict[str, Any] | None = None) -> str:
    """Format selectbox display text while keeping raw brand strings as option values."""
    if brand == ALL_INSURERS:
        return ALL_INSURERS
    if brand in MERGED_BRAND_ALIASES:
        return MERGED_BRAND_ALIASES[brand]
    info = directory or get_insurer_Directory()
    if brand in info["main_brands"]:
        return brand
    concern = info["concern_of"].get(brand, "")
    parent = info["brand_by_concern"].get(concern, concern)
    return f"{brand} (onderdeel van {parent})" if parent else brand


def _fix_ij_digraph(word: str) -> str:
    """Ensure Dutch initial 'IJ' digraph is capitalized ('Ijssel' -> 'IJssel')."""
    if len(word) >= 2 and word[:2].lower() == "ij":
        if word[0].isupper():
            return "IJ" + word[2:]
    return word


def _capitalize_dutch_token(token: str, is_first: bool) -> str:
    if not token:
        return token
    low = token.lower()
    if low in ("'s", "’s"):
        return "'s"
    if low.startswith(("'s-", "’s-")) and len(low) > 3:
        rest = "-".join(_capitalize_dutch_token(p, True) for p in low[3:].split("-"))
        return f"'s-{rest}"
    if not is_first and low in _DUTCH_LOWER_WORDS:
        return low
    if "-" in token:
        parts = token.split("-")
        return "-".join(_capitalize_dutch_token(p, idx == 0 or p.lower() not in _DUTCH_LOWER_WORDS) for idx, p in enumerate(parts))
    if low.startswith("ij") and len(low) >= 2:
        return "IJ" + low[2:]
    return low[0].upper() + low[1:]


def format_dutch_place(raw_place: object) -> str:
    """Normalize Dutch municipality/city casing:
    "'s-Hertogenbosch", "Capelle a/d IJssel", "Bergen op Zoom", "Ede Gld." -> "Ede".
    """
    if not isinstance(raw_place, str) or not raw_place.strip():
        return ""
    place = raw_place.strip()
    # Strip postal province disambiguators such as 'Ede Gld.'
    place = re.sub(r"\s+gld\.?$", "", place, flags=re.IGNORECASE).strip(" ,")
    place = re.sub(r"\brijskwijk\b", "Rijswijk", place, flags=re.IGNORECASE)
    tokens = place.split()
    formatted = [_capitalize_dutch_token(tok, idx == 0) for idx, tok in enumerate(tokens)]
    return " ".join(formatted)


def _clean_facility_title(raw_name: str) -> str:
    name = raw_name.strip()
    # Strip administrative Zorginzicht prefixes/suffixes
    name = re.sub(r"^concernniveau\s*:\s*", "", name, flags=re.IGNORECASE)
    name = re.sub(r"\s*[-,]?\s*\bconcern\b\s*", " ", name, flags=re.IGNORECASE).strip(" ,-")
    # Known bureaucratic statutory name -> everyday hospital name
    name = re.sub(
        r"^interconfessionele\s+stichting\s+gezondheidszorg\s+rivierenland$",
        "Ziekenhuis Rivierenland",
        name,
        flags=re.IGNORECASE,
    )
    name = re.sub(r"^stichting\s+", "", name, flags=re.IGNORECASE)
    # Strip legal forms (including 'B.V' without trailing dot)
    name = re.sub(r"\s*\b(?:b\.?v\.?|n\.?v\.?|groep)\b\.?(?=\s|$|,)", "", name, flags=re.IGNORECASE)
    # Fix source typos and Dutch orthography
    name = re.sub(r"\brijskwijk\b", "Rijswijk", name, flags=re.IGNORECASE)
    name = re.sub(r"\bnoordlimburg\b", "Noord-Limburg", name, flags=re.IGNORECASE)
    name = re.sub(r"\bnoordholland\b", "Noord-Holland", name, flags=re.IGNORECASE)
    name = re.sub(r"\bijsselland\b", "IJsselland", name, flags=re.IGNORECASE)
    name = re.sub(r"\bbovenij\b", "BovenIJ", name, flags=re.IGNORECASE)
    # Collapse duplicate trailing brand word in 'Spectrum Oogziekenhuis Spectrum'
    name = re.sub(r"^(Spectrum\s+Oogziekenhuis)\s+Spectrum$", r"\1", name, flags=re.IGNORECASE)
    name = re.sub(r"\s*\|\s*", " · ", name)
    name = re.sub(r"\s{2,}", " ", name).strip(" ,-·")
    if name[:1].islower():
        name = name[0].upper() + name[1:]
    name = _fix_ij_digraph(name)
    return name


def display_name(row: Any) -> str:
    """Clean, patient-friendly hospital/clinic name across all 132 active locations."""
    raw_loc = getattr(row, "locatie_naam", None)
    raw_org = getattr(row, "organisatie_naam", None)
    raw_place = getattr(row, "plaats", None)

    place = format_dutch_place(raw_place)
    loc_str = str(raw_loc).strip() if isinstance(raw_loc, str) and raw_loc.strip() else ""
    org_str = str(raw_org).strip() if isinstance(raw_org, str) and raw_org.strip() else ""

    # Fall back to organisation name when locatie_naam is missing or literally just the city name
    if not loc_str or (place and loc_str.lower() == place.lower()) or (
        isinstance(raw_place, str) and loc_str.lower() == raw_place.strip().lower()
    ):
        chosen_raw = org_str or loc_str
    else:
        chosen_raw = loc_str

    name = _clean_facility_title(chosen_raw)
    if not name and org_str:
        name = _clean_facility_title(org_str)

    if not place:
        return name

    # Avoid appending duplicate city suffix (including Den Bosch / 's-Hertogenbosch equivalence)
    name_low = name.lower()
    place_low = place.lower()
    if place_low in name_low:
        return name
    if place_low == "'s-hertogenbosch" and "den bosch" in name_low:
        return name
    if place_low == "den bosch" and "'s-hertogenbosch" in name_low:
        return name
    return f"{name}, {place}"


def provider_kind(row: Any) -> str:
    """Plain Dutch facility type from Vektis AGB category."""
    agb = str(getattr(row, "organisatie_agb", "") or "").zfill(8)
    loc_key = str(getattr(row, "location_key", "") or "")
    if agb.startswith("0602") or agb == "99999999":
        return "Academisch ziekenhuis"
    if agb.startswith("06") or loc_key == "00000000-2725NA":
        return "Ziekenhuis"
    return "Zelfstandige kliniek"


def has_plafond(row: dict | None) -> bool:
    if not row:
        return False
    return truthy(row.get("omzetplafond")) or row.get("status") == "gecontracteerd_met_plafond"


def _apply_specialty(row: dict, procedure_id: str | None) -> dict:
    if not procedure_id:
        return dict(row)
    from pipeline.reference import specialty_column
    spec_col = specialty_column(procedure_id)
    out = dict(row)
    spec_val = out.get(spec_col) if spec_col else None
    if isinstance(spec_val, str) and spec_val.strip() and spec_val != "onbekend":
        out["status"] = spec_val.strip()
    return out


@st.cache_data(show_spinner=False)
def get_contracts(year: int = 2027) -> pd.DataFrame:
    return attach_organisation(load_contracts(year))


def build_contract_index(contracts: pd.DataFrame) -> dict[str, Any]:
    """Pre-index contracts for O(1) lookup identical to pipeline.score.contract_for()."""
    sc = scope()
    main_brands = dict(zip(sc["concern"], sc["label"])) if not sc.empty else {}
    if contracts.empty:
        return {"empty": True, "main_brands": main_brands, "by_loc": {}, "by_org": {}, "by_org_any": {}}

    has_loc = "location_key" in contracts.columns
    work = contracts.copy()
    work["_ts"] = work["peildatum"].map(to_date) if "peildatum" in work.columns else pd.NaT
    work["_seq"] = range(len(work))
    # Sort so latest peildatum (and last row on ties, NaT first) comes last and wins dict assignment
    work["_na"] = work["_ts"].notna().astype(int)
    work = work.sort_values(["_na", "_ts", "_seq"], kind="mergesort")
    drop_cols = {"_ts", "_seq", "_na"}

    by_loc: dict[tuple[str, str, str], dict] = {}
    by_org: dict[tuple[str, str, str], dict] = {}
    by_org_any: dict[tuple[str, str, str], dict] = {}
    org_has_wide: set[tuple[str, str]] = set()

    for rec in work.to_dict("records"):
        clean_rec = {k: v for k, v in rec.items() if k not in drop_cols}
        concern = str(clean_rec.get("concern") or "")
        org_agb = str(clean_rec.get("organisatie_agb") or "")
        raw_lbl = clean_rec.get("label")
        lbl = "" if raw_lbl is None or pd.isna(raw_lbl) else str(raw_lbl)
        raw_lk = clean_rec.get("location_key") if has_loc else None
        lk = "" if raw_lk is None or pd.isna(raw_lk) else str(raw_lk)

        if has_loc:
            if lk:
                by_loc[(concern, lk, lbl)] = clean_rec
            else:
                by_org[(concern, org_agb, lbl)] = clean_rec
                org_has_wide.add((concern, org_agb))
            by_org_any[(concern, org_agb, lbl)] = clean_rec
        else:
            by_org[(concern, org_agb, lbl)] = clean_rec
            org_has_wide.add((concern, org_agb))

    return {
        "empty": False,
        "has_loc": has_loc,
        "main_brands": main_brands,
        "by_loc": by_loc,
        "by_org": by_org,
        "by_org_any": by_org_any,
        "org_has_wide": org_has_wide,
    }


@st.cache_data(show_spinner=False)
def get_contract_index(year: int = 2027) -> dict[str, Any]:
    return build_contract_index(get_contracts(year))


def fast_contract_for(
    index: dict[str, Any],
    organisatie_agb: str,
    concern: str,
    label: str,
    location_key: str | None = None,
    procedure_id: str | None = None,
) -> dict | None:
    """O(1) equivalent of pipeline.score.contract_for()."""
    if index.get("empty"):
        return None
    main_brand = index["main_brands"].get(concern)
    lbl = "" if label is None or pd.isna(label) else str(label)

    scopes: list[tuple[dict, str]] = []
    if location_key and index.get("has_loc"):
        lk = str(location_key)
        scopes.append((index["by_loc"], lk))

    org_key = str(organisatie_agb)
    if index.get("has_loc"):
        if (concern, org_key) in index["org_has_wide"]:
            scopes.append((index["by_org"], org_key))
        elif location_key is None:
            scopes.append((index["by_org_any"], org_key))
    else:
        scopes.append((index["by_org"], org_key))

    candidates: list[tuple[str, str | None]] = [(lbl, None), ("", None)]
    if main_brand and main_brand != lbl:
        candidates.append((main_brand, main_brand))

    for bucket, scope_id in scopes:
        for cand_lbl, inherited in candidates:
            hit = bucket.get((concern, scope_id, cand_lbl))
            if hit is not None:
                chosen = dict(hit)
                if inherited:
                    chosen["inherited_from"] = inherited
                return _apply_specialty(chosen, procedure_id)
    return None


@st.cache_data(show_spinner=False)
def get_policies(year: int = 2027) -> pd.DataFrame:
    return load_policies(year)


@st.cache_data(show_spinner=False)
def get_waits(procedure_id: str) -> pd.DataFrame:
    return latest_waits(procedure_id)


def fetch_profiles_bulk(
    con: duckdb.DuckDBPyConnection,
    location_keys: list[str],
    procedure_id: str,
) -> dict[str, pd.DataFrame]:
    """Fetch indicator_profile rows for all locations in reach in a single DuckDB query."""
    cols = [
        "indicator_code",
        "indicator",
        "indicator_naam",
        "eenheid",
        "indicator_type",
        "verslagjaar",
        "method",
        "direction",
        "rate",
        "ci_low",
        "ci_high",
        "national_rate",
        "verdict",
        "position",
        "numerator",
        "denominator",
        "value",
    ]
    if not location_keys:
        return {}
    placeholders = ", ".join(["?"] * len(location_keys))
    df = con.execute(
        f"""
        SELECT q.location_key,
               q.indicator_code,
               coalesce(q.indicator_nl, i.thema) AS indicator,
               i.indicator_naam,
               i.eenheid,
               i.indicator_type,
               q.verslagjaar,
               q.method,
               q.direction,
               q.rate,
               q.ci_low,
               q.ci_high,
               q.national_rate,
               q.verdict,
               q.position,
               q.numerator,
               coalesce(q.denominator, q.n_waarnemingen) AS denominator,
               q.value
        FROM quality_indicator q
        JOIN v_quality_latest v
          ON q.location_key = v.location_key
         AND q.procedure_id = v.procedure_id
         AND q.verslagjaar = v.verslagjaar
        LEFT JOIN indicators i USING (indicator_code)
        WHERE q.procedure_id = ?
          AND q.location_key IN ({placeholders})
        ORDER BY q.location_key, (q.verdict IS NULL), q.method, indicator
        """,
        [procedure_id, *location_keys],
    ).df()
    empty = pd.DataFrame(columns=cols)
    if df.empty:
        return {k: empty.copy() for k in location_keys}
    grouped = {
        str(lk): grp[cols].reset_index(drop=True)
        for lk, grp in df.groupby("location_key", sort=False)
    }
    return {k: grouped.get(k, empty.copy()) for k in location_keys}


def fetch_trends_bulk(
    con: duckdb.DuckDBPyConnection,
    location_keys: list[str],
    procedure_id: str,
) -> dict[str, pd.DataFrame]:
    """Fetch multi-year indicator_trend rows for all locations in reach in a single DuckDB query."""
    cols = ["verslagjaar", "indicator", "indicator_code", "rate", "national_rate", "verdict", "method"]
    if not location_keys:
        return {}
    placeholders = ", ".join(["?"] * len(location_keys))
    df = con.execute(
        f"""
        SELECT q.location_key,
               q.verslagjaar,
               coalesce(q.indicator_nl, i.thema) AS indicator,
               q.indicator_code,
               q.rate,
               q.national_rate,
               q.verdict,
               q.method
        FROM quality_indicator q
        LEFT JOIN indicators i USING (indicator_code)
        WHERE q.procedure_id = ?
          AND q.method IS NOT NULL
          AND q.location_key IN ({placeholders})
        ORDER BY q.location_key, indicator, q.verslagjaar
        """,
        [procedure_id, *location_keys],
    ).df()
    empty = pd.DataFrame(columns=cols)
    if df.empty:
        return {k: empty.copy() for k in location_keys}
    grouped = {
        str(lk): grp[cols].reset_index(drop=True)
        for lk, grp in df.groupby("location_key", sort=False)
    }
    return {k: grouped.get(k, empty.copy()) for k in location_keys}


def apply_map_coordinate_offsets(df: pd.DataFrame) -> pd.DataFrame:
    """Apply a subtle deterministic offset (~110m) when active locations share identical (lat, lon)
    (e.g. 22220841-6825MH and 22221915-6825MH in Arnhem) so both map pins remain visible & clickable.
    Exact distance_km is left untouched."""
    out = df.copy()
    if out.empty:
        out["map_lat"] = pd.Series(dtype=float)
        out["map_lon"] = pd.Series(dtype=float)
        return out

    out["map_lat"] = out["lat"].astype(float)
    out["map_lon"] = out["lon"].astype(float)
    coord_key = list(zip(out["lat"].round(5), out["lon"].round(5)))
    out["_ck"] = coord_key

    for _, grp in out.groupby("_ck", sort=False):
        if len(grp) <= 1:
            continue
        ordered = grp.sort_values("location_key")
        n = len(ordered)
        radius_deg = 0.0012
        for idx, row_idx in enumerate(ordered.index):
            angle = (2.0 * math.pi * idx) / n
            lat_val = float(out.at[row_idx, "lat"])
            cos_lat = max(0.35, math.cos(math.radians(lat_val)))
            out.at[row_idx, "map_lat"] = lat_val + radius_deg * math.sin(angle)
            out.at[row_idx, "map_lon"] = float(out.at[row_idx, "lon"]) + (radius_deg * math.cos(angle) / cos_lat)

    return out.drop(columns=["_ck"])


def _suggest_radius(distance_km: float) -> int | None:
    for r in (15, 25, 50, 100):
        if distance_km <= r:
            return r
    return None


def find_nearest_hospital(
    con: duckdb.DuckDBPyConnection,
    procedure_id: str,
    lat: float,
    lon: float,
) -> dict[str, Any] | None:
    """Find the single nearest active location nationwide performing procedure_id."""
    locs = locations_for_procedure(con, procedure_id).dropna(subset=["lat", "lon"]).copy()
    if locs.empty:
        return None
    locs["distance_km"] = [haversine_km(lat, lon, a, b) for a, b in zip(locs["lat"], locs["lon"])]
    best = locs.sort_values(["distance_km", "location_key"]).iloc[0]
    dist = float(best["distance_km"])
    return {
        "display_name": display_name(best),
        "distance_km": dist,
        "suggested_radius": _suggest_radius(math.ceil(dist + 0.5)),
    }


def find_nearest_better_hospital(
    con: duckdb.DuckDBPyConnection,
    procedure_id: str,
    lat: float,
    lon: float,
) -> dict[str, Any] | None:
    """Find the single nearest 'boven_gemiddeld' location nationwide for procedure_id."""
    locs = locations_for_procedure(con, procedure_id).dropna(subset=["lat", "lon"]).copy()
    verdicts = quality_latest(con, procedure_id)[["location_key", "quality_verdict"]]
    merged = locs.merge(verdicts, on="location_key", how="inner")
    better = merged[merged["quality_verdict"] == "boven_gemiddeld"].copy()
    if better.empty:
        return None
    better["distance_km"] = [haversine_km(lat, lon, a, b) for a, b in zip(better["lat"], better["lon"])]
    best = better.sort_values(["distance_km", "location_key"]).iloc[0]
    dist = float(best["distance_km"])
    return {
        "display_name": display_name(best),
        "distance_km": dist,
        "suggested_radius": _suggest_radius(math.ceil(dist + 0.5)),
    }


def normalized_contract_status(row: dict | None) -> str:
    """Normalize a contract dict into one of the 6+1 canonical UI status keys."""
    if not row:
        return "onbekend"
    status = str(row.get("status") or "onbekend")
    if status == "gecontracteerd" and has_plafond(row):
        return "gecontracteerd_met_plafond"
    if status in ACCESS_ORDER:
        return status
    return "onbekend"


def enrich_policy_overview(
    near: pd.DataFrame,
    contracts: pd.DataFrame,
    contract_index: dict[str, Any],
    policies: pd.DataFrame,
    procedure_id: str,
) -> pd.DataFrame:
    """O(1)-indexed equivalent of pipeline.score.policy_overview() plus granular status/collective columns:
    - echt_contract + vergoed_in_gesprek == volledig
    - nog_in_gesprek + echt_geen_contract == deels
    """
    if policies.empty:
        return pd.DataFrame()

    idx = contract_index if contract_index else build_contract_index(contracts)
    has_contracts = not contracts.empty and not idx.get("empty", True)
    better = near[near["quality_verdict"] == "boven_gemiddeld"]
    loc_keys = (
        better["location_key"]
        if "location_key" in better.columns
        else pd.Series([None] * len(better), index=better.index)
    )
    pairs = [(contract_key(a, k), k) for a, k in zip(better["organisatie_agb"], loc_keys)]
    names = (better["display_name"].astype(str).tolist() if "display_name" in better.columns
             else [str(k) for k in loc_keys])

    rows: list[dict[str, Any]] = []
    for pol in policies.to_dict("records"):
        pct = pd.to_numeric(pol.get("vergoeding_niet_gecontracteerd_pct"), errors="coerce")
        ptype = str(pol.get("polis_type") or "")
        echt = plafond = vergoed_gesprek = free = nog_gesprek = geen = unknown = 0
        # (hospital, betaald/vrij/gesprek/deels/onbekend, short reason in plain words), for the policy rows
        per_hospital: list[tuple[str, str, str]] = []
        part_pay = f"je krijgt maar {int(pct)}% van het gewone tarief terug" if pd.notna(pct) else "je krijgt misschien maar een deel terug"

        for (agb, lk), hospital in zip(pairs, names):
            c_row = (
                fast_contract_for(
                    idx,
                    agb,
                    str(pol.get("concern") or ""),
                    str(pol.get("label") or ""),
                    location_key=lk,
                    procedure_id=procedure_id,
                )
                or {}
                if has_contracts
                else {}
            )
            status = c_row.get("status")
            if status == "in_onderhandeling" and c_row.get("origin") != "verzekeraar":
                status = None
            if status and ptype == "budget" and c_row.get("origin") == "verzekeraar":
                status = None

            if status in ("gecontracteerd", "gecontracteerd_met_plafond"):
                echt += 1
                capped = has_plafond(c_row)
                per_hospital.append((hospital, "betaald", "Contract, let op: er is een maximum (omzetplafond)"
                                     if capped else "Contract"))
                if capped:
                    plafond += 1
            elif status == "vergoed_als_contract":
                vergoed_gesprek += 1
                per_hospital.append((hospital, "betaald", "Nog in gesprek, maar wordt helemaal betaald"))
            elif pd.notna(pct) and pct >= 100 and status != "plafond_bereikt":
                free += 1
                per_hospital.append((hospital, "vrij", "Geen contract nodig: je krijgt alles terug"))
            elif status in ("geen_contract", "in_onderhandeling", "plafond_bereikt") and (
                pd.notna(pct) or (c_row.get("origin") == "verzekeraar" and ptype == "natura")
            ):
                if status == "in_onderhandeling":
                    nog_gesprek += 1
                    per_hospital.append((hospital, "gesprek", f"Nog geen contract, ze praten nog. {part_pay[0].upper() + part_pay[1:]}"))
                else:
                    geen += 1
                    per_hospital.append((hospital, "deels", "Contract is vol (omzetplafond bereikt). " + part_pay[0].upper() + part_pay[1:]
                                         if status == "plafond_bereikt" else f"Geen contract. {part_pay[0].upper() + part_pay[1:]}"))
            else:
                unknown += 1
                per_hospital.append((hospital, "onbekend", "Nog niet bekend bij ons"))

        full = echt + vergoed_gesprek
        part = nog_gesprek + geen
        lbl = str(pol.get("label") or "")
        tag = CLOSED_COLLECTIVES.get(lbl, "")
        rows.append(
            {
                **pol,
                "betere_ziekenhuizen": len(better),
                "volledig": full,
                "vrij": free,
                "deels": part,
                "onbekend": unknown,
                "premie": pd.to_numeric(pol.get("premie_per_maand"), errors="coerce"),
                "vergoed": full + free,
                "echt_contract": echt,
                "met_plafond": plafond,
                "vergoed_in_gesprek": vergoed_gesprek,
                "nog_in_gesprek": nog_gesprek,
                "echt_geen_contract": geen,
                "collective_tag": tag,
                "is_closed_collective": bool(tag),
                "per_ziekenhuis": per_hospital,
            }
        )

    out = pd.DataFrame(rows)
    return out.sort_values(["vergoed", "premie"], ascending=[False, True], na_position="last").reset_index(drop=True)


def select_balanced_policies(table: pd.DataFrame, chosen: str, max_initial: int = 4) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (initial_visible_df, remaining_expander_df).

    When viewing all insurers, shows the top balanced open-enrollment naturapolissen + combinatiepolissen
    (default 4 total: 2 natura + 2 combinatie) so visitors get an immediate, scannable comparison.
    """
    if len(table) <= max_initial or chosen != ALL_INSURERS:
        return table.iloc[:max_initial].copy(), table.iloc[max_initial:].copy()

    half = max(1, max_initial // 2)
    open_pols = table[~table["is_closed_collective"]]
    natura = (
        open_pols[open_pols["polis_type"].astype(str) == "natura"]
        .sort_values(
            ["volledig", "echt_geen_contract", "premie"],
            ascending=[False, True, True],
            na_position="last",
        )
        .head(half)
    )
    combi = (
        open_pols[open_pols["polis_type"].astype(str) == "combinatie"]
        .sort_values(
            ["vergoed", "volledig", "premie"],
            ascending=[False, False, True],
            na_position="last",
        )
        .head(max_initial - len(natura))
    )
    picked_idx = list(dict.fromkeys([*natura.index.tolist(), *combi.index.tolist()]))
    if len(picked_idx) < max_initial:
        for idx in open_pols.index:
            if idx not in picked_idx:
                picked_idx.append(idx)
            if len(picked_idx) >= max_initial:
                break

    initial = table.loc[picked_idx].sort_values(
        ["vergoed", "echt_geen_contract", "premie"],
        ascending=[False, True, True],
        na_position="last",
    )
    rest = table.loc[[i for i in table.index if i not in set(picked_idx)]]
    return initial.reset_index(drop=True), rest.reset_index(drop=True)


def enrich_all_locations(
    locs: pd.DataFrame,
    verdicts: pd.DataFrame,
    waits: pd.DataFrame,
    lat: float,
    lon: float,
    verdict_order: list[str],
    shown_verdict_fn: Any,
) -> pd.DataFrame:
    """Enrich all active nationwide locations for a procedure with distance, verdict, wait, and display_name."""
    if locs.empty:
        return pd.DataFrame()
    table = locs.dropna(subset=["lat", "lon"]).copy()
    table["distance_km"] = [haversine_km(lat, lon, a, b) for a, b in zip(table["lat"], table["lon"])]
    table = table.merge(
        verdicts[["location_key", "quality_verdict", "verslagjaar", "volume"]],
        on="location_key",
        how="left",
    )
    w_df = waits.rename(columns={"weeks": "wait_weeks", "peildatum": "wait_date"})
    table = table.merge(
        w_df[["location_key", "wait_weeks", "wait_type", "wait_date"]],
        on="location_key",
        how="left",
    )
    table["quality_verdict"] = table["quality_verdict"].fillna("geen_data").map(shown_verdict_fn)
    table["_order"] = table["quality_verdict"].map(verdict_order.index)
    table["display_name"] = [display_name(r) for r in table.itertuples()]
    table["provider_kind"] = [provider_kind(r) for r in table.itertuples()]
    return table.sort_values(["distance_km", "display_name"]).reset_index(drop=True)
