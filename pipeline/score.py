"""Combine hospitals, contracts, policies, waiting times and quality into a per-policy overview.

Deliberately no single ranking score: the app shows counts and per-hospital facts with
source and peildatum, because hospital rankings are often misleading (small numbers, case mix).
"""

from __future__ import annotations

import math
import re
from pathlib import Path

import pandas as pd

from pipeline.quality import compare, hospital_verdict, with_catalogue
from pipeline.reference import MANUAL, PROCESSED, hospitals, indicator_catalogue, labels, locations

# vrije_keuze: restitutie policy, reimbursed up to market rate everywhere, but not a contract
ACCESS_ORDER = [
    "gecontracteerd", "gecontracteerd_met_plafond", "vergoed_als_contract", "vrije_keuze",
    "plafond_bereikt", "in_onderhandeling", "geen_contract", "onbekend",
]
POLICY_KEY = ["concern", "label", "polis"]

_MONTH_NAMES = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus",
                "september", "oktober", "november", "december"]
_MONTHS = {m: i for i, m in enumerate(_MONTH_NAMES, start=1)}
_MONTHS.update({m[:3]: i for m, i in _MONTHS.copy().items()})
_MONTHS.update({"mrt": 3, "sept": 9})


def _main_brands() -> dict[str, str]:
    from pipeline.reference import scope
    sc = scope()
    return dict(zip(sc["concern"], sc["label"])) if not sc.empty else {}


def to_date(value: object) -> pd.Timestamp:
    """Parse ISO dates (also with '/'), dd-mm-yyyy and '15 november 2026' / '1 okt. 2026'. Unparseable -> NaT."""
    if isinstance(value, pd.Timestamp):
        return value
    if not isinstance(value, str) or not value.strip():
        return pd.NaT
    text = value.strip().lower()
    match = re.fullmatch(r"(\d{1,2})[ \-/]([a-z]+)\.?[ \-/](\d{4})", text)
    if match:
        month = _MONTHS.get(match.group(2))
        return pd.Timestamp(int(match.group(3)), month, int(match.group(1))) if month else pd.NaT
    year_first = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?:[ t].*)?", text)
    if year_first:
        y, m, d = map(int, year_first.groups())
        try:
            return pd.Timestamp(y, m, d)
        except ValueError:
            return pd.NaT
    return pd.to_datetime(text, dayfirst=True, errors="coerce")


