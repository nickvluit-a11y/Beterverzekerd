"""The website: exported data (pipeline.export_web) and the small server (web/server.py)."""

import json

import pytest
from starlette.testclient import TestClient


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    import pipeline.export_web as ex
    out = tmp_path_factory.mktemp("data")
    ex.OUT = out
    assert ex.main() == 0
    return out


def test_export_has_meta_and_one_file_per_procedure(exported):
    meta = json.loads((exported / "meta.json").read_text(encoding="utf-8"))
    assert {p["id"] for p in meta["procedures"]} >= {"heup", "knie", "staar"}
    assert all(p["id"] == f"{p['label']}|{p['polis']}" for p in meta["policies"])
    # premiums only when confirmed on the insurer's own site: never invented
    assert all(p["premie"] is None or 100 < p["premie"] < 300 for p in meta["policies"])
    for proc in meta["procedures"]:
        assert (exported / f"{proc['id']}.json").exists()


def test_export_hospitals_carry_plain_points_and_pay_per_policy(exported):
    meta = json.loads((exported / "meta.json").read_text(encoding="utf-8"))
    data = json.loads((exported / "knie.json").read_text(encoding="utf-8"))
    better = [h for h in data["hospitals"] if h["verdict"] == "better"]
    assert better, "expected some better hospitals for knee replacement"
    for h in better:
        assert h["points"], "a better hospital says in plain words why"
        assert all(p["text"] for p in h["points"])
        assert set(h["pay"]) == {p["id"] for p in meta["policies"]}
        for outcome, reason in h["pay"].values():
            assert outcome in ("ok", "warn", "unknown")
            assert 0 <= reason < len(data["reasons"])
    # the site never labels a hospital 'worse'
    assert {h["verdict"] for h in data["hospitals"]} <= {"better", "same", "nodata"}
    assert all(-90 < h["lat"] < 90 and -180 < h["lon"] < 180 for h in data["hospitals"])


def _client(monkeypatch, password=""):
    import web.server as server
    monkeypatch.setenv("APP_PASSWORD", password)
    monkeypatch.setattr(server, "locate", lambda code: (52.086, 5.18) if code.startswith("3584") else None)
    return TestClient(server.app)


def test_server_health_and_postcode_lookup(monkeypatch):
    client = _client(monkeypatch)
    assert client.get("/health").text == "ok"
    assert client.get("/api/locate", params={"postcode": "3584 cx"}).json() == {"lat": 52.086, "lon": 5.18}
    assert client.get("/api/locate", params={"postcode": "9999ZZ"}).status_code == 404
    assert client.get("/api/locate", params={"postcode": "abc"}).status_code == 400


def test_server_password_gate(monkeypatch):
    client = _client(monkeypatch, password="geheim")
    assert client.get("/", follow_redirects=False).headers["location"] == "/login"
    assert client.get("/api/locate", params={"postcode": "3584CX"}).status_code == 401
    assert "klopt niet" in client.post("/login", data={"password": "fout"}).text
    assert client.post("/login", data={"password": "geheim"}, follow_redirects=False).status_code == 303
    assert client.get("/api/locate", params={"postcode": "3584CX"}).status_code == 200


def test_frequencies_read_like_people_talk():
    from pipeline.export_web import _freq
    assert _freq(0.0033, 430) == "1 op de 300"
    assert _freq(0.013, None) == "1 op de 75"
    assert _freq(0, 430) == "0 van de 430"
    assert _freq(0.9897, 777) == "99 van de 100"


def test_server_accepts_several_passwords_and_withdraws_one(monkeypatch):
    client = _client(monkeypatch, password="nick-1, christiaan-2")
    assert client.post("/login", data={"password": "christiaan-2"}, follow_redirects=False).status_code == 303
    assert client.get("/api/locate", params={"postcode": "3584CX"}).status_code == 200
    # removing Christiaan's password ends his access, Nick's keeps working
    monkeypatch.setenv("APP_PASSWORD", "nick-1")
    assert client.get("/api/locate", params={"postcode": "3584CX"}).status_code == 401
