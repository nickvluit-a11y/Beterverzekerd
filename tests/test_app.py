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
    # Coordinates in Zeeland (51.50, 3.61) within 10 km: hospitals exist, none 'boven_gemiddeld' for hip
    monkeypatch.setattr(pipeline.geo, "locate", lambda code: (51.5000, 3.8900))
    at = AppTest.from_file("../app/app.py", default_timeout=240)
    at.run()
    radius = next(s for s in at.selectbox if s.label == "Hoe ver wil je reizen?")
    radius.set_value(10)
    at.button[0].click().run()
    assert not at.exception
    joined = "\n".join(m.value for m in at.markdown)
    assert "Wat betekent dit voor je zorgverzekering?" in joined
