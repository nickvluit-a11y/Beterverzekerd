"""Smoke tests of the Streamlit app with geocoding stubbed out (no network in tests)."""

from streamlit.testing.v1 import AppTest

import pipeline.geo


def _app(monkeypatch):
    monkeypatch.setattr(pipeline.geo, "locate", lambda code: (52.0870, 5.1790))
    at = AppTest.from_file("../app/app.py", default_timeout=240)
    at.run()
    return at


def test_app_renders_search_results(monkeypatch):
    at = _app(monkeypatch)
    assert not at.exception
    at.button[0].click().run()
    assert not at.exception
    assert any("ziekenhuizen" in m.value for m in at.markdown)


def test_app_rejects_bad_postcode(monkeypatch):
    at = _app(monkeypatch)
    at.text_input[0].set_value("hallo")
    at.button[0].click().run()
    assert at.error and "postcode" in at.error[0].value


def test_app_brand_of_a_group_follows_main_brand(monkeypatch):
    at = _app(monkeypatch)
    insurer = next(s for s in at.selectbox if s.label == "Bij wie ben je verzekerd?")
    options = list(insurer.options)  # shown text, e.g. 'OHRA (onderdeel van CZ)'
    assert "OHRA (onderdeel van CZ)" in options and not any(o.startswith("ONVZ") for o in options)
    insurer.set_value("OHRA")
    at.button[0].click().run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown) + " ".join(c.value for c in at.caption)
    assert "OHRA" in text and "Zorgkaart" not in text


def test_app_sorts_better_above_worse_at_50km_and_shows_cataract_volume(monkeypatch):
    at = _app(monkeypatch)
    proc = next(s for s in at.selectbox if s.label == "Welke operatie?")
    radius = next(s for s in at.selectbox if s.label == "Hoe ver wil je reizen?")
    proc.set_value("Staaroperatie")
    radius.set_value(50)
    at.button[0].click().run()
    assert not at.exception
    joined = "\n".join(m.value for m in at.markdown)
    assert "operaties/jaar" in joined
    # Every 'Beter dan gemiddeld' card appears before 'Overige ziekenhuizen'
    assert joined.index("Betere ziekenhuizen") < joined.index("Overige ziekenhuizen")


def test_app_gives_honest_insurance_advice_when_zero_better_nearby(monkeypatch):
    # Coordinates in Utrecht (52.0870, 5.1790) within 10 km: hospitals exist, none 'boven_gemiddeld' for hip
    monkeypatch.setattr(pipeline.geo, "locate", lambda code: (52.0870, 5.1790))
    at = AppTest.from_file("../app/app.py", default_timeout=240)
    at.run()
    radius = next(s for s in at.selectbox if s.label == "Hoe ver wil je reizen?")
    radius.set_value(10)
    at.button[0].click().run()
    assert not at.exception
    joined = "\n".join(m.value for m in at.markdown)
    assert "Wat betekent dit voor je zorgverzekering?" in joined


# ---------------------------------------------------------------------------
# Milestone M1 ("Polder & Papier") UX, Copy, Naming, Accessibility & Edge Tests
# ---------------------------------------------------------------------------


def _rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = _rel_luminance(fg), _rel_luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def test_cold_start_preview_renders_immediately_and_bad_postcode_clears_all_cards(monkeypatch):
    at = _app(monkeypatch)
    assert not at.exception
    initial_md = "\n".join(m.value for m in at.markdown)
    # Cold-start preview shows Utrecht 50 km with both better hospitals and policy comparison
    assert "Voorbeeldweergave" in initial_md
    assert "Betere ziekenhuizen binnen 50 km" in initial_md
    assert "Welke polis vergoedt" in initial_md
    assert "bv-card" in initial_md

    # Submitting an invalid postcode must clear preview/stale cards completely
    at.text_input[0].set_value("hallo")
    at.button[0].click().run()
    assert not at.exception
    assert at.error and "postcode" in at.error[0].value.lower()
    after_md = "\n".join(m.value for m in at.markdown)
    assert "Voorbeeldweergave" not in after_md
    assert "Betere ziekenhuizen" not in after_md
    assert '<article class="bv-card' not in after_md


