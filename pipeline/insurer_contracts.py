"""Link contract statuses from insurers' own care finders to hospital organisations.

A finder lists locations by name and street address. We match a finder entry to our locations on
town + house number (name similarity breaks ties), else on a clearly similar name in the same
town. Contracts are kept per organisation AGB (that is how contracts are made); when locations of
one organisation get different statuses, the least favourable one is kept, so we never promise
more than the insurer does.

Input:  data/processed/cz_zorgvinder.csv (scrapers/cz_zorgvinder.py), data/reference/locations.csv
Output: data/processed/contracts_insurer.csv, docs/data_inventory/contracts_insurer.md
Usage: python -m pipeline.insurer_contracts
"""

from __future__ import annotations

import difflib
import re
import sys

import pandas as pd

from pipeline.reference import MANUAL, PROCESSED, REFERENCE, ROOT, normalise

FINDERS = ["cz_zorgvinder", "vgz_zorgzoeker", "menzis_zorgvinder", "zk_zorgzoeker"]
WORST_FIRST = ["geen_contract", "plafond_bereikt", "in_onderhandeling", "vergoed_als_contract", "gecontracteerd"]
MIN_NAME_SIMILARITY = 0.75
MIN_SIMILARITY_SAME_ADDRESS = 0.5
COLUMNS = ["year", "organisatie_agb", "concern", "label", "status", "omzetplafond", "peildatum", "source",
           "source_url", "fetched_on", "matched_locations"]
LOCATION_COLUMNS = ["year", "location_key", "organisatie_agb", "concern", "label", "status", "omzetplafond",
                    "status_orthopedie", "status_oogheelkunde", "status_chirurgie", "peildatum", "source", "source_url",
                    "fetched_on", "matched_locations"]

# Verified register-AGB aliases where the same clinic/hospital merged or changed AGB between Zorginzicht and finders:
AGB_ALIASES: set[tuple[str, str]] = {
    ("22221915", "06130401"),  # Spectrum Oogzorg BV -> Spectrum Oogziekenhuis Almelo
    ("22220012", "22220246"),  # Bergman Clinics -> Oogkliniek Maastricht
    ("22220843", "22220246"),  # Bergman Clinics (Oogkliniek Maastricht) -> Oogkliniek Maastricht
    ("22220012", "22220106"),  # Bergman Clinics -> Keizer Kliniek
    ("22220815", "22220816"),  # Equipe / Xpert Clinics -> Velthuis Kliniek
    ("22220121", "22220412"),  # Mauritskliniek Utrecht -> Mauritskliniek
    ("22220134", "22220412"),  # Mauritskliniek Nijmegen -> Mauritskliniek
    ("22220727", "22220464"),  # PoliDirect -> Stichting PoliDirect
    ("22227356", "22227357"),  # Reumazorg Zuid West Nederland
    ("22220226", "22227441"),  # Nederlandse Obesitas Kliniek
    ("22220226", "22220675"),  # Nederlandse Obesitas Kliniek Zuid
    ("22221902", "22220271"),  # De Kinderkliniek Almere
    ("22221917", "22220841"),  # Gender Clinic
    ("71128888", "22220841"),  # Gender Clinic
    ("71092285", "22220126"),  # Zuyderland Eyescan Oogzorgkliniek Limburg -> Eyescan
    ("22220126", "22220306"),  # ZBC Eyescan -> Eyescan Hoofddorp
    ("06010210", "06010205"),  # Frisius MC (voorheen MCL / Tjongerschans Heerenveen)
    ("06020701", "99999999"),  # Amsterdam UMC historical placeholder AGB
}


def _number(value: object) -> str:
    match = re.search(r"\b(\d+)", str(value)) if isinstance(value, str) else None
    if match is None and value is not None and not pd.isna(value):
        match = re.search(r"(\d+)", str(value))
    return match.group(1) if match else ""


_GENERIC = {
    "ziekenhuis", "ziekenhuizen", "ziekenhuisgroep", "ziekenhuiszorg", "locatie", "loc", "stichting",
    "bv", "b", "v", "mc", "medisch", "medische", "centrum", "polikliniek", "buitenpolikliniek", "buitenpoli",
    "kliniek", "klinieken", "clinics", "clinic", "instituut", "zbc", "zorg", "zorgbedrijven", "zorggroep",
    "gezondheidszorg", "specialistische", "revalidatie", "dialysecentrum", "st", "sint", "de", "het", "van",
    "en", "voor", "the", "zkh", "zh", "nh", "ov", "nederland", "nederlands", "nederlandse", "concern", "groep",
    "noord", "zuid", "oost", "west", "midden", "zuidoost", "zuidwest", "noordoost", "noordwest", "regio",
}