def truthy(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value == value and value == 1  # NaN-safe
    return str(value).strip().lower() in {"true", "1", "1.0", "ja", "yes"}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def hospitals_within(lat: float, lon: float, radius_km: float, table: pd.DataFrame | None = None) -> pd.DataFrame:
    table = (hospitals() if table is None else table).copy()
    table = table.dropna(subset=["lat", "lon"])
    table["distance_km"] = [haversine_km(lat, lon, a, b) for a, b in zip(table["lat"], table["lon"])]
    return table[table["distance_km"] <= radius_km].sort_values("distance_km").reset_index(drop=True)


def location_key(agb_code: object, postcode: object) -> str | None:
    """Same key as the Zorginzicht ingest: organisation AGB + postcode without space."""
    if not isinstance(agb_code, str) or not agb_code.strip():
        return None
    pc = postcode.replace(" ", "").upper() if isinstance(postcode, str) else ""
    return f"{agb_code.strip().zfill(8)}-{pc}"


def manual_locations() -> pd.DataFrame:
    """hospitals.csv in the shape of the national locations table (fallback before data exists)."""
    table = hospitals().copy()
    table["location_key"] = [location_key(a, p) or f"manual-{i}" for a, p, i in
                             zip(table["agb_code"], table["postcode"], table["location_id"])]
    table["organisatie_agb"] = table["agb_code"]
    return table


def candidate_locations(procedure_id: str, measurements: pd.DataFrame) -> pd.DataFrame:
    """Locations that perform the procedure (they report indicators for it) and have coordinates.

    Uses the national Zorginzicht locations when available, else the hand-made hospitals.csv."""
    national = locations()
    if not national.empty and not measurements.empty:
        performing = set(measurements.loc[measurements["procedure_id"] == procedure_id, "location_key"])
        table = national[national["location_key"].isin(performing)].copy()
        table["location_name"] = table["locatie_naam"].fillna(table["organisatie_naam"])
        table["location_name"] = table["location_name"] + " (" + table["plaats"].fillna("") + ")"
        return table
    return manual_locations()


def attach_organisation(contracts: pd.DataFrame) -> pd.DataFrame:
    """Contracts are agreed per organisation: add its AGB code via hospitals.csv."""
    if contracts.empty or "organisatie_agb" in contracts:
        return contracts
    agb_by_location = dict(zip(hospitals()["location_id"], hospitals()["agb_code"]))
    return contracts.assign(organisatie_agb=contracts["location_id"].map(agb_by_location))


def _read(path: Path) -> pd.DataFrame:
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def load_policies(year: int = 2027, in_scope: bool = True) -> pd.DataFrame:
    """Policies for `year` (by default only the labels in data/manual/scope.csv). Without a filled
    policy file, fall back to one row per label."""
    policies = _read(MANUAL / f"polissen_{year}.csv")
    if in_scope and not policies.empty:
        # the four groups in scope; a policy only when its premium is sourced on the brand's own site
        from pipeline.reference import scope
        policies = policies[policies["concern"].isin(scope()["concern"]) & (policies["label"] != "ONVZ")].reset_index(drop=True)
    if policies.empty:
        policies = labels()[["concern", "label"]].copy()
        policies["polis"] = "(polissen nog niet ingevoerd)"
        policies["polis_type"] = None
        policies["premie_per_maand"] = None
        policies["year"] = year
    check = _read(PROCESSED / "premium_check.csv")
    if not check.empty and {"label", "polis", "confirmed"} <= set(check.columns):
        check = check[["label", "polis", "confirmed", "confirmed_url", "checked_on"]].drop_duplicates(["label", "polis"])
        check["confirmed"] = check["confirmed"].astype(str).str.lower() == "true"
        policies = policies.merge(check, on=["label", "polis"], how="left")
        policies["confirmed"] = policies["confirmed"].map(lambda v: bool(v) if pd.notna(v) else False).astype(object)
    else:
        policies["confirmed"] = None  # not checked yet: say nothing rather than 'unconfirmed'
    if in_scope and not policies.empty:
        # direct sources only: a premium from elsewhere counts once the check found it on the brand's own site
        own = policies["source_type"] == "insurer"
        confirmed = policies["confirmed"].map(lambda v: v is True)
        if "confirmed_url" in policies:
            policies.loc[~own & confirmed, "source_url"] = policies.loc[~own & confirmed, "confirmed_url"]
        policies = policies[own | confirmed].reset_index(drop=True)
    return policies


def _format_agb(val: object) -> str:
    text = str(val).strip()
    return text.zfill(8) if text.isdigit() and len(text) <= 8 else text


def load_contracts(year: int = 2027, include_candidates: bool = False, include_insurer: bool = True) -> pd.DataFrame:
    """Contracts for `year`: hand-checked rows (data/manual/contracts.csv) first, then official
    insurer care finders (contracts_insurer_locations.csv + contracts_insurer.csv). Unreviewed
    hospital webpage candidates (contracts_candidates.csv) are excluded by default (`include_candidates=False`)."""
    checked = attach_organisation(_read(MANUAL / "contracts.csv"))
    if not checked.empty:
        checked = checked[pd.to_numeric(checked["year"], errors="coerce") == year].assign(checked=True, origin="handmatig")
        if "location_key" not in checked:
            checked["location_key"] = None
    result = checked
    sources: list[tuple[str, str]] = []
    if include_insurer:
        sources += [("contracts_insurer_locations.csv", "verzekeraar"), ("contracts_insurer.csv", "verzekeraar")]
    if include_candidates:
        sources.append(("contracts_candidates.csv", "ziekenhuis"))
    for name, origin in sources:
        auto = _read(PROCESSED / name)
        if auto.empty or "organisatie_agb" not in auto:
            continue
        auto = auto[(pd.to_numeric(auto["year"], errors="coerce") == year) & auto["organisatie_agb"].notna()
                    & (auto["status"] != "onbekend")].assign(checked=False, origin=origin)
        auto["organisatie_agb"] = auto["organisatie_agb"].map(_format_agb)
        if "location_key" not in auto:
            auto["location_key"] = None
        if not result.empty:
            done = set(zip(result["organisatie_agb"], result["location_key"].fillna(""),
                           result["concern"], result["label"].fillna("")))
            keep = [k not in done for k in zip(auto["organisatie_agb"], auto["location_key"].fillna(""),
                                               auto["concern"], auto["label"].fillna(""))]
            auto = auto[keep]
        result = pd.concat([result, auto], ignore_index=True) if not result.empty else auto.reset_index(drop=True)
    return result


def contract_key(organisatie_agb: object, location_key: object = None) -> str:
    """Contracts are per organisation AGB; for a placeholder AGB (00000000, shared by unrelated
    clinics) per location instead."""
    from pipeline.insurer_contracts import valid_agb
    if valid_agb(organisatie_agb):
        return str(organisatie_agb).zfill(8)
    if location_key is not None and not pd.isna(location_key) and str(location_key).strip():
        return str(location_key)
    return str(organisatie_agb)


def _apply_specialty_status(row: dict, procedure_id: str | None) -> dict:
    if not procedure_id:
        return row
    spec_col = "status_orthopedie" if procedure_id in ("heup", "knie") else "status_oogheelkunde" if procedure_id == "staar" else None
    spec_val = row.get(spec_col) if spec_col else None
    if isinstance(spec_val, str) and spec_val.strip() and spec_val != "onbekend":
        out = dict(row)
        out["status"] = spec_val.strip()
        return out
    return row


def contract_for(contracts: pd.DataFrame, organisatie_agb: str, concern: str, label: str,
                 location_key: str | None = None, procedure_id: str | None = None) -> dict | None:
    """Most specific contract row:
      1. Exact `location_key` row (when present) before organisation-wide `organisatie_agb` row;
      2. Within that scope: the brand's own `label` -> concern-wide (`label` empty) -> the group's
         main brand from `scope.csv` (marking `inherited_from = main_brand`).
      3. Within that level: latest `peildatum` wins, and specialty-specific status overrides general clinic status."""
    if contracts.empty:
        return None
    by_concern = contracts[contracts["concern"] == concern]
    if by_concern.empty:
        return None
    main_brand = _main_brands().get(concern)
    has_loc_col = "location_key" in by_concern.columns

    scopes = []
    if location_key and has_loc_col:
        loc_rows = by_concern[by_concern["location_key"] == location_key]
        if not loc_rows.empty:
            scopes.append(loc_rows)
    org_rows = by_concern[by_concern["organisatie_agb"] == organisatie_agb]
    if has_loc_col:
        org_wide = org_rows[org_rows["location_key"].isna() | (org_rows["location_key"] == "")]
        if not org_wide.empty:
            scopes.append(org_wide)
        elif location_key is None and not org_rows.empty:
            scopes.append(org_rows)
    elif not org_rows.empty:
        scopes.append(org_rows)

    for rows in scopes:
        own = rows[rows["label"] == label]
        concern_wide = rows[rows["label"].isna() | (rows["label"] == "")]
        group_main = rows[rows["label"] == main_brand] if main_brand and main_brand != label else pd.DataFrame()
        for candidate, inherited in ((own, None), (concern_wide, None), (group_main, main_brand)):
            if not candidate.empty:
                order = candidate["peildatum"].map(to_date)
                chosen = candidate.loc[order.sort_values(na_position="first").index[-1]].to_dict()
                if inherited:
                    chosen["inherited_from"] = inherited
                return _apply_specialty_status(chosen, procedure_id)
    return None


def access_status(policy: dict, contract: dict | None) -> str:
    if "restitutie" in str(policy.get("polis_type") or "").lower():
        return "vrije_keuze"
    if not contract:
        return "onbekend"
    status = contract.get("status", "onbekend")
    if status == "gecontracteerd" and truthy(contract.get("omzetplafond")):
        return "gecontracteerd_met_plafond"
    return status if status in ACCESS_ORDER else "onbekend"


def latest_waits(procedure_id: str, waits: pd.DataFrame | None = None) -> pd.DataFrame:
    """Waiting time in weeks per location: latest peildatum; per location the treatment wait
    ('behandeling') beats outpatient ('polikliniek'), exact postcode match beats PC4/organisation
    fallback (so satellite clinics never overwrite the main hospital), and remaining ties use median."""
    columns = ["location_key", "weeks", "wait_type", "peildatum"]
    waits = _read(PROCESSED / "waiting_times.csv") if waits is None else waits
    if waits.empty or "location_key" not in waits:
        return pd.DataFrame(columns=columns)
    sub = waits[(waits["procedure_id"] == procedure_id) & waits["location_key"].notna()].copy()
    if "insufficient" in sub:  # the NZa flags waits based on too few observations
        sub = sub[~sub["insufficient"].astype(str).str.lower().isin(["true", "1"])]
    if sub.empty:
        return pd.DataFrame(columns=columns)
    sub["weeks"] = pd.to_numeric(sub["weeks"], errors="coerce")
    sub = sub[sub["weeks"].notna()].copy()
    if sub.empty:
        return pd.DataFrame(columns=columns)
    wait_type = sub["wait_type"] if "wait_type" in sub else pd.Series("", index=sub.index)
    sub["is_treatment"] = wait_type.fillna("").astype(str).str.contains("behandel", case=False)
    sub["date"] = sub["peildatum"].map(to_date) if "peildatum" in sub else pd.NaT
    if "peildatum" not in sub:
        sub["peildatum"] = None
    latest = sub.groupby("location_key")["date"].transform("max")
    sub = sub[(sub["date"] == latest) | latest.isna()].copy()

    loc_pc = sub["location_key"].astype(str).map(lambda k: k.partition("-")[2].upper())
    nza_pc = (sub["postcode"].fillna("").astype(str).str.replace(" ", "", regex=False).str.upper()
              if "postcode" in sub else pd.Series("", index=sub.index))
    sub["exact_pc"] = (nza_pc != "") & (nza_pc == loc_pc)
    sub["exact_pc4"] = (nza_pc != "") & (nza_pc.str[:4] == loc_pc.str[:4])

    out_rows = []
    for loc_key, g in sub.groupby("location_key", sort=False):
        ranked = g.sort_values(["is_treatment", "exact_pc", "exact_pc4"])
        top = ranked.iloc[-1]
        ties = ranked[
            (ranked["is_treatment"] == top["is_treatment"])
            & (ranked["exact_pc"] == top["exact_pc"])
            & (ranked["exact_pc4"] == top["exact_pc4"])
        ]
        out_rows.append({
            "location_key": loc_key,
            "weeks": round(float(ties["weeks"].median()), 1),
            "wait_type": top["wait_type"],
            "peildatum": top["peildatum"],
        })
    return pd.DataFrame(out_rows, columns=columns)


def quality_by_location(procedure_id: str, quality: pd.DataFrame | None = None) -> pd.DataFrame:
    """Quality verdict per location for the procedure (see pipeline/quality.py for the method)."""
    if quality is None:
        measurements = _read(PROCESSED / "measurements.csv")
        quality = with_catalogue(measurements, indicator_catalogue()) if not measurements.empty else measurements
    return hospital_verdict(compare(quality), procedure_id)


def policy_name(policy: dict) -> str:
    """Unique display name: label + polis."""
    return f"{policy['label']} – {policy['polis']}"


def overview(lat: float, lon: float, procedure_id: str, radius_km: float = 25, year: int = 2027,
             policies: pd.DataFrame | None = None, contracts: pd.DataFrame | None = None,
             waits: pd.DataFrame | None = None, quality: pd.DataFrame | None = None,
             hospital_table: pd.DataFrame | None = None, con=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (per-policy summary, per-policy × hospital detail). Both carry a unique `naam` column.

    Linkage: locations by location_key (organisation AGB + postcode); quality and waiting times
    per location; contracts per location when available, else per organisation (AGB)."""
    precomputed = None
    if con is not None and hospital_table is None and quality is None:
        from pipeline.db_queries import has_quality_data, locations_for_procedure, quality_latest
        if has_quality_data(con):  # the database already holds every comparison
            hospital_table = locations_for_procedure(con, procedure_id)
            precomputed = quality_latest(con, procedure_id).drop(columns=["procedure_id"])
    if hospital_table is None:
        measurements = _read(PROCESSED / "measurements.csv") if quality is None else quality
        hospital_table = candidate_locations(procedure_id, measurements)
    near = hospitals_within(lat, lon, radius_km, hospital_table)
    policies = load_policies(year) if policies is None else policies
    contracts = attach_organisation(load_contracts(year) if contracts is None else contracts)
    near = near.merge(latest_waits(procedure_id, waits), on="location_key", how="left")
    verdicts = precomputed if precomputed is not None else quality_by_location(procedure_id, quality)
    near = near.merge(verdicts, on="location_key", how="left")
    near["quality_verdict"] = near["quality_verdict"].fillna("geen_data")

    detail_rows = []
    for policy in policies.to_dict("records"):
        for hosp in near.to_dict("records"):
            ck = contract_key(hosp.get("organisatie_agb"), hosp.get("location_key"))
            contract = contract_for(
                contracts, ck, policy["concern"], policy["label"],
                location_key=hosp.get("location_key"), procedure_id=procedure_id,
            ) or {}
            detail_rows.append({
                "naam": policy_name(policy), "concern": policy["concern"], "label": policy["label"], "polis": policy["polis"],
                "location_key": hosp["location_key"],
                "location": hosp["location_name"], "distance_km": round(hosp["distance_km"], 1),
                "access": access_status(policy, contract or None),
                "contract_peildatum": contract.get("peildatum"),
                "contract_source": contract.get("source_url") or contract.get("source"),
                "wait_weeks": hosp.get("weeks"), "wait_peildatum": hosp.get("peildatum"),
                "quality": hosp["quality_verdict"], "quality_better": hosp.get("n_beter"),
                "quality_worse": hosp.get("n_slechter"), "quality_year": hosp.get("verslagjaar"),
                "volume": hosp.get("volume"),
            })
    detail = pd.DataFrame(detail_rows)
    if detail.empty:
        return pd.DataFrame(), detail

    def summarise(group: pd.DataFrame) -> pd.Series:
        access = group["access"]
        reachable = access.isin(["gecontracteerd", "gecontracteerd_met_plafond", "vergoed_als_contract", "vrije_keuze"])
        waits_ok = group.loc[reachable, "wait_weeks"].dropna()
        quality = group.loc[reachable, "quality"]
        return pd.Series({
            # quality first: this is what the comparison is about
            "kwaliteit_boven_gemiddeld": int(quality.eq("boven_gemiddeld").sum()),
            "kwaliteit_gemengd": int(quality.eq("gemengd").sum()),
            "kwaliteit_onder_gemiddeld": int(quality.eq("onder_gemiddeld").sum()),
            "kwaliteit_geen_data": int(quality.eq("geen_data").sum()),
            # what is at stake while contract status is still unknown
            "boven_gemiddeld_contract_onbekend": int((group["quality"].eq("boven_gemiddeld") & access.eq("onbekend")).sum()),
            "ziekenhuizen_in_bereik": len(group),
            "gecontracteerd": int((access == "gecontracteerd").sum()),
            "met_omzetplafond": int((access == "gecontracteerd_met_plafond").sum()),
            "vrije_keuze": int((access == "vrije_keuze").sum()),
            "in_onderhandeling": int((access == "in_onderhandeling").sum()),
            "geen_contract": int((access == "geen_contract").sum()),
            "onbekend": int((access == "onbekend").sum()),
            "kortste_wachttijd_weken": waits_ok.min() if not waits_ok.empty else None,
        })

    summary = (detail.groupby(["naam"] + POLICY_KEY, sort=False, dropna=False)
               .apply(summarise, include_groups=False).reset_index())
    extra = [c for c in ["polis_type", "premie_per_maand"] if c in policies]
    summary = summary.merge(policies[POLICY_KEY + extra].drop_duplicates(POLICY_KEY), on=POLICY_KEY, how="left")
    return summary, detail


INSURER_STATUSES = ["gecontracteerd", "in_onderhandeling", "geen_contract", "onbekend"]


def insurer_overview(near: pd.DataFrame, contracts: pd.DataFrame, concerns: list[str],
                     verdict_col: str = "quality_verdict", procedure_id: str | None = None) -> pd.DataFrame:
    """Per insurer (concern): how many of the better-than-average hospitals in reach it has contracted,
    is negotiating with, has no contract with, or whose status we do not know (yet)."""
    better = near[near[verdict_col] == "boven_gemiddeld"]
    main_brands = _main_brands()
    rows = []
    loc_keys = better["location_key"] if "location_key" in better else pd.Series([None] * len(better), index=better.index)
    pairs = [(contract_key(a, k), k) for a, k in zip(better["organisatie_agb"], loc_keys)]
    for concern in concerns:
        counts = dict.fromkeys(INSURER_STATUSES, 0)
        brand = main_brands.get(concern, concern)
        for agb, lk in pairs:
            status = (contract_for(contracts, agb, concern, brand, location_key=lk, procedure_id=procedure_id) or {}).get("status", "onbekend") \
                if not contracts.empty else "onbekend"
            if status in ("gecontracteerd_met_plafond", "vergoed_als_contract"):
                status = "gecontracteerd"
            counts[status if status in counts else "onbekend"] += 1
        rows.append({"concern": concern, "betere_ziekenhuizen": len(better), **counts})
    out = pd.DataFrame(rows)
    return out.sort_values(["gecontracteerd", "in_onderhandeling", "onbekend"], ascending=[False, False, True]) \
        .reset_index(drop=True)


def policy_overview(near: pd.DataFrame, contracts: pd.DataFrame, policies: pd.DataFrame,
                    verdict_col: str = "quality_verdict", procedure_id: str | None = None) -> pd.DataFrame:
    """Per policy: of the better-than-average hospitals in reach, how many are reimbursed in full
    because of a contract (or 'reimbursed as contracted' while talks go on), how many only because
    the policy pays non-contracted care in full ('vrij', up to the usual market rate), how many
    partly (known lower percentage) and how many are unknown. Sorted on reimbursed, then premium."""
    better = near[near[verdict_col] == "boven_gemiddeld"]
    loc_keys = better["location_key"] if "location_key" in better else pd.Series([None] * len(better), index=better.index)
    pairs = [(contract_key(a, k), k) for a, k in zip(better["organisatie_agb"], loc_keys)]
    rows = []
    for pol in policies.to_dict("records"):
        pct = pd.to_numeric(pol.get("vergoeding_niet_gecontracteerd_pct"), errors="coerce")
        full = free = part = unknown = 0
        for agb, lk in pairs:
            row = (contract_for(contracts, agb, pol["concern"], pol["label"], location_key=lk, procedure_id=procedure_id) or {}) \
                if not contracts.empty else {}
            status = row.get("status")
            if status == "in_onderhandeling" and row.get("origin") != "verzekeraar":
                status = None  # a hospital's 'in talks' does not say what the insurer pays meanwhile
            if status and str(pol.get("polis_type")) == "budget" and row.get("origin") == "verzekeraar":
                status = None  # finders show the regular policy; budget policies often contract fewer hospitals
            if status in ("gecontracteerd", "gecontracteerd_met_plafond", "vergoed_als_contract"):
                full += 1
            elif pd.notna(pct) and pct >= 100 and status != "plafond_bereikt":
                free += 1
            elif status in ("geen_contract", "in_onderhandeling", "plafond_bereikt") and (
                    pd.notna(pct) or (row.get("origin") == "verzekeraar" and str(pol.get("polis_type")) == "natura")):
                part += 1  # the insurer itself says 'een deel niet vergoed'; on a natura policy that holds without the %
            else:
                unknown += 1
        rows.append({**pol, "betere_ziekenhuizen": len(better), "volledig": full, "vrij": free, "deels": part,
                     "onbekend": unknown, "premie": pd.to_numeric(pol.get("premie_per_maand"), errors="coerce")})
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["vergoed"] = out["volledig"] + out["vrij"]
    return out.sort_values(["vergoed", "premie"], ascending=[False, True], na_position="last").reset_index(drop=True)
