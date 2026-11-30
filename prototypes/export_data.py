"""Export a small real-data sample for the design prototypes (prototypes/*.html).

Usage: python prototypes/export_data.py  ->  prototypes/data.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pipeline.geo  # noqa: E402
from app.data_access import (  # noqa: E402
    enrich_all_locations, enrich_policy_overview, get_contract_index, get_contracts, get_database,
    get_policies, get_procedures_df, get_waits,
)
from pipeline.db_queries import latest_judged, locations_for_procedure, quality_latest  # noqa: E402
from pipeline.quality import domain_highlights  # noqa: E402

PLACES = {"3584 CX": "Utrecht", "3015 GD": "Rotterdam", "1091 HA": "Amsterdam"}
RADIUS = 50
ORDER = ["boven_gemiddeld", "gemiddeld", "gemengd", "onder_gemiddeld", "geen_data"]


def shown(v: str) -> str:  # the app does not single out 'worse' hospitals by default
    return v if v in ("boven_gemiddeld", "geen_data") else "niet_beter"


def clean(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    return v


def main() -> None:
    con = get_database().cursor()
    procs = get_procedures_df()
    contracts, index, policies = get_contracts(2027), get_contract_index(2027), get_policies(2027)
    out = {"procedures": [{"id": r.procedure_id, "name": r.name_nl} for r in procs.itertuples()],
           "places": [], "results": {}}
    for pc, city in PLACES.items():
        lat, lon = pipeline.geo.locate(pc.replace(" ", ""))
        out["places"].append({"postcode": pc, "city": city, "lat": lat, "lon": lon})
        for proc in procs["procedure_id"]:
            locs = enrich_all_locations(locations_for_procedure(con, proc), quality_latest(con, proc), get_waits(proc),
                                        lat, lon, ["boven_gemiddeld", "niet_beter", "geen_data"], shown)
            near = locs[locs["distance_km"] <= RADIUS].reset_index(drop=True)
            judged = latest_judged(con, proc)
            by_loc = {k: g for k, g in judged.groupby("location_key")}
            hospitals = []
            for r in near.itertuples():
                head, _, place = str(r.display_name).rpartition(", ")
                g = by_loc.get(r.location_key)
                points = [s for v, s in domain_highlights(g)] if g is not None and r.quality_verdict == "boven_gemiddeld" else []
                hospitals.append({
                    "key": r.location_key, "name": head or r.display_name, "place": place if head else None,
                    "kind": r.provider_kind, "km": round(float(r.distance_km), 1),
                    "dx": round((r.lon - lon) * 111.32 * math.cos(math.radians(lat)), 2), "dy": round((r.lat - lat) * 110.57, 2),
                    "verdict": r.quality_verdict, "points": points,
                    "volume": clean(float(r.volume)) if pd.notna(r.volume) else None,
                    "wait_weeks": clean(float(r.wait_weeks)) if pd.notna(r.wait_weeks) else None,
                    "year": int(r.verslagjaar) if pd.notna(r.verslagjaar) else None,
                })
            better_keys = near.loc[near["quality_verdict"] == "boven_gemiddeld", "location_key"].tolist()
            pol = enrich_policy_overview(near, contracts, index, policies, proc)
            pols = []
            for p in pol.itertuples():
                if p.label == "ONVZ" or getattr(p, "is_closed_collective", False):
                    continue
                pols.append({"label": p.label, "polis": p.polis, "concern": p.concern, "type": p.polis_type,
                             "premie": clean(float(p.premie)) if pd.notna(p.premie) else None,
                             "pct": clean(float(p.vergoeding_niet_gecontracteerd_pct))
                             if pd.notna(p.vergoeding_niet_gecontracteerd_pct) else None,
                             "per": [{"key": k, "outcome": o, "why": w} for k, (h, o, w) in zip(better_keys, p.per_ziekenhuis)]})
            out["results"][f"{pc}|{proc}"] = {"hospitals": hospitals, "policies": pols}
            print(pc, proc, len(hospitals), "hospitals,", sum(h["verdict"] == "boven_gemiddeld" for h in hospitals), "better,", len(pols), "policies")
    path = ROOT / "prototypes" / "data.json"
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(path, f"{path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