_CITY_ALIASES = {
    "s gravenhage": "den haag",
    "den haag": "den haag",
    "s hertogenbosch": "den bosch",
    "den bosch": "den bosch",
    "driebergen rijsenburg": "driebergen",
}
_HOST_SUFFIX = re.compile(r"(?:,?\s*\b(?:loc(?:atie)?\.?|buitenpoli(?:kliniek)?|polikliniek|servicepunt)\b|\s+/\s+).*$",
                          re.IGNORECASE)


def _norm_city(value: object) -> str:
    if not isinstance(value, str):
        return ""
    # Strip trailing province tags like 'Hengelo, OV' or 'Rijswijk, ZH'
    base = re.sub(r",\s*[a-z]{2}\s*$", "", value.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"[^a-z0-9]+", " ", normalise(base)).strip()
    return _CITY_ALIASES.get(cleaned, cleaned)


def _org_head(text: object) -> str:
    """Keep the provider's own name before ', loc. <host building>' so 'Reade, loc. OLVG' never matches OLVG."""
    if not isinstance(text, str):
        return ""
    without_notes = re.sub(r"\([^)]*\)", " ", text)
    head = _HOST_SUFFIX.sub("", without_notes).strip(" ,;-")
    return head if head else without_notes


def _tokens(text: object, city: str = "") -> set[str]:
    # '(Radiotherapie Dijklander Ziekenhuis)', '(voorheen VUmc)': a note, not the location's own name
    text = re.sub(r"\([^)]*\)", " ", text) if isinstance(text, str) else text
    city_words = set(re.findall(r"[a-z0-9]+", _norm_city(city))) | set(re.findall(r"[a-z0-9]+", normalise(city)))
    words = set(re.findall(r"[a-z0-9]+", normalise(text)))
    return {w for w in words if len(w) > 1 and w not in _GENERIC and w not in city_words}


def _similarity(a: object, b: object, city: str = "") -> float:
    """Share of the distinctive words of the shorter name found in the other ('St. Antonius
    Ziekenhuis Locatie Utrecht' vs 'Sint Antonius Ziekenhuis' -> 1.0; vs 'Diakonessenhuis' -> 0)."""
    a_head, b_head = _org_head(a), _org_head(b)
    ta, tb = _tokens(a_head, city), _tokens(b_head, city)
    if not ta or not tb:
        return 0.5 * difflib.SequenceMatcher(None, normalise(a_head), normalise(b_head)).ratio()
    # Prevent 'Esthetisch Centrum Jan van Goyen' from matching 'Medisch Centrum Jan van Goyen'
    if ("esthetisch" in ta) != ("esthetisch" in tb):
        return 0.0
    score = len(ta & tb) / min(len(ta), len(tb))
    if score < 1:
        # Written together vs apart ('Maasstadziekenhuis' / 'Maasstad Ziekenhuis', 'Radboud UMC' / 'Radboudumc'):
        # check against individual words or exact concatenated equality, never across unrelated multi-word names.
        ca, cb = (re.sub(r"[^a-z0-9]", "", normalise(x)) for x in (a_head, b_head))
        main_a, main_b = max(ta, key=len), max(tb, key=len)
        compound_hit = (
            ca == cb
            or (len(main_a) >= 5 and any(main_a in w and main_a != w for w in tb))
            or (len(main_b) >= 5 and any(main_b in w and main_b != w for w in ta))
        )
        if compound_hit:
            score = max(score, 0.8)
        # an abbreviation of the full name ('HMC' for 'Haaglanden Medisch Centrum')
        for full, short in ((a_head, tb), (b_head, ta)):
            words = re.findall(r"[a-z]+", str(full).lower())
            initials = "".join(w[0] for w in words if len(w) > 1)
            if len(initials) >= 3 and initials in short:
                score = max(score, 0.8)
    return score


