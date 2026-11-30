"""Serve the website (web/dist) with an optional password and one small API: postcode -> position.

Everything else is static: the browser loads web/dist and the JSON files from pipeline.export_web.
Set APP_PASSWORD to show a password page first (private preview); leave it empty for the public site.
Several passwords are allowed, separated by commas (one per person, so each can be withdrawn on its own).

Usage: uvicorn web.server:app --port 8000
"""

from __future__ import annotations

import hashlib
import hmac
import os
import sys
from pathlib import Path

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline.geo import clean_postcode, locate  # noqa: E402

DIST = Path(os.environ.get("WEB_DIST", ROOT / "web" / "dist"))
DATA = ROOT / "web" / "data"  # written by pipeline.export_web
COOKIE = "bv_access"
OPEN_PATHS = ("/health", "/login", "/favicon.svg")


def _passwords() -> list[str]:
    return [p.strip() for p in os.environ.get("APP_PASSWORD", "").split(",") if p.strip()]


def _matches(given: str, passwords: list[str]) -> str | None:
    """The password that `given` equals (constant-time per comparison), or None."""
    hit = None
    for p in passwords:
        if hmac.compare_digest(given.encode(), p.encode()):
            hit = p
    return hit


def _token(password: str) -> str:
    return hmac.new(password.encode(), b"beterverzekerd-access", hashlib.sha256).hexdigest()


class PasswordGate(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        passwords = _passwords()
        if not passwords or request.url.path in OPEN_PATHS:
            return await call_next(request)
        if _matches(request.cookies.get(COOKIE, ""), [_token(p) for p in passwords]):
            return await call_next(request)
        if request.url.path.startswith(("/api/", "/data/")):
            return JSONResponse({"error": "login"}, status_code=401)
        return RedirectResponse("/login", status_code=303)


LOGIN = """<!doctype html><html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Beterverzekerd</title><link rel="icon" href="/favicon.svg">
<style>
body{{margin:0;min-height:100vh;display:grid;place-items:center;font:17px/1.5 system-ui,sans-serif;background:#EAF5FE;color:#08285C;padding:16px}}
form{{background:linear-gradient(115deg,#0228B8,#066AFE);color:#fff;border-radius:28px;padding:40px 32px;max-width:420px;width:100%;
box-shadow:0 26px 40px -12px rgba(6,106,254,.4);display:grid;gap:14px}}
h1{{margin:0;font-weight:500;font-size:1.8rem;letter-spacing:-.02em}} p{{margin:0;opacity:.85}}
input{{height:56px;border-radius:16px;border:1.5px solid rgba(255,255,255,.5);background:rgba(255,255,255,.15);color:#fff;padding:0 16px;font:inherit}}
input:focus{{outline:none;background:#fff;color:#08285C}}
button{{height:56px;border:0;border-radius:999px;background:#fff;color:#08285C;font:600 1rem system-ui,sans-serif;cursor:pointer}}
.err{{background:#fff;color:#8C1D1D;border-radius:12px;padding:8px 12px;opacity:1}}
</style></head><body><form method="post" action="/login"><h1>Beterverzekerd</h1>
<p>Deze site is nog in voorbereiding. Vul het wachtwoord in dat je hebt gekregen.</p>{error}
<label for="pw" style="position:absolute;left:-9999px">Wachtwoord</label>
<input id="pw" name="password" type="password" placeholder="Wachtwoord" autofocus autocomplete="current-password">
<button type="submit">Bekijken</button></form></body></html>"""


async def login(request: Request):
    error = ""
    if request.method == "POST":
        form = await request.form()
        password = _matches(str(form.get("password", "")), _passwords())
        if password:
            response = RedirectResponse("/", status_code=303)
            response.set_cookie(COOKIE, _token(password), max_age=60 * 60 * 24 * 30, httponly=True, samesite="lax",
                                secure=request.url.scheme == "https")
            return response
        error = '<p class="err">Dat wachtwoord klopt niet.</p>'
    return HTMLResponse(LOGIN.format(error=error))


async def api_locate(request: Request):
    code = clean_postcode(request.query_params.get("postcode", ""))
    if not code:
        return JSONResponse({"error": "postcode"}, status_code=400)
    found = locate(code)
    if not found:
        return JSONResponse({"error": "not found"}, status_code=404)
    return JSONResponse({"lat": found[0], "lon": found[1]}, headers={"Cache-Control": "public, max-age=86400"})


async def health(_: Request):
    return PlainTextResponse("ok")


app = Starlette(
    routes=[
        Route("/health", health),
        Route("/login", login, methods=["GET", "POST"]),
        Route("/api/locate", api_locate),
        Mount("/data", StaticFiles(directory=DATA, check_dir=False), name="data"),
        Mount("/", StaticFiles(directory=DIST, html=True, check_dir=False), name="site"),
    ],
    middleware=[Middleware(PasswordGate)],
)
