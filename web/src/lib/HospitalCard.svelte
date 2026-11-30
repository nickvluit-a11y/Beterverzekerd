<script>
  import { ICON } from "./icons.js";
  import { kmText, PAY_TEXT } from "./util.js";

  let { h, reasons, policy, open, hot, ontoggle, onhot } = $props();

  const pay = $derived(policy ? h.pay[policy.id] : null);
  const payIcon = { ok: ICON.check, warn: ICON.alert, unknown: ICON.question };
</script>

<article id="h-{h.key}" class="card" class:open class:hot onmouseenter={() => onhot(true)} onmouseleave={() => onhot(false)}>
  <button type="button" class="head" aria-expanded={open} onclick={ontoggle}>
    <span class="n" aria-hidden="true">{h.n}</span>
    <span class="body">
      <span class="title"><strong>{h.name}</strong><span class="where">{h.place || h.kind}</span></span>
      <ul class="points">
        {#each h.points as p}<li>{@html ICON.check}<span>{p.text}</span></li>{/each}
      </ul>
      {#if policy && pay}
        <span class="status {pay[0]}">{@html payIcon[pay[0]]}{PAY_TEXT[pay[0]]} met {policy.name}</span>
      {/if}
    </span>
    <span class="side">
      <span class="km num">{kmText(h.dist)}<small>&nbsp;km</small></span>
      <span class="more">{open ? "Minder" : "Meer info"} {@html ICON.chevron}</span>
    </span>
  </button>
  <div class="drawer"><div>
    <div class="why-better">
      <h4>Waarom beter?</h4>
      <ul>
        {#each h.points as p}<li><strong>{p.text}</strong>{#if p.detail}<span>{p.detail}</span>{/if}</li>{/each}
      </ul>
    </div>
    <div class="facts">
      <div><b class="num">{h.wait != null ? `± ${Math.round(h.wait)} weken` : "Onbekend"}</b><span>wachttijd tot de operatie</span></div>
      <div><b class="num">{h.volume != null ? Math.round(h.volume) : "Onbekend"}</b><span>operaties per jaar</span></div>
      <div><b class="num">{h.year ?? "–"}</b><span>jaar van de meting</span></div>
    </div>
    {#if policy && pay}
      <p class="why"><strong>{policy.name}:</strong> {reasons[pay[1]]}.</p>
    {:else}
      <p class="why">Kies bovenaan je zorgverzekering om te zien of je hier zonder bijbetalen terechtkunt. Of bekijk hieronder alle polissen.</p>
    {/if}
    <p class="note">{h.kind}. Beter betekent: op deze uitkomst duidelijk beter dan het landelijk gemiddelde, rekening houdend met toeval.</p>
  </div></div>
</article>

<style>
  .card { background: var(--panel); border-radius: var(--radius); box-shadow: var(--lift); border: 2px solid transparent; overflow: hidden;
    transition: transform .25s var(--ease), border-color .2s, box-shadow .25s; animation: rise .45s var(--ease) both; }
  .card.hot, .card:hover { border-color: var(--accent); transform: translateY(-2px); }
  .head { width: 100%; border: 0; background: transparent; text-align: left; padding: 1.1rem 1.2rem; display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 1rem; align-items: start; }
  .n { width: 36px; height: 36px; border-radius: 50%; display: grid; place-items: center; background: linear-gradient(135deg, var(--hero-b), var(--hero-a)); color: #fff;
    font: 700 1rem var(--font-display); }
  .body { display: grid; gap: .5rem; min-width: 0; }
  .title { display: grid; }
  .title strong { font: 600 1.18rem/1.25 var(--font-display); }
  .where { color: var(--soft); font-size: .92rem; }
  .points { list-style: none; margin: 0; padding: 0; display: grid; gap: .3rem; }
  .points li { display: flex; gap: .45rem; align-items: flex-start; }
  .why-better { margin: 0 1.2rem .9rem; padding: .9rem 1rem; border-radius: 14px; background: var(--ok-bg); }
  .why-better h4 { margin: 0 0 .4rem; font: 600 1rem var(--font-display); color: var(--ok); }
  .why-better ul { list-style: none; margin: 0; padding: 0; display: grid; gap: .45rem; }
  .why-better li { display: grid; }
  .why-better span { color: var(--ink); font-size: .95rem; }
  .points :global(svg) { width: 19px; height: 19px; flex: 0 0 auto; margin-top: 2px; color: var(--ok); }
  .status { justify-self: start; }
  .side { display: grid; justify-items: end; gap: .6rem; }
  .km { font: 700 1.15rem var(--font-display); white-space: nowrap; }
  .km small { font-weight: 500; color: var(--soft); }
  .more { display: inline-flex; align-items: center; gap: .15rem; color: var(--accent); font-weight: 600; font-size: .9rem; text-decoration: underline; text-underline-offset: 4px; white-space: nowrap; }
  .more :global(svg) { width: 16px; height: 16px; transition: transform .25s var(--ease); }
  .open .more :global(svg) { transform: rotate(90deg); }
  .drawer { display: grid; grid-template-rows: 0fr; transition: grid-template-rows .35s var(--ease); }
  .drawer > div { overflow: hidden; }
  .open .drawer { grid-template-rows: 1fr; }
  .facts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .5rem; padding: 0 1.2rem; }
  .facts div { background: var(--panel-2); border-radius: 14px; padding: .7rem .8rem; }
  .facts b { display: block; font: 700 1.15rem var(--font-display); }
  .facts span { color: var(--soft); font-size: .82rem; line-height: 1.3; display: block; }
  .why { margin: .9rem 1.2rem 0; }
  .note { margin: .5rem 1.2rem 1.2rem; font-size: .85rem; color: var(--soft); }
  @media (max-width: 480px) {
    .head { grid-template-columns: auto minmax(0, 1fr); }
    .side { grid-column: 2; justify-items: start; grid-auto-flow: column; justify-content: space-between; align-items: center; }
    .facts { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
  }
</style>