def match_entries(entries: pd.DataFrame, locations: pd.DataFrame) -> pd.DataFrame:
    """entries + location_key / organisatie_agb of the matching location (None when no match).

    A pair counts when the names look alike: a little with the same town + house number, clearly
    without. Each location keeps only its best-matching entry, so a clinic of another hospital in
    the same building does not overwrite the location's own status."""
    locs = locations.assign(city=locations["plaats"].fillna("").map(_norm_city),
                            number=locations["huisnummer"].map(_number),
                            name=locations["locatie_naam"].fillna(locations["organisatie_naam"]))
    pairs = []
    for idx, e in zip(entries.index, entries.itertuples()):
        number = _number(e.address)
        e_city = _norm_city(e.city)
        for loc in locs[locs["city"] == e_city].itertuples():
            sim = max(_similarity(loc.name, e.name, e_city), _similarity(loc.organisatie_naam, e.name, e_city))
            same_address = bool(number) and loc.number == number
            if sim >= (MIN_SIMILARITY_SAME_ADDRESS if same_address else MIN_NAME_SIMILARITY):
                pairs.append((sim + (0.5 if same_address else 0), idx, loc.location_key, loc.organisatie_agb))
    keys, agbs, used_entries, used_locs = {}, {}, set(), set()
    for score, idx, key, agb in sorted(pairs, key=lambda p: -p[0]):
        if idx in used_entries or key in used_locs:
            continue
        used_entries.add(idx), used_locs.add(key)
        keys[idx], agbs[idx] = key, agb
    return entries.assign(location_key=pd.Series(keys, dtype=object), organisatie_agb=pd.Series(agbs, dtype=object))


def _compatible_agb(entry_agb: str, loc_agb: object) -> bool:
    """True when entry_agb may link to a location with loc_agb (never overwrite a different hospital's valid AGB)."""
    if not valid_agb(entry_agb) or not valid_agb(loc_agb):
        return True
    b = str(loc_agb).zfill(8)
    return entry_agb == b or (entry_agb, b) in AGB_ALIASES or (b, entry_agb) in AGB_ALIASES


def match_by_agb(entries: pd.DataFrame, locations: pd.DataFrame) -> pd.DataFrame:
    """For finders that publish AGB code + postcode (VGZ, Menzis): the exact location; else a
    compatible location at the same postcode (placeholder 00000000 or verified register alias) with
    a similar name; else the organisation (location unknown)."""
    known = set(locations["location_key"])
    # the establishment's own AGB code is the most reliable key (Zorginzicht: locatie_agb; VGZ: agbCode)
    by_vestiging = {}
    if "locatie_agb" in locations:
        for vk, lk in zip(locations["locatie_agb"], locations["location_key"]):
            if isinstance(vk, str) and valid_agb(vk):
                by_vestiging.setdefault(vk.zfill(8), set()).add(lk)
    by_postcode = locations.groupby("postcode")
    orgs = {a for a in locations["organisatie_agb"].dropna() if valid_agb(a)}
    keys, agbs, levels = [], [], []
    has_city = "city" in entries.columns
    for e in entries.itertuples():
        raw_agb = str(e.agb).strip() if e.agb is not None and not pd.isna(e.agb) else ""
        agb = raw_agb.zfill(8) if raw_agb else ""
        pc = str(e.postcode).replace(" ", "").upper() if e.postcode is not None and not pd.isna(e.postcode) else ""
        city = str(e.city) if has_city and e.city is not None and not pd.isna(e.city) else ""
        key, level = f"{agb}-{pc}", None
        vest = getattr(e, "agb_vestiging", None)
        vest = str(vest).zfill(8) if isinstance(vest, str) and vest.strip() else ""
        vest_hits = by_vestiging.get(vest, set()) if valid_agb(vest) else set()
        if len(vest_hits) == 1:
            key, level = next(iter(vest_hits)), "locatie"
            agb = locations.loc[locations["location_key"] == key, "organisatie_agb"].iloc[0]
        elif valid_agb(agb) and key in known:
            level = "locatie"
        elif pc in by_postcode.groups:
            here = by_postcode.get_group(pc)
            here = here[[_compatible_agb(agb, a) for a in here["organisatie_agb"]]].copy()
            if not here.empty:
                here = here.assign(locatie_naam=lambda d: d["locatie_naam"].fillna(d["organisatie_naam"]))
                # For explicit merger aliases (e.g. Bergman loc. Oogkliniek Maastricht), also allow matching full name
                def _row_sim(l: pd.Series) -> float:
                    loc_city = city or str(l.get("plaats") or "")
                    s = max(_similarity(l["locatie_naam"], e.name, loc_city),
                            _similarity(l["organisatie_naam"], e.name, loc_city))
                    if valid_agb(agb) and valid_agb(l["organisatie_agb"]) and agb != str(l["organisatie_agb"]).zfill(8):
                        city_words = set(re.findall(r"[a-z0-9]+", _norm_city(loc_city)))
                        t_full = {w for w in re.findall(r"[a-z0-9]+", normalise(e.name))
                                  if len(w) > 1 and w not in _GENERIC and w not in city_words}
                        t_loc = _tokens(l["locatie_naam"], loc_city)
                        if t_full and t_loc:
                            s = max(s, len(t_full & t_loc) / min(len(t_full), len(t_loc)))
                    return s

                sims = here.apply(_row_sim, axis=1)
                if not sims.empty and sims.max() >= MIN_SIMILARITY_SAME_ADDRESS:
                    best = here.loc[sims.idxmax()]
                    key, agb, level = best["location_key"], best["organisatie_agb"], "locatie"
        if level is None and valid_agb(agb) and agb in orgs:
            key, level = None, "organisatie"
        keys.append(key if level == "locatie" else None)
        agbs.append(agb if level else None)
        levels.append(level)
    return entries.assign(location_key=keys, organisatie_agb=agbs, match_level=levels)


