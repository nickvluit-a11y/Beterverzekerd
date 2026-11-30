<script>
  import { ICON } from "./icons.js";
  import { eur, POLICY_TYPE, hospitalLabel, joinNames } from "./util.js";

  let { meta, better, policy, radius, reasons, onpolis } = $props();

  let openId = $state(null);
  let showAllFull = $state(false);
  let showPartial = $state(false);
  const icon = { ok: ICON.check, warn: ICON.alert, unknown: ICON.question };

  function summarize(p) {
    const rows = better.map((h) => ({ h, pay: h.pay[p.id] || ["unknown", null] }));
    const by = (s) => rows.filter((r) => r.pay[0] === s);
    return { ...p, rows, ok: by("ok"), warn: by("warn"), unknown: by("unknown") };
  }
  const all = $derived(
    better.length ? meta.policies.filter((p) => !p.closed || p.id === policy?.id).map(summarize) : []
  );
  const byPrice = (a, b) => (a.premie ?? 1e9) - (b.premie ?? 1e9);
  const full = $derived(all.filter((p) => p.ok.length === better.length).sort(byPrice));
  const partial = $derived(all.filter((p) => p.ok.length < better.length).sort((a, b) => b.ok.length - a.ok.length || byPrice(a, b)));
  const mine = $derived(policy ? summarize(policy) : null);
  const n = $derived(better.length);

  function phrase(p) {
    if (p.ok.length === n) return n === 1 ? "Betaald" : `Betaald bij alle ${n}`;
    const parts = [];
    if (p.warn.length) parts.push(`bij ${p.warn.length} misschien bijbetalen`);
    if (p.unknown.length) parts.push(`bij ${p.unknown.length} nog onbekend`);
    const s = parts.join(", ");
    return s[0].toUpperCase() + s.slice(1);
  }
  const names = (rows) => joinNames(rows.map((r) => hospitalLabel(r.h)));
</script>