def test_display_name_across_all_132_active_locations_cleans_names_and_dutch_casing():
    import pandas as pd

    from app.data_access import display_name
    from pipeline.build_db import connect
    from pipeline.db_queries import locations_for_procedure

    con = connect()
    locs = (
        pd.concat([locations_for_procedure(con, p) for p in ("heup", "knie", "staar")])
        .drop_duplicates("location_key")
        .sort_values("location_key")
    )
    assert len(locs) >= 130
    by_key = {r.location_key: display_name(r) for r in locs.itertuples()}
    all_names = list(by_key.values())

    # Zero bare-city names, zero Concernniveau prefixes, zero typos or broken .title() casing
    assert not any(n in ("Almelo", "Arnhem") for n in all_names)
    assert not any("concernniveau" in n.lower() for n in all_names)
    assert not any("rijskwijk" in n.lower() for n in all_names)
    assert not any("noordlimburg" in n.lower() for n in all_names)
    assert not any("ede gld" in n.lower() for n in all_names)
    assert not any("'S-Hertogenbosch" in n for n in all_names)
    assert not any("Bergen Op Zoom" in n for n in all_names)

    # Specific canonical hospital names verified
    assert by_key["06130401-7607GZ"] == "Spectrum Oogziekenhuis, Almelo"
    assert by_key["22221915-6825MH"] == "Spectrum Oogzorg, Arnhem"
    assert by_key["06010520-4002WP"] == "Ziekenhuis Rivierenland, Tiel"
    assert by_key["06011034-5223GZ"] == "Jeroen Bosch Ziekenhuis, 's-Hertogenbosch"
    assert by_key["06010852-2906ZC"] == "IJsselland ziekenhuis, Capelle a/d IJssel"
    assert by_key["22220116-4611AN"] == "Stolmed Klinieken, Bergen op Zoom"
    assert by_key["06010534-6716RP"] == "Ziekenhuis Gelderse Vallei, Ede"
    assert by_key["06011115-5912BL"] == "VieCuri Medisch centrum voor Noord-Limburg, Venlo"
    assert by_key["06010618-3582KE"] == "Diakonessenhuis Utrecht, Zeist, Doorn"


def test_insurer_dropdown_excludes_unverified_brands_and_surfaces_merged_2027_aliases(monkeypatch):
    at = _app(monkeypatch)
    insurer = next(s for s in at.selectbox if s.label == "Bij wie ben je verzekerd?")
    shown_options = list(insurer.options)
    joined_opts = " | ".join(shown_options)

    for excluded in ("ONVZ", "PNOzorg", "jaaah", "Zorgzaam", "Bewuzt"):
        assert excluded not in joined_opts

    assert "OHRA (onderdeel van CZ)" in shown_options
    assert "Menzis (ook Anderzorg)" in shown_options
    assert "Univé (ook ZEKUR, onderdeel van VGZ)" in shown_options
    assert "De christelijke zorgverzekeraar / Pro Life (onderdeel van Zilveren Kruis)" in shown_options


def test_contract_index_and_enriched_policy_overview_match_pipeline_and_separate_negotiations():
    from app.components import CONTRACT_UI
    from app.data_access import (
        build_contract_index,
        enrich_policy_overview,
        fast_contract_for,
        get_insurer_Directory,
    )
    from pipeline.build_db import connect
    from pipeline.db_queries import locations_for_procedure, quality_latest
    from pipeline.score import (
        attach_organisation,
        contract_for,
        contract_key,
        hospitals_within,
        load_contracts,
        load_policies,
        policy_overview,
    )

    assert CONTRACT_UI["gecontracteerd"][0] != CONTRACT_UI["vergoed_als_contract"][0]
    assert "nog in gesprek" in CONTRACT_UI["vergoed_als_contract"][0].lower()
    assert CONTRACT_UI["in_onderhandeling"][0] != CONTRACT_UI["geen_contract"][0]

    con = connect()
    contracts = attach_organisation(load_contracts(2027))
    idx = build_contract_index(contracts)
    policies = load_policies(2027)
    directory = get_insurer_Directory()

    locs = locations_for_procedure(con, "heup")
    near = hospitals_within(52.0870, 5.1790, 50, locs).merge(
        quality_latest(con, "heup")[["location_key", "quality_verdict"]],
        on="location_key",
        how="left",
    )
    ref_pol = policy_overview(near, contracts, policies, procedure_id="heup")
    enr_pol = enrich_policy_overview(near, contracts, idx, policies, procedure_id="heup")

    for col in ("volledig", "vrij", "deels", "onbekend", "vergoed", "betere_ziekenhuizen"):
        assert enr_pol[col].tolist() == ref_pol[col].tolist()
    assert (enr_pol["echt_contract"] + enr_pol["vergoed_in_gesprek"]).tolist() == enr_pol["volledig"].tolist()
    assert (enr_pol["nog_in_gesprek"] + enr_pol["echt_geen_contract"]).tolist() == enr_pol["deels"].tolist()
    assert enr_pol["nog_in_gesprek"].sum() > 0  # November 2026 ongoing VGZ/ZK negotiations separated from geen_contract

    # Spot-check fast_contract_for exact status parity across active locations
    for r in near.head(15).itertuples():
        ck = contract_key(r.organisatie_agb, r.location_key)
        for concern in directory["concerns"]:
            main_lbl = directory["main_label_by_concern"][concern]
            assert (
                (fast_contract_for(idx, ck, concern, main_lbl, r.location_key, "heup") or {}).get("status")
                == (contract_for(contracts, ck, concern, main_lbl, r.location_key, "heup") or {}).get("status")
            )


