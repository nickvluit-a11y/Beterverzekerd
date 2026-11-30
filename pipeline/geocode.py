"""Add coordinates to every location via the PDOK Locatieserver (government address register).

Input:  data/reference/locations_zorginzicht.csv
Cache:  data/reference/geocode_cache.csv  (postcode, huisnummer -> lat, lon, precision); committed,
        so each address is looked up once
Output: data/reference/locations.csv      (locations + lat/lon)

Address lookup first (postcode + house number); postcode centroid as fallback.
Usage: python -m pipeline.geocode
"""

from __future__ import annotations

import re
import sys

import pandas as pd

from pipeline.geo import PDOK_URL, parse_point
from pipeline.reference import ROOT

REFERENCE = ROOT / "data" / "reference"
CACHE = REFERENCE / "geocode_cache.csv"
CACHE_COLUMNS = ["postcode", "huisnummer", "lat", "lon", "precision"]


# Hospitals that report under a PO Box (Postbus) postcode in Zorginzicht -> their main clinical street address
# verified in VGZ / Menzis / Zilveren Kruis care finders and PDOK BAG:
POBOX_STREETS: dict[tuple[str, str], tuple[str, str]] = {
    ("06010754", "2000AK"): ("2035RC", "22"),   # Spaarne Gasthuis Haarlem (Boerhaavelaan 22)
    ("22220164", "2000AK"): ("2035RC", "22"),   # Vijf Meren Kliniek Haarlem (in Spaarne Gasthuis Haarlem-Zuid)
    ("06020701", "1100DD"): ("1105AZ", "9"),    # Amsterdam UMC loc. AMC (Meibergdreef 9)
    ("99999999", "1100DD"): ("1105AZ", "9"),    # Amsterdam UMC historical placeholder AGB (Meibergdreef 9)
}


def house_number(value: object) -> str:
    if value is None or pd.isna(value):
        return ""
    text = str(value).strip()
    if text.lower().startswith("postbus"):
        return ""
    match = re.match(r"(\d+)", text)
    return match.group(1) if match else ""


def lookup(http, postcode: str, number: str, city: str = "") -> tuple[float, float, str] | None:
    queries = []
    if number:
        queries.append(({"q": f"postcode:{postcode} AND huisnummer:{number}", "fq": "type:adres"}, "adres"))
    if postcode:
        queries.append(({"q": f"postcode:{postcode}", "fq": "type:postcode"}, "postcode"))
    if city:
        clean_city = re.sub(r"[^\w\s'-]", " ", str(city)).strip()
        if clean_city:
            queries.append(({"q": f'"{clean_city}"', "fq": "type:woonplaats"}, "plaats"))
    for params, precision in queries:
        resp = http.get(PDOK_URL, params={**params, "rows": 1, "fl": "centroide_ll"})
        docs = resp.json().get("response", {}).get("docs", [])
        point = parse_point(docs[0]["centroide_ll"]) if docs else None
        if point:
            return point[0], point[1], precision
    return None


def main() -> int:
    from scrapers.common import PoliteSession  # network only here, keeps tests import-light

    locations = pd.read_csv(REFERENCE / "locations_zorginzicht.csv", dtype=str)
    eff_pcs, eff_nrs = [], []
    for agb, pc, nr in zip(locations.get("organisatie_agb", ""), locations["postcode"], locations["huisnummer"]):
        mapped = POBOX_STREETS.get((str(agb), str(pc)))
        if mapped:
            eff_pcs.append(mapped[0])
            eff_nrs.append(mapped[1])
        else:
            eff_pcs.append(pc)
            eff_nrs.append(house_number(nr))
    locations["_eff_pc"] = eff_pcs
    locations["_eff_nr"] = eff_nrs

    cache = pd.read_csv(CACHE, dtype=str) if CACHE.exists() else pd.DataFrame(columns=CACHE_COLUMNS)
    cache["huisnummer"] = cache["huisnummer"].fillna("")
    known = set(zip(cache["postcode"], cache["huisnummer"]))
    todo = (locations.dropna(subset=["_eff_pc"])[["_eff_pc", "_eff_nr", "plaats"]]
            .drop_duplicates(["_eff_pc", "_eff_nr"]).itertuples(index=False))
    http = PoliteSession(delay=0.25)
    new_rows, failed = [], 0
    for pc, number, city in todo:
        if (pc, number) in known:
            continue
        try:
            hit = lookup(http, pc, number, city=city or "")
        except Exception as exc:
            failed += 1
            print(f"FAIL {pc} {number}: {exc}", file=sys.stderr)
            continue
        if hit:
            new_rows.append({"postcode": pc, "huisnummer": number, "lat": hit[0], "lon": hit[1], "precision": hit[2]})
            known.add((pc, number))
    if new_rows:
        cache = pd.concat([cache, pd.DataFrame(new_rows)], ignore_index=True)
        cache = cache.drop_duplicates(["postcode", "huisnummer"], keep="last")
        cache.to_csv(CACHE, index=False)
    merged = locations.merge(cache, left_on=["_eff_pc", "_eff_nr"], right_on=["postcode", "huisnummer"],
                             how="left", suffixes=("", "_cache")).drop(
                                 columns=["postcode_cache", "huisnummer_cache", "_eff_pc", "_eff_nr"])
    merged.to_csv(REFERENCE / "locations.csv", index=False)
    print(f"geocoded {merged['lat'].notna().sum()}/{len(merged)} locations ({len(new_rows)} new lookups, {failed} failed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