def valid_agb(agb: object) -> bool:
    """A real organisation AGB code: 8 digits, not a placeholder like 00000000 (which in the
    Zorginzicht data is shared by unrelated clinics)."""
    text = str(agb).zfill(8) if isinstance(agb, str) and agb.strip() else ""
    return text.isdigit() and len(text) == 8 and int(text) != 0


def _worst_status(values: pd.Series) -> str:
    return min(values, key=lambda s: WORST_FIRST.index(s) if s in WORST_FIRST else 0)


def _normalise_vgz_specialty(series: pd.Series) -> str | None:
    from scrapers.vgz_zorgzoeker import STATUSES as VGZ_STATUSES
    mapped = [VGZ_STATUSES[str(v)][0] for v in series.dropna() if str(v) in VGZ_STATUSES]
    return _worst_status(pd.Series(mapped)) if mapped else None


def per_organisation(matched: pd.DataFrame) -> pd.DataFrame:
    """One row per organisation; for a placeholder AGB one row per location (key = location_key)."""
    rows = []
    matched = matched.dropna(subset=["organisatie_agb"]).copy()
    matched["organisatie_agb"] = [a if valid_agb(a) else k for a, k in zip(matched["organisatie_agb"], matched["location_key"])]
    for (agb, concern, label), g in matched.groupby(["organisatie_agb", "concern", "label"]):
        if "match_level" in g and (g["match_level"] == "locatie").any():
            g = g[g["match_level"] == "locatie"]  # our own locations decide, not a satellite clinic
        status = _worst_status(g["status"])
        status_rows = g[g["status"] == status]
        peil = status_rows["fetched_on"].max() if not status_rows.empty else g["fetched_on"].max()
        rows.append({"year": int(g["year"].iloc[0]), "organisatie_agb": str(agb).zfill(8) if valid_agb(agb) else agb,
                     "concern": concern,
                     "label": label, "status": status,
                     "omzetplafond": bool(g["omzetplafond"].astype(str).str.lower().eq("true").any()),
                     "peildatum": peil, "source": g["source"].iloc[0],
                     "source_url": g["source_url"].iloc[0], "fetched_on": g["fetched_on"].max(),
                     "matched_locations": "; ".join(sorted(set(g["name"])))})
    return pd.DataFrame(rows, columns=COLUMNS)


def per_location(matched: pd.DataFrame) -> pd.DataFrame:
    """One row per exact matched location_key × concern × label, including VGZ specialty statuses."""
    rows = []
    sub = matched.dropna(subset=["location_key"]).copy()
    if sub.empty:
        return pd.DataFrame(columns=LOCATION_COLUMNS)
    for (loc_key, concern, label), g in sub.groupby(["location_key", "concern", "label"]):
        status = _worst_status(g["status"])
        status_rows = g[g["status"] == status]
        peil = status_rows["fetched_on"].max() if not status_rows.empty else g["fetched_on"].max()
        agb = g["organisatie_agb"].iloc[0]
        specialty = {c: (_normalise_vgz_specialty(g[c]) if c in g else None)
                     for c in LOCATION_COLUMNS if c.startswith("status_")}
        rows.append({
            "year": int(g["year"].iloc[0]),
            "location_key": loc_key,
            "organisatie_agb": str(agb).zfill(8) if valid_agb(agb) else str(agb),
            "concern": concern,
            "label": label,
            "status": status,
            "omzetplafond": bool(g["omzetplafond"].astype(str).str.lower().eq("true").any()),
            **specialty,
            "peildatum": peil,
            "source": g["source"].iloc[0],
            "source_url": g["source_url"].iloc[0],
            "fetched_on": g["fetched_on"].max(),
            "matched_locations": "; ".join(sorted(set(g["name"]))),
        })
    return pd.DataFrame(rows, columns=LOCATION_COLUMNS)