def test_selected_insurer_callout_and_closed_collectives_and_subbrand_fallback(monkeypatch):
    at = _app(monkeypatch)
    initial_md = "\n".join(m.value for m in at.markdown)
    # Initial all-insurer view balances Naturapolis + Combinatiepolis and tags closed collectives
    assert "Naturapolis" in initial_md and "Vrije keuze" in initial_md
    assert "Alleen via werkgever" in initial_md  # IZA tag
    assert "Alleen voor medewerkers van een UMC" in initial_md  # UMC tag
    assert "Alleen voor medewerkers in de zorg" in initial_md  # IZZ tag
    # Closed collectives must never win the open public headline callout
    for m in at.markdown:
        if "Voordeligste open polis" in m.value:
            callout_part = m.value.split('<div class="bv-policy-list">')[0]
            assert "IZA –" not in callout_part
            assert "UMC Zorgverzekering –" not in callout_part

    # Selecting VGZ computes primary callout from VGZ (not OHRA)
    insurer = next(s for s in at.selectbox if s.label == "Bij wie ben je verzekerd?")
    insurer.set_value("VGZ")
    at.button[0].click().run()
    assert not at.exception
    vgz_md = "\n".join(m.value for m in at.markdown)
    assert "Welke polis van VGZ vergoedt" in vgz_md
    assert "Alles betaald:" in vgz_md or "Status bij VGZ:" in vgz_md

    # Selecting a verified sub-brand without own confirmed policies hits clean fallback
    insurer = next(s for s in at.selectbox if s.label == "Bij wie ben je verzekerd?")
    insurer.set_value("De christelijke zorgverzekeraar")
    at.button[0].click().run()
    assert not at.exception
    chr_md = "\n".join(m.value for m in at.markdown)
    assert "Kun je met De christelijke zorgverzekeraar naar de betere ziekenhuizen?" in chr_md
    assert "Zilveren Kruis" in chr_md