<section class="pol" aria-labelledby="pol-h">
  <h2 id="pol-h" class="section-title">Kun je daar terecht met jouw verzekering?</h2>

  {#if n === 0}
    <p class="lede">Er is binnen {radius} km geen aantoonbaar beter ziekenhuis. Kies een grotere afstand om polissen te vergelijken.</p>
  {:else}
    <p class="lede">We kijken alleen naar de {n === 1 ? "betere ziekenhuis" : `${n} betere ziekenhuizen`} hierboven. Betaald betekent: je hoeft niets bij te betalen (behalve je eigen risico).</p>

    {#if mine}
      <div class="answer {mine.ok.length === n ? 'good' : 'mixed'}">
        <span class="big-icon">{@html mine.ok.length === n ? ICON.check : ICON.alert}</span>
        <div>
          <p class="answer-title">
            {#if mine.ok.length === n}
              Met <strong>{mine.name}</strong> kun je bij {n === 1 ? "dit ziekenhuis" : `alle ${n} betere ziekenhuizen`} terecht zonder bij te betalen.
            {:else}
              {#if mine.ok.length === 0}
                Met <strong>{mine.name}</strong> weet je bij geen van de {n} betere ziekenhuizen zeker dat alles betaald wordt.
              {:else}
                Met <strong>{mine.name}</strong> wordt {mine.ok.length} van de {n} betere ziekenhuizen zeker helemaal betaald.
              {/if}
            {/if}
          </p>
          {#if mine.warn.length}<p><strong>Misschien bijbetalen bij:</strong> {names(mine.warn)}</p>{/if}
          {#if mine.unknown.length}<p><strong>Nog onbekend:</strong> {names(mine.unknown)}</p>{/if}
          {#if mine.ok.length < n && full.length}
            <p class="tip">Overstappen kan tot 31 december. Goedkoopste polis die overal betaalt: <strong>{full[0].name}</strong>, {eur(full[0].premie)} per maand.</p>
          {/if}
        </div>
      </div>
    {/if}

    {#snippet row(p)}
      <li class="row" class:open={openId === p.id}>
        <button type="button" class="row-head" aria-expanded={openId === p.id} onclick={() => (openId = openId === p.id ? null : p.id)}>
          <span class="name"><strong>{p.name}</strong>
            <span class="tags"><span class="tag">{POLICY_TYPE[p.type]?.name ?? p.type}</span>{#if p.closed}<span class="tag">{p.closed}</span>{/if}</span></span>
          <span class="status {p.ok.length === n ? 'ok' : p.warn.length ? 'warn' : 'unknown'}">
            {@html p.ok.length === n ? ICON.check : p.warn.length ? ICON.alert : ICON.question}{phrase(p)}</span>
          <span class="price num">{eur(p.premie)}<small>per maand</small></span>
          <span class="more">Per ziekenhuis {@html ICON.chevron}</span>
        </button>
        <div class="drawer"><div>
          <ul class="per">
            {#each p.rows as r (r.h.key)}
              <li><span class="status {r.pay[0]} icon-only">{@html icon[r.pay[0]]}</span>
                <span><strong>{hospitalLabel(r.h)}</strong><br /><span class="reason">{r.pay[1] != null ? reasons[r.pay[1]] : "Nog niet bekend bij ons"}</span></span></li>
            {/each}
          </ul>
          <div class="row-foot">
            {#if policy?.id !== p.id}<button type="button" class="link-btn" onclick={() => onpolis(p.id)}>Dit is mijn verzekering</button>{/if}
            {#if p.source}<a href={p.source} target="_blank" rel="noopener">Polis en premie bij {p.label} {@html ICON.external}</a>{/if}
          </div>
        </div></div>
      </li>
    {/snippet}

    <div class="group">
      <h3>{full.length} {full.length === 1 ? "polis betaalt" : "polissen betalen"} bij {n === 1 ? "dit ziekenhuis" : `alle ${n} betere ziekenhuizen`}</h3>
      {#if full.length}
        <ul class="rows">{#each showAllFull ? full : full.slice(0, 5) as p (p.id)}{@render row(p)}{/each}</ul>
        {#if full.length > 5}
          <button type="button" class="link-btn" aria-expanded={showAllFull} onclick={() => (showAllFull = !showAllFull)}>{@html ICON.chevron}{showAllFull ? "Toon minder" : `Toon alle ${full.length}`}</button>
        {/if}
      {:else}
        <p class="lede">Geen enkele polis betaalt zeker bij al deze ziekenhuizen.</p>
      {/if}
    </div>

    {#if partial.length}
      <div class="group">
        <button type="button" class="link-btn big" aria-expanded={showPartial} onclick={() => (showPartial = !showPartial)}>
          {@html ICON.chevron}{partial.length} {partial.length === 1 ? "polis betaalt" : "polissen betalen"} niet overal (vaak goedkoper)
        </button>
        {#if showPartial}<ul class="rows">{#each partial as p (p.id)}{@render row(p)}{/each}</ul>{/if}
      </div>
    {/if}

    <details class="explain">
      <summary>Wat is het verschil tussen de polissen? {@html ICON.chevron}</summary>
      <ul>
        {#each Object.values(POLICY_TYPE) as t}<li><strong>{t.name}:</strong> {t.explain}</li>{/each}
      </ul>
    </details>
  {/if}
</section>

<style>
  .pol { margin-top: 3rem; border-radius: var(--radius-lg); padding: clamp(1.25rem, 4vw, 3rem); background: var(--band); display: grid; gap: 1.25rem; }
  .answer { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 1rem; background: var(--panel); border-radius: var(--radius); padding: 1.25rem; box-shadow: var(--lift); border-left: 6px solid var(--ok); }
  .answer.mixed { border-left-color: var(--warn); }
  .answer p { margin: .2rem 0 0; }
  .answer-title { font: 500 1.25rem/1.35 var(--font-display); margin: 0 !important; }
  .big-icon { width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center; background: var(--ok-bg); color: var(--ok); }
  .mixed .big-icon { background: var(--warn-bg); color: var(--warn); }
  .big-icon :global(svg) { width: 26px; height: 26px; }
  .tip { color: var(--soft); }
  .group { display: grid; gap: .75rem; justify-items: start; }
  .group h3 { font-size: 1.25rem; }
  .rows { list-style: none; margin: 0; padding: 0; display: grid; gap: .6rem; width: 100%; }
  .row { background: var(--panel); border-radius: var(--radius); box-shadow: var(--lift); border: 2px solid transparent; transition: border-color .2s, transform .2s var(--ease); animation: rise .35s var(--ease) both; }
  .row:hover, .row.open { border-color: var(--accent); }
  .row-head { width: 100%; border: 0; background: transparent; text-align: left; padding: 1rem 1.2rem; display: grid;
    grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr) auto auto; gap: 1rem; align-items: center; }
  .name { display: grid; gap: .3rem; min-width: 0; }
  .name strong { font: 600 1.08rem/1.25 var(--font-display); }
  .tags { display: flex; gap: .35rem; flex-wrap: wrap; }
  .row-head .status { justify-self: start; }
  .price { text-align: right; font: 700 1.25rem var(--font-display); white-space: nowrap; }
  .price small { display: block; font: 500 .75rem var(--font-body); color: var(--soft); }
  .more { display: inline-flex; align-items: center; gap: .15rem; color: var(--accent); font-weight: 600; font-size: .9rem; text-decoration: underline; text-underline-offset: 4px; white-space: nowrap; }
  .more :global(svg) { width: 16px; height: 16px; transition: transform .25s var(--ease); }
  .open .more :global(svg) { transform: rotate(90deg); }
  .drawer { display: grid; grid-template-rows: 0fr; transition: grid-template-rows .35s var(--ease); }
  .drawer > div { overflow: hidden; }
  .open .drawer { grid-template-rows: 1fr; }
  .per { list-style: none; margin: 0; padding: 0 1.2rem; display: grid; gap: .1rem; }
  .per li { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: .7rem; align-items: start; padding: .55rem 0; border-top: 1px solid var(--line); }
  .icon-only { padding: .3rem; }
  .reason { color: var(--soft); font-size: .93rem; }
  .row-foot { display: flex; gap: 1.25rem; flex-wrap: wrap; align-items: center; padding: .75rem 1.2rem 1.1rem; }
  .row-foot a { display: inline-flex; align-items: center; gap: .3rem; font-weight: 600; }
  .row-foot a :global(svg) { width: 16px; height: 16px; }
  .big { font-size: 1.05rem; }
  .explain { background: var(--panel); border-radius: var(--radius); padding: .9rem 1.2rem; box-shadow: var(--lift); justify-self: start; max-width: 70ch; }
  .explain summary { cursor: pointer; font-weight: 600; color: var(--accent); list-style: none; display: inline-flex; align-items: center; gap: .3rem; text-decoration: underline; text-underline-offset: 4px; }
  .explain summary::-webkit-details-marker { display: none; }
  .explain summary :global(svg) { width: 16px; height: 16px; transition: transform .25s var(--ease); }
  .explain[open] summary :global(svg) { transform: rotate(90deg); }
  .explain ul { margin: .6rem 0 0; padding-left: 1.1rem; display: grid; gap: .35rem; }
  @media (max-width: 760px) {
    .row-head { grid-template-columns: minmax(0, 1fr) auto; }
    .row-head .status { grid-column: 1 / -1; grid-row: 2; }
    .row-head .more { grid-column: 1 / -1; }
  }
</style>