def manual_zk_entries() -> pd.DataFrame:
    """Zilveren Kruis's finder only answers its own page (anti-forgery token), so its contract list can
    come from a list made by hand on that page: data/manual/zk/zk_contracten_<YYYY-MM-DD>.csv with
    columns naam;adres;postcode;plaats;status;omzetplafond. The newest file is used."""
    from scrapers.zk_zorgzoeker import STATUSES, YEAR
    folder = MANUAL / "zk"
    files = sorted(folder.glob("*.csv")) if folder.exists() else []
    if not files:
        return pd.DataFrame()
    path = files[-1]
    raw = pd.read_csv(path, sep=None, engine="python", dtype=str).rename(columns=str.lower)
    date = re.search(r"(\d{4}-\d{2}-\d{2})", path.name)
    status = raw["status"].fillna("").str.strip().str.lower().map(STATUSES)
    plafond = raw.get("omzetplafond", pd.Series("", index=raw.index)).fillna("").str.strip().str.lower()
    entries = pd.DataFrame({
        "name": raw["naam"], "address": raw.get("adres", ""), "city": raw.get("plaats", "").fillna("").str.title(),
        "postcode": raw.get("postcode", "").fillna("").str.replace(" ", "").str.upper(), "status": status,
        "omzetplafond": plafond.isin(["ja", "true", "1", "x", "met omzetplafond"]),
        "concern": "Achmea", "label": "Zilveren Kruis", "year": YEAR, "source": "Zilveren Kruis zorgzoeker (handmatig)",
        "source_url": "https://www.zilverenkruis.nl/consumenten/zorgzoeker",
        "fetched_on": date.group(1) if date else path.stem})
    return entries.dropna(subset=["status", "name"]).drop_duplicates(["name", "address", "city"]).reset_index(drop=True)


def main() -> int:
    locations = pd.read_csv(REFERENCE / "locations.csv", dtype=str)
    frames, loc_frames, lines = [], [], ["# Contracten uit zorgzoekers van verzekeraars", ""]
    for finder in FINDERS:
        path = PROCESSED / f"{finder}.csv"
        if path.exists():
            entries = pd.read_csv(path, dtype=str)
        elif finder == "zk_zorgzoeker" and not manual_zk_entries().empty:
            entries = manual_zk_entries()
        else:
            lines.append(f"- {finder}: nog geen data")
            continue
        if "agb" in entries:
            matched = match_by_agb(entries, locations)
        elif "postcode" in entries:  # hand-made list: postcode + similar name first, then town + number + name
            by_pc = match_by_agb(entries.assign(agb=""), locations)
            rest = match_entries(entries[by_pc["location_key"].isna()], locations)
            matched = by_pc.copy()
            matched.loc[rest.index, ["location_key", "organisatie_agb"]] = rest[["location_key", "organisatie_agb"]]
        else:
            matched = match_entries(entries, locations)
        orgs = per_organisation(matched)
        locs = per_location(matched)
        frames.append(orgs)
        if not locs.empty:
            loc_frames.append(locs)
        lines += [f"## {finder}", "",
                  f"{len(entries)} locaties in de zorgzoeker, {matched['location_key'].notna().sum()} gekoppeld aan "
                  f"onze locaties, {len(orgs)} organisaties met een status.", "",
                  "Status per organisatie: " + ", ".join(f"{k} {v}" for k, v in orgs["status"].value_counts().items()), "",
                  "Niet gekoppeld (eerste 40):", ""]
        lines += [f"- {r.name}, {r.address}, {r.city} ({r.status})"
                  for r in matched[matched["location_key"].isna()].head(40).itertuples()]
        lines.append("")
    out = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=COLUMNS)
    out.to_csv(PROCESSED / "contracts_insurer.csv", index=False)
    out_locs = pd.concat(loc_frames, ignore_index=True) if loc_frames else pd.DataFrame(columns=LOCATION_COLUMNS)
    out_locs.to_csv(PROCESSED / "contracts_insurer_locations.csv", index=False)
    report = ROOT / "docs" / "data_inventory" / "contracts_insurer.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"contracts_insurer.csv: {len(out)} org rows, {len(out_locs)} location rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