def test_quick_try_pills_and_smart_dead_end_guidance_for_empty_and_zero_better(monkeypatch):
    # 1. Quick-try regional postcode pill updates search while keeping at.button[0] intact
    coords_map = {
        "3584CX": (52.0870, 5.1790),
        "3015GD": (51.9108, 4.4682),
    }
    monkeypatch.setattr(pipeline.geo, "locate", lambda code: coords_map.get(code, (52.0870, 5.1790)))
    at = AppTest.from_file("../app/app.py", default_timeout=240)
    at.run()
    assert "Vergelijk ziekenhuizen en vergoeding" in at.button[0].label
    at.button_group[0].select("Rotterdam (3015 GD)").run()
    assert not at.exception
    assert at.text_input[0].value == "3015 GD"
    rot_md = "\n".join(m.value for m in at.markdown)
    assert "Voorbeeldweergave" not in rot_md
    assert "Erasmus MC" in rot_md or "Rotterdam" in rot_md

    # 2. Empty radius (Middelburg at 10 km -> 0 hospitals) names nearest hospital nationwide
    monkeypatch.setattr(pipeline.geo, "locate", lambda code: (51.4988, 3.6110))
    at_empty = AppTest.from_file("../app/app.py", default_timeout=240)
    at_empty.run()
    radius_sel = next(s for s in at_empty.selectbox if s.label == "Hoe ver wil je reizen?")
    radius_sel.set_value(10)
    at_empty.button[0].click().run()
    assert not at_empty.exception
    empty_md = "\n".join(m.value for m in at_empty.markdown)
    assert "Geen ziekenhuizen met cijfers binnen 10 km" in empty_md
    assert "Admiraal de Ruyter Ziekenhuis, Goes" in empty_md

    # 3. Zero better nearby (Utrecht 25 km for hip) names nearest boven_gemiddeld hospital nationwide
    monkeypatch.setattr(pipeline.geo, "locate", lambda code: (52.0870, 5.1790))
    at_zero = AppTest.from_file("../app/app.py", default_timeout=240)
    at_zero.run()
    radius_sel2 = next(s for s in at_zero.selectbox if s.label == "Hoe ver wil je reizen?")
    radius_sel2.set_value(25)
    at_zero.button[0].click().run()
    assert not at_zero.exception
    zero_md = "\n".join(m.value for m in at_zero.markdown)
    assert "Wat betekent dit voor je zorgverzekering?" in zero_md
    assert "tot 50 km" in zero_md


def test_colocated_clinics_offset_and_zero_slop_emojis_trends_wcag_and_colophon(monkeypatch):
    import re
    import tomllib
    from pathlib import Path

    from app.data_access import apply_map_coordinate_offsets
    from app.theme import PAGE_ICON_SVG, POLDER_PAPIER_CSS, WCAG_TOKEN_PAIRS
    from pipeline.build_db import connect
    from pipeline.db_queries import locations_for_procedure

    # Co-located Arnhem clinics (6825MH) get distinct map coordinates while preserving distance_km
    con = connect()
    staar_locs = locations_for_procedure(con, "staar")
    arnhem = staar_locs[staar_locs["location_key"].isin(["22220841-6825MH", "22221915-6825MH"])].copy()
    arnhem["distance_km"] = [12.3, 12.3]
    jittered = apply_map_coordinate_offsets(arnhem)
    assert len(set(zip(jittered["map_lat"].round(6), jittered["map_lon"].round(6)))) == 2
    assert jittered["distance_km"].tolist() == [12.3, 12.3]

    # WCAG >= 4.5:1 AA (and >= 6.5:1 AA+) across all theme token pairs and config.toml
    for pair_name, (fg, bg) in WCAG_TOKEN_PAIRS.items():
        ratio = _contrast_ratio(fg, bg)
        assert ratio >= 6.5, f"{pair_name} ({fg} on {bg}) contrast {ratio:.2f}:1 < 6.5:1"
    assert "#94a3b8" not in POLDER_PAPIER_CSS.lower()
    assert "inter" not in POLDER_PAPIER_CSS.lower().split("font-family")[1]

    cfg_path = Path(__file__).resolve().parent.parent / ".streamlit" / "config.toml"
    cfg = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    assert cfg["theme"]["base"] == "light"
    assert _contrast_ratio(cfg["theme"]["textColor"], cfg["theme"]["backgroundColor"]) >= 12.0
    assert PAGE_ICON_SVG.startswith("data:image/svg+xml")

    # Full rendered markdown check: zero emojis, zero <pre><code>, zero hidden 'algemene gezondheid' trend leak
    at = _app(monkeypatch)
    joined = "\n".join(m.value for m in at.markdown) + "\n" + "\n".join(c.value for c in at.caption)
    assert "algemene gezondheid" not in joined.lower()
    assert "<pre>" not in joined and "&lt;div" not in joined and "&lt;details" not in joined
    for banned in ("Zorgkaart", "Independer", "Zorgwijzer", "🩺", "💡", "⏱", "📈"):
        assert banned not in joined
    # Check Unicode Supplemental Symbols / Emoticons range (zero OS color emojis)
    assert not re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", joined)
    # Verify concise single-bar colophon & zero duplicate trust/case-mix boilerplate
    assert "Hoe wij kwaliteit beoordelen" in joined
    assert "bron: Vektis" in joined and "PDOK" in joined
    assert "80%" in joined and "95%" in joined
    assert joined.count("100% onafhankelijk — geen provisie") == 1
    assert "bv-casemix-note" not in joined


