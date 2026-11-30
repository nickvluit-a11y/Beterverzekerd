<script>
  import { onMount } from "svelte";
  import Hero from "./lib/Hero.svelte";
  import MapView from "./lib/MapView.svelte";
  import HospitalCard from "./lib/HospitalCard.svelte";
  import Policies from "./lib/Policies.svelte";
  import { ICON } from "./lib/icons.js";
  import { km, kmText, hospitalLabel } from "./lib/util.js";

  const EXAMPLE = { pc: "3584 CX", lat: 52.08602, lon: 5.1796 };
  const RADII = [10, 25, 50, 100];

  let meta = $state(null);
  let cache = $state({});
  let where = $state({ ...EXAMPLE, example: true });
  let proc = $state("knie");
  let radius = $state(50);
  let polisId = $state("");
  let openKey = $state(null);
  let hotKey = $state(null);
  let showOthers = $state(false);
  let loadError = $state("");

  const data = $derived(cache[proc]);
  const policy = $derived(meta?.policies.find((p) => p.id === polisId) || null);
  const procInfo = $derived(meta?.procedures.find((p) => p.id === proc));
  const near = $derived(
    data
      ? data.hospitals
          .map((h) => ({ ...h, dist: km(where.lat, where.lon, h.lat, h.lon) }))
          .filter((h) => h.dist <= radius)
          .sort((a, b) => a.dist - b.dist)
      : []
  );
  const better = $derived(near.filter((h) => h.verdict === "better").map((h, i) => ({ ...h, n: i + 1 })));
  const others = $derived(near.filter((h) => h.verdict !== "better"));
  const nearestBetterOutside = $derived(
    data && better.length === 0
      ? data.hospitals
          .filter((h) => h.verdict === "better")
          .map((h) => ({ ...h, dist: km(where.lat, where.lon, h.lat, h.lon) }))
          .sort((a, b) => a.dist - b.dist)[0]
      : null
  );

  async function loadProc(id) {
    if (cache[id]) return;
    try {
      const res = await fetch(`/data/${id}.json`);
      if (!res.ok) throw new Error(res.statusText);
      cache[id] = await res.json();
    } catch (e) {
      loadError = "De gegevens konden niet laden. Ververs de pagina.";
    }
  }

  function readUrl() {
    const q = new URLSearchParams(location.search);
    if (q.get("ingreep")) proc = q.get("ingreep");
    if (RADII.includes(Number(q.get("km")))) radius = Number(q.get("km"));
    if (q.get("polis")) polisId = q.get("polis");
    return q.get("postcode");
  }

  $effect(() => {
    // keep the address bar shareable: ?postcode=…&ingreep=…&km=…&polis=…
    const q = new URLSearchParams();
    if (!where.example) q.set("postcode", where.pc);
    q.set("ingreep", proc);
    q.set("km", String(radius));
    if (polisId) q.set("polis", polisId);
    history.replaceState(null, "", `?${q}`);
  });

  $effect(() => { loadProc(proc); });

  async function locate(pc) {
    const res = await fetch(`/api/locate?postcode=${encodeURIComponent(pc)}`);
    if (!res.ok) return null;
    return await res.json();
  }

  async function search({ pc, proc: p, polis }) {
    proc = p;
    polisId = polis;
    openKey = null;
    showOthers = false;
    if (pc && pc !== where.pc) {
      const found = await locate(pc);
      if (!found) return "We konden deze postcode niet vinden. Probeer bijvoorbeeld 3584 CX.";
      where = { pc, lat: found.lat, lon: found.lon, example: false };
    } else if (pc) {
      where = { ...where, example: false };
    }
    document.getElementById("resultaat")?.scrollIntoView({ behavior: "smooth", block: "start" });
    return "";
  }

  function pick(key) {
    openKey = key;
    const el = document.getElementById(`h-${key}`);
    el?.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  onMount(async () => {
    const pc = readUrl();
    try {
      meta = await (await fetch("/data/meta.json")).json();
    } catch (e) {
      loadError = "De gegevens konden niet laden. Ververs de pagina.";
    }
    if (meta && !meta.procedures.some((p) => p.id === proc)) proc = meta.procedures[0].id;
    if (pc) {
      const found = await locate(pc);
      if (found) where = { pc, lat: found.lat, lon: found.lon, example: false };
    }
  });
</script>

<div class="wrap">
  <header class="top">
    <a class="brand" href="/">
      <span class="brand-mark"><svg viewBox="0 0 32 32" width="20" height="20"><path d="M13 6h6v7h7v6h-7v7h-6v-7H6v-6h7z" fill="#04E1CB"/></svg></span>
      Beterverzekerd
    </a>
    <small>{@html ICON.shield} Onafhankelijk, geen provisie</small>
  </header>

  {#if meta}
    <Hero {meta} {where} {proc} {polisId} onsearch={search} />
  {/if}

  {#if loadError}
    <p class="error" role="alert">{loadError}</p>
  {/if}

  <section id="resultaat" class="result" aria-live="polite">
    {#if data && procInfo}
      <div class="result-head">
        {#if where.example}
          <p class="example">Voorbeeld voor Utrecht ({where.pc}). Vul hierboven je eigen postcode in.</p>
        {/if}
        <h2 class="section-title">
          {#if better.length}
            <span class="hi">{better.length} {better.length === 1 ? "ziekenhuis" : "ziekenhuizen"}</span>
            binnen {radius} km {better.length === 1 ? "is" : "zijn"} aantoonbaar beter voor een {procInfo.name.toLowerCase()}
          {:else}
            Binnen {radius} km is geen ziekenhuis aantoonbaar beter voor een {procInfo.name.toLowerCase()}
          {/if}
        </h2>
        <p class="lede">
          Van de {near.length} ziekenhuizen en klinieken rond {where.pc}. Aantoonbaar beter betekent: op een gemeten
          uitkomst duidelijk beter dan het landelijk gemiddelde, en nergens slechter.
        </p>
        <div class="radius">
          <span>Hoe ver wil je reizen?</span>
          <div class="seg" role="group" aria-label="Afstand">
            {#each RADII as r}
              <button type="button" aria-pressed={radius === r} onclick={() => { radius = r; openKey = null; }}>{r} km</button>
            {/each}
          </div>
        </div>
      </div>

      <div class="stage">
        <div class="map-col">
          <MapView center={where} {radius} {better} {others} {hotKey} onpick={pick} onhot={(k) => (hotKey = k)} />
        </div>
        <div class="list-col">
          {#if better.length === 0 && nearestBetterOutside}
            <div class="empty">
              <p>Het dichtstbijzijnde betere ziekenhuis is <strong>{hospitalLabel(nearestBetterOutside)}</strong>, op {kmText(nearestBetterOutside.dist)} km.</p>
              <button type="button" class="pill-btn" onclick={() => (radius = RADII.find((r) => r >= nearestBetterOutside.dist) || 100)}>
                Zoek tot {RADII.find((r) => r >= nearestBetterOutside.dist) || 100} km {@html ICON.chevron}
              </button>
            </div>
          {/if}
          <ol class="cards">
            {#each better as h (h.key)}
              <li>
                <HospitalCard
                  {h}
                  reasons={data.reasons}
                  {policy}
                  open={openKey === h.key}
                  hot={hotKey === h.key}
                  ontoggle={() => (openKey = openKey === h.key ? null : h.key)}
                  onhot={(on) => (hotKey = on ? h.key : null)}
                />
              </li>
            {/each}
          </ol>
          {#if others.length}
            <div class="others">
              <button type="button" class="link-btn" aria-expanded={showOthers} onclick={() => (showOthers = !showOthers)}>
                {@html ICON.chevron}
                {showOthers ? "Verberg" : "Bekijk"} de {others.length} andere ziekenhuizen in de buurt
              </button>
              {#if showOthers}
                <ul>
                  {#each others as h (h.key)}
                    <li onmouseenter={() => (hotKey = h.key)} onmouseleave={() => (hotKey = null)}>
                      <span><strong>{h.name}</strong>{h.place ? `, ${h.place}` : ""}<br />
                        <small>{h.verdict === "nodata" ? "Nog geen metingen" : "Geen duidelijk verschil met het gemiddelde"}</small></span>
                      <span class="num">{kmText(h.dist)} km</span>
                    </li>
                  {/each}
                </ul>
              {/if}
            </div>
          {/if}
        </div>
      </div>

      <Policies {meta} {better} {policy} {radius} reasons={data.reasons} onpolis={(id) => (polisId = id)} />
    {:else if !loadError}
      <p class="loading">Even laden…</p>
    {/if}
  </section>

  <footer class="foot">
    <p><strong>Waar komt dit vandaan?</strong> Kwaliteit: Zorginstituut Nederland (openbare data, meest recente meetjaar).
      Wachttijden: Nederlandse Zorgautoriteit. Contracten: de zorgzoekers van de verzekeraars zelf, voor {meta?.year ?? 2027}.
      Premies alleen als ze op de site van de verzekeraar zelf staan.</p>
    <p>Een contract is geen garantie dat je terecht kunt (er kan een maximum zijn). Het eigen risico (€ {meta?.eigen_risico ?? 385})
      betaal je altijd zelf. Dit is geen medisch of financieel advies.</p>
    <p>Kaart: Kadaster / PDOK.</p>
  </footer>
</div>

<style>
  .result { padding-top: 3rem; display: grid; gap: 1.5rem; }
  .result-head { display: grid; gap: .25rem; }
  .hi { color: var(--accent); }
  .example { margin: 0 0 .5rem; display: inline-block; justify-self: start; background: var(--panel); border-radius: 999px; padding: .35rem 1rem;
    font-size: .9rem; color: var(--soft); box-shadow: var(--lift); }
  .radius { display: flex; align-items: center; gap: .75rem; flex-wrap: wrap; margin-top: 1rem; font-weight: 600; }
  .stage { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr); gap: 1.5rem; align-items: start; }
  .map-col { position: sticky; top: 16px; }
  .cards { list-style: none; margin: 0; padding: 0; display: grid; gap: .9rem; }
  .empty { background: var(--panel); border-radius: var(--radius); padding: 1.25rem; box-shadow: var(--lift); display: grid; gap: .75rem; justify-items: start; }
  .empty p { margin: 0; }
  .others { margin-top: 1rem; }
  .others ul { list-style: none; padding: 0; margin: .75rem 0 0; display: grid; gap: 0; background: var(--panel); border-radius: var(--radius); box-shadow: var(--lift); overflow: hidden; }
  .others li { display: flex; justify-content: space-between; gap: 1rem; padding: .7rem 1.1rem; border-top: 1px solid var(--line); font-size: .95rem; }
  .others li:first-child { border-top: 0; }
  .others small { color: var(--soft); }
  .loading, .error { padding: 2rem 0; color: var(--soft); }
  .foot { margin-top: 4rem; padding-top: 1.5rem; border-top: 1px solid var(--line); color: var(--soft); font-size: .88rem; display: grid; gap: .25rem; max-width: 78ch; }
  .foot p { margin: 0; }
  @media (max-width: 860px) {
    .stage { grid-template-columns: minmax(0, 1fr); }
    .map-col { position: relative; top: 0; }
  }
</style>
