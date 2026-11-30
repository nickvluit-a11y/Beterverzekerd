"""Writes the architecture SVG used in architectuur.html (hand-placed boxes, computed arrows)."""
B = {}  # name -> (x, y, w, h)
out = []
def box(name, x, y, w, h, title, sub, kind="node"):
    B[name] = (x, y, w, h)
    out.append(f'<g class="{kind}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12"/>'
               f'<text x="{x+14}" y="{y+24}" class="t">{title}</text>')
    for i, line in enumerate(sub):
        out.append(f'<text x="{x+14}" y="{y+44+i*16}" class="s">{line}</text>')
    out.append('</g>')
def pt(name, side, f=0.5):
    x, y, w, h = B[name]
    return {"l": (x, y+h*f), "r": (x+w, y+h*f), "t": (x+w*f, y), "b": (x+w*f, y+h)}[side]
def arrow(a, sa, b, sb, label="", kind="auto", fa=0.5, fb=0.5, lx=None, ly=None):
    (x1, y1), (x2, y2) = pt(a, sa, fa), pt(b, sb, fb)
    if sa in "lr" and sb in "lr" and abs(y1 - y2) > 1:
        mx = (x1 + x2) / 2
        d = f"M{x1},{y1} H{mx} V{y2} H{x2-2}"
        tx, ty = (mx + 6, (y1 + y2) / 2) if lx is None else (lx, ly)
    else:
        d = f"M{x1},{y1} L{x2 - (2 if sb in 'lr' else 0)},{y2 - (2 if sb == 't' else 0)}"
        tx, ty = ((x1 + x2) / 2 + 6, (y1 + y2) / 2 - 4) if lx is None else (lx, ly)
    out.append(f'<path class="e {kind}" d="{d}" marker-end="url(#ah-{kind})"/>')
    if label:
        out.append(f'<text class="el" x="{tx}" y="{ty}">{label}</text>')

heads = [(20, "1 · Bronnen"), (330, "2 · Ophalen"), (560, "3 · Verwerken"), (790, "4 · Opslaan"), (1000, "5 · Website")]
for x, h in heads:
    out.append(f'<text x="{x}" y="28" class="h">{h}</text>')

box("zi", 20, 50, 240, 78, "Zorginstituut (Zorginzicht)", ["kwaliteit per ziekenhuislocatie", "+ indicatorgidsen (definities)"], "node src")
box("ins", 20, 146, 240, 62, "CZ · VGZ · Menzis", ["contract per locatie (zorgzoekers)"], "node src")
box("hos", 20, 226, 240, 62, "Sites van ziekenhuizen", ["contractpagina's: alleen controle"], "node muted")
box("nza", 20, 306, 240, 62, "NZa", ["wachttijden (site weert bots)"], "node src")
box("zk", 20, 386, 240, 62, "Zilveren Kruis", ["contractlijst (zoeker weert scripts)"], "node src")
box("pol", 20, 466, 240, 62, "Sites van de verzekeraars", ["polissen en premies 2027"], "node src")

box("gha", 330, 50, 190, 238, "GitHub Actions", ["fetch-data: ma + do 06:41", "één script per bron, een", "kapotte bron blokkeert", "de rest niet", "", "check-sources (ma):", "werken de bronnen nog?"], "node run")
box("man", 330, 306, 190, 222, "Met de hand (Nick)", ["NZa-bestand downloaden", "", "ZK-lijst via de browser", "", "polissen invullen; premies", "daarna automatisch", "gecontroleerd op de", "site van de verzekeraar"], "node hand")

box("link", 560, 50, 190, 78, "Koppelen", ["op AGB-code van de", "vestiging + postcode"])
box("judge", 560, 160, 190, 78, "Oordeel per ziekenhuis", ["beter / geen verschil,", "regels uit de gidsen"])
box("pay", 560, 270, 190, 78, "Wat betaalt elke polis", ["per ziekenhuis: betaald,", "misschien bij, onbekend"])

box("repo", 790, 50, 170, 94, "GitHub-repo", ["CSV's met bron +", "peildatum, met historie", "(data/manual, processed)"])
box("db", 790, 176, 170, 62, "DuckDB", ["gebouwd bij elke deploy"])
box("json", 790, 270, 170, 78, "JSON per ingreep", ["meta.json, heup.json,", "knie.json, staar.json"])

box("rail", 1000, 50, 180, 94, "Railway", ["web/server.py:", "wachtwoord, bestanden,", "/api/locate"], "node site")
box("web", 1000, 176, 180, 110, "Browser (Svelte)", ["laadt de JSON één keer;", "afstand, filters en", "polissen rekent hij zelf"], "node site")
box("pdok", 1000, 386, 180, 78, "PDOK (Kadaster)", ["postcode → locatie", "kaart van Nederland"], "node src")
box("you", 1000, 318, 180, 44, "Bezoeker", [], "node you")

arrow("zi", "r", "gha", "l", fb=89/238 - 50/238 + 0.0)
arrow("ins", "r", "gha", "l", fb=(177-50)/238)
arrow("hos", "r", "gha", "l", "", "muted", fb=(257-50)/238)
arrow("nza", "r", "man", "l", "", "hand", fb=(337-306)/222)
arrow("zk", "r", "man", "l", "", "hand", fb=(417-306)/222)
arrow("pol", "r", "man", "l", "", "hand", fb=(497-306)/222)
arrow("gha", "r", "link", "l", fa=(89-50)/238, fb=0.5)
arrow("man", "r", "link", "l", "", "hand", fa=0.1, fb=0.8)
arrow("link", "b", "judge", "t")
arrow("judge", "b", "pay", "t")
arrow("pay", "r", "repo", "l", "commit", fa=0.3, fb=0.85, lx=760, ly=305)
arrow("repo", "b", "db", "t")
arrow("db", "b", "json", "t", "export", lx=880, ly=262)
arrow("json", "r", "web", "l", "1× laden", fb=0.75, lx=966, ly=300)
arrow("rail", "b", "web", "t", "pagina", lx=1096, ly=166)
arrow("web", "b", "you", "t")
out.append('<path class="e live" d="M1180,125 H1192 V409 H1182" marker-end="url(#ah-live)"/>')
out.append('<path class="e live" d="M1000,268 H986 V445 H998" marker-end="url(#ah-live)"/>')

defs = "".join(f'<marker id="ah-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10z" class="mk {k}"/></marker>' for k in ["auto", "hand", "muted", "live"])
# remove the placeholder rail->pdok arrow (drawn by hand above with a side route)
svg = f'<svg viewBox="0 0 1200 548" role="img" aria-label="Datastroom van Beterverzekerd: bronnen, ophalen, verwerken, opslaan en website" class="arch"><defs>{defs}</defs>{"".join(out)}</svg>'
open("architectuur.svg.html", "w").write(svg)
print(len(svg))