def test_specific_hospital_search_and_concise_card_count(monkeypatch):
    at = _app(monkeypatch)
    assert not at.exception

    # Collect cards inside expanders vs cards visible on the main page
    expander_cards = sum(
        m.value.count('<article class="bv-card')
        for exp in at.expander
        for m in exp.markdown
    )
    total_cards = sum(m.value.count('<article class="bv-card') for m in at.markdown)
    main_visible_cards = total_cards - expander_cards

    # Utrecht 50 km for hip has 3 'boven_gemiddeld' hospitals and 26 others tucked in expander
    assert main_visible_cards == 3
    assert expander_cards >= 20
    assert any("Bekijk overige" in exp.label for exp in at.expander)

    # Specific Hospital Search includes nationwide hospitals (even outside 50 km radius)
    lookup = next(s for s in at.selectbox if s.label == "Zoek een specifiek ziekenhuis of kliniek")
    distant_opt = next(opt for opt in lookup.options if "Sint Maartenskliniek" in opt or "Groningen" in opt)
    # AppTest selectbox.set_value accepts the underlying option value or formatted label depending on version;
    # find matching index via options list and select_index
    idx = list(lookup.options).index(distant_opt)
    lookup.select_index(idx).run()
    assert not at.exception

    expander_cards_after = sum(
        m.value.count('<article class="bv-card')
        for exp in at.expander
        for m in exp.markdown
    )
    total_cards_after = sum(m.value.count('<article class="bv-card') for m in at.markdown)
    # Selecting 1 specific hospital adds exactly 1 card to the main visible view
    assert (total_cards_after - expander_cards_after) == 4


def test_show_worse_false_and_app_password_gate(monkeypatch):
    # 1. SHOW_WORSE=false collapses non-better tiers into 'Niet aantoonbaar beter'
    monkeypatch.setenv("SHOW_WORSE", "false")
    at = _app(monkeypatch)
    assert not at.exception
    cautious_md = "\n".join(m.value for m in at.markdown)
    assert "Niet aantoonbaar beter" in cautious_md
    assert '<span class="bv-badge bad">Slechter dan gemiddeld' not in cautious_md

    # 2. APP_PASSWORD gate blocks unauthenticated visitors and unlocks with constant-time match
    monkeypatch.setenv("APP_PASSWORD", "launch-gate-2027")
    at_pw = AppTest.from_file("../app/app.py", default_timeout=240)
    at_pw.run()
    assert not at_pw.exception
    assert at_pw.text_input[0].label == "Wachtwoord"
    assert not any("Betere ziekenhuizen" in m.value for m in at_pw.markdown)

    at_pw.text_input[0].set_value("launch-gate-2027")
    at_pw.run()
    assert not at_pw.exception
    unlocked_md = "\n".join(m.value for m in at_pw.markdown)
    assert "Betere ziekenhuizen" in unlocked_md



def test_hospital_list_reads_naturally():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
    from components import _hospital_list
    assert _hospital_list(["Rivas Zorggroep, Beatrixziekenhuis, Gorinchem", "Park Medisch Centrum, Rotterdam"]) == \
        "Rivas Zorggroep, Beatrixziekenhuis (Gorinchem) en Park Medisch Centrum (Rotterdam)"
    assert _hospital_list(["UMC Utrecht"]) == "UMC Utrecht"


def test_policy_row_zooms_in_per_hospital():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
    from components import _per_hospital_html
    html = _per_hospital_html([("UMC Utrecht, Utrecht", "betaald", "Contract"),
                               ("Park Medisch Centrum, Rotterdam", "deels", "Geen contract: je krijgt maar 75% van het gewone tarief terug")])
    assert "Bekijk de 2 ziekenhuizen" in html
    # the hospital where you may pay extra comes first, with its reason in plain words
    assert html.index("Park Medisch Centrum (Rotterdam)") < html.index("UMC Utrecht (Utrecht)")
    assert "75% van het gewone tarief" in html
    assert _per_hospital_html([]) == ""
