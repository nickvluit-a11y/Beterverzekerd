"""Export everything the website needs as small static JSON files (web/data/).

The website does all searching in the visitor's browser, so every number is computed here, in
Python, with the same rules as before (quality verdicts, contract status per policy, premiums only
when confirmed on the insurer's own site). Run after pipeline.build_db.

Output:
  meta.json          procedures, policies, insurers, data dates
  <procedure>.json   hospitals with position, verdict, plain-language points, wait, volume and
                     the outcome per policy ("what does this policy pay at this hospital")

Usage: python -m pipeline.export_web
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.data_access import (  # noqa: E402
    CLOSED_COLLECTIVES, enrich_all_locations, enrich_policy_overview, get_contract_index, get_contracts,
    get_database, get_policies, get_procedures_df, get_waits,
)
from pipeline.db_queries import latest_judged, locations_for_procedure, quality_latest  # noqa: E402
from pipeline.quality import DOMAINS, domain_highlights, domain_of  # noqa: E402

OUT = ROOT / "web" / "data"  # served at /data by web/server.py
OUTCOMES = {"betaald": "ok", "vrij": "ok", "gesprek": "warn", "deels": "warn", "onbekend": "unknown"}
PROC_HINTS = {"heup": "Heupprothese", "knie": "Knieprothese", "staar": "Lens vervangen (cataract)"}
PROC_SHORT = {"heup": "Nieuwe heup", "knie": "Nieuwe knie", "staar": "Staaroperatie"}


def _num(value) -> float | None:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


def _shown(verdict: str) -> str:
    # the site singles out better hospitals; it does not label hospitals 'worse' (small numbers, case-mix)
    return verdict if verdict in ("boven_gemiddeld", "geen_data") else "niet_beter"


def policy_id(label: str, polis: str) -> str:
    return f"{label}|{polis}"


def export_policies(policies: pd.DataFrame) -> list[dict]:
    out = []
    for p in policies.itertuples():
        name = p.polis if str(p.label).lower() in str(p.polis).lower() else f"{p.label} {p.polis}"
        out.append({
            "id": policy_id(p.label, p.polis), "label": p.label, "polis": p.polis, "name": name, "concern": p.concern,
            "type": p.polis_type, "premie": _num(p.premie_per_maand),
            "pct": _num(p.vergoeding_niet_gecontracteerd_pct),
            "source": p.source_url if isinstance(p.source_url, str) else None,
            "closed": CLOSED_COLLECTIVES.get(p.label),
        })
    return out


def _freq(p: float, n: float | None) -> str:
    """A share as people say it: '1 op de 300', '0 van de 430', '98 van de 100'."""
    if p >= 0.5:
        return f"{round(p * 100)} van de 100"
    if p <= 0:
        return f"0 van de {int(n)}" if n else "0"
    n = 1 / p
    step = 1 if n <= 20 else 5 if n <= 100 else 10 if n <= 1000 else 100  # no false precision
    return f"1 op de {max(2, int(round(n / step) * step))}"


def point_details(con, proc: str) -> dict[str, dict[str, str]]:
    """{location: {domain: 'Hier 1 op de 300, landelijk 1 op de 90'}} for the indicators judged better.

    Only for shares (complications, re-operations, sight); patient-reported scales get a plain note,
    because points on a questionnaire scale mean little to most people."""
    rows = con.execute("""
        SELECT q.location_key, q.indicator_nl, q.method, q.rate, q.national_rate, q.numerator,
               coalesce(q.denominator, q.n_waarnemingen) AS n
        FROM quality_indicator q JOIN v_quality_latest v USING (location_key, procedure_id, verslagjaar)
        WHERE q.procedure_id = ? AND q.verdict = 'beter'
    """, [proc]).df()
    out: dict[str, dict[str, str]] = {}
    for r in rows.itertuples():
        domain = domain_of(r.indicator_nl)
        if not domain or domain in out.get(r.location_key, {}):
            continue
        if domain == "herstel":
            text = "Zo zeggen patiënten het zelf, een jaar na de operatie"
        elif pd.notna(r.rate) and pd.notna(r.national_rate):
            scale = 100 if r.method == "interval" else 1  # interval rows are published in percent
            text = f"Hier {_freq(r.rate / scale, _num(r.n))}, landelijk {_freq(r.national_rate / scale, None)}"
        else:
            continue
        out.setdefault(r.location_key, {})[domain] = text
    return out


def export_procedure(con, proc: str, contracts, index, policies: pd.DataFrame) -> dict:
    # distance is computed in the browser; the centre here is irrelevant
    locs = enrich_all_locations(locations_for_procedure(con, proc), quality_latest(con, proc), get_waits(proc),
                                52.1, 5.1, ["boven_gemiddeld", "niet_beter", "geen_data"], _shown)
    judged = latest_judged(con, proc)
    by_loc = {k: g for k, g in judged.groupby("location_key")}
    details = point_details(con, proc)
    sentence_domain = {better: d for d, _, better, _ in DOMAINS}

    # outcome per policy at every hospital (the overview function looks at 'better' rows, so mark all)
    as_better = locs.assign(quality_verdict="boven_gemiddeld")
    overview = enrich_policy_overview(as_better, contracts, index, policies, proc)
    keys = as_better["location_key"].tolist()
    reasons: list[str] = []
    per_hospital: dict[str, dict[str, list]] = {k: {} for k in keys}
    for p in overview.itertuples():
        pid = policy_id(p.label, p.polis)
        for key, (_, outcome, why) in zip(keys, p.per_ziekenhuis):
            if why not in reasons:
                reasons.append(why)
            per_hospital[key][pid] = [OUTCOMES.get(outcome, "unknown"), reasons.index(why)]

    hospitals = []
    for r in locs.itertuples():
        head, _, place = str(r.display_name).rpartition(", ")
        group = by_loc.get(r.location_key)
        points = ([{"text": s, "detail": details.get(r.location_key, {}).get(sentence_domain.get(s))}
                   for v, s in domain_highlights(group) if v == "beter"]
                  if group is not None and r.quality_verdict == "boven_gemiddeld" else [])
        hospitals.append({
            "key": r.location_key, "name": head or r.display_name, "place": place if head else None,
            "kind": r.provider_kind, "lat": round(float(r.lat), 5), "lon": round(float(r.lon), 5),
            "verdict": {"boven_gemiddeld": "better", "geen_data": "nodata"}.get(r.quality_verdict, "same"),
            "points": points, "volume": _num(r.volume), "wait": _num(r.wait_weeks),
            "wait_date": str(r.wait_date) if pd.notna(r.wait_date) else None,
            "year": int(r.verslagjaar) if pd.notna(r.verslagjaar) else None,
            "pay": per_hospital.get(r.location_key, {}),
        })
    return {"procedure": proc, "reasons": reasons, "hospitals": hospitals}


def main() -> int:
    con = get_database().cursor()
    procs = get_procedures_df()
    contracts, index = get_contracts(2027), get_contract_index(2027)
    policies = get_policies(2027)
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {
        "year": 2027,
        "procedures": [{"id": r.procedure_id, "name": PROC_SHORT.get(r.procedure_id, r.name_nl),
                        "hint": PROC_HINTS.get(r.procedure_id, r.name_nl)} for r in procs.itertuples()],
        "policies": export_policies(policies),
        "eigen_risico": 385,
    }
    for proc in procs["procedure_id"]:
        data = export_procedure(con, proc, contracts, index, policies)
        (OUT / f"{proc}.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{proc}.json: {len(data['hospitals'])} locations")
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"meta.json: {len(meta['procedures'])} procedures, {len(meta['policies'])} policies")
    return 0


if __name__ == "__main__":
    sys.exit(main())
