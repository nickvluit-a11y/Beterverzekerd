<script>
  import { PROC_ICONS, ICON } from "./icons.js";
  import { cleanPostcode } from "./util.js";

  let { meta, where, proc, polisId, onsearch } = $props();

  let pc = $state(where.example ? "" : where.pc);
  let chosenProc = $state(proc);
  let chosenPolis = $state(polisId);
  let error = $state("");
  let busy = $state(false);
  let pickerOpen = $state(false);
  let filter = $state("");

  // follow changes made elsewhere (address bar, choosing a policy further down)
  $effect(() => { if (!where.example) pc = where.pc; });
  $effect(() => { chosenPolis = polisId; });
  $effect(() => { chosenProc = proc; });

  const current = $derived(meta.procedures.find((p) => p.id === chosenProc) || meta.procedures[0]);
  const shown = $derived(
    meta.procedures.filter((p) => (p.name + " " + p.hint).toLowerCase().includes(filter.trim().toLowerCase()))
  );
  // policies grouped by brand for the select; closed collectives last
  const groups = $derived.by(() => {
    const byLabel = new Map();
    for (const p of meta.policies) {
      if (!byLabel.has(p.label)) byLabel.set(p.label, []);
      byLabel.get(p.label).push(p);
    }
    return [...byLabel.entries()].sort((a, b) => a[0].localeCompare(b[0], "nl"));
  });

  async function submit(e) {
    e.preventDefault();
    error = "";
    const code = pc.trim() ? cleanPostcode(pc) : where.pc;
    if (!code) {
      error = "Vul een Nederlandse postcode in, bijvoorbeeld 3584 CX.";
      return;
    }
    busy = true;
    error = await onsearch({ pc: code, proc: chosenProc, polis: chosenPolis });
    busy = false;
  }

  function choose(id) {
    chosenProc = id;
    pickerOpen = false;
    filter = "";
  }
</script>

<section class="hero">
  <svg class="cross" viewBox="0 0 100 100" aria-hidden="true">
    <defs><linearGradient id="cg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9FFFF3" /><stop offset=".55" stop-color="#04E1CB" /><stop offset="1" stop-color="#0A8F9E" /></linearGradient></defs>
    <path d="M38 8h24a6 6 0 016 6v18h18a6 6 0 016 6v24a6 6 0 01-6 6H68v18a6 6 0 01-6 6H38a6 6 0 01-6-6V68H14a6 6 0 01-6-6V38a6 6 0 016-6h18V14a6 6 0 016-6z" fill="url(#cg)" />
    <path d="M40 14h10v6H40z" fill="#fff" opacity=".7" />
  </svg>

  <h1>Welk ziekenhuis bij jou in de buurt is <em>aantoonbaar beter</em>?</h1>
  <p class="sub">En kun je daar terecht met jouw zorgverzekering? Vergelijk op gemeten kwaliteit, niet alleen op prijs.</p>

  <form class="form" onsubmit={submit}>
    <div class="field pc">
      <label for="postcode">Jouw postcode</label>
      <input id="postcode" name="postcode" inputmode="text" autocomplete="postal-code" placeholder="bijv. 3584 CX" bind:value={pc} maxlength="7" />
    </div>

    <div class="field proc">
      <span class="label" id="proc-label">Welke operatie?</span>
      <div class="picker">
        <button type="button" class="picker-btn" aria-haspopup="listbox" aria-expanded={pickerOpen} aria-labelledby="proc-label" onclick={() => (pickerOpen = !pickerOpen)}>
          <span class="picon">{@html PROC_ICONS[current.id] || ""}</span>
          <span class="ptext"><strong>{current.name}</strong><small>{current.hint}</small></span>
          <span class="caret">{@html ICON.down}</span>
        </button>
        {#if pickerOpen}
          <div class="menu">
            {#if meta.procedures.length > 5}
              <div class="menu-search">{@html ICON.search}<input placeholder="Zoek een operatie" bind:value={filter} aria-label="Zoek een operatie" /></div>
            {/if}
            <ul role="listbox" aria-labelledby="proc-label">
              {#each shown as p (p.id)}
                <li role="option" aria-selected={p.id === chosenProc}>
                  <button type="button" onclick={() => choose(p.id)}>
                    <span class="picon">{@html PROC_ICONS[p.id] || ""}</span>
                    <span class="ptext"><strong>{p.name}</strong><small>{p.hint}</small></span>
                    {#if p.id === chosenProc}<span class="tick">{@html ICON.check}</span>{/if}
                  </button>
                </li>
              {:else}
                <li class="none">Geen operatie gevonden</li>
              {/each}
            </ul>
          </div>
        {/if}
      </div>
    </div>

    <div class="field polis">
      <label for="polis">Jouw zorgverzekering <span class="opt">(mag leeg)</span></label>
      <div class="select">
        <select id="polis" bind:value={chosenPolis}>
          <option value="">Weet ik niet / vergelijk alle</option>
          {#each groups as [label, list]}
            <optgroup label={label}>
              {#each list as p (p.id)}<option value={p.id}>{p.name}</option>{/each}
            </optgroup>
          {/each}
        </select>
        <span class="caret">{@html ICON.down}</span>
      </div>
    </div>

    <button type="submit" class="go" disabled={busy}>{busy ? "Zoeken…" : "Zoek ziekenhuizen"} {@html ICON.chevron}</button>
  </form>
  {#if error}<p class="err" role="alert">{error}</p>{/if}
  <p class="privacy">We bewaren je postcode niet.</p>
</section>

<style>
  .hero { position: relative; border-radius: var(--radius-lg); color: #fff; overflow: visible;
    background: linear-gradient(115deg, var(--hero-a) 0%, var(--hero-a) 30%, var(--hero-b) 100%);
    padding: clamp(2rem, 6vw, 4.5rem) clamp(1.1rem, 4.5vw, 3.5rem) clamp(1.5rem, 4vw, 2.5rem);
    box-shadow: 0 26px 26px -10px rgba(6,106,254,.3), 0 50px 64px -20px rgba(6,106,254,.2); display: grid; gap: 1.25rem; }
  h1 { font-size: clamp(2.2rem, 6vw, 4.6rem); line-height: 1.06; letter-spacing: -.03em; max-width: 15ch; position: relative; }
  em { font-style: normal; color: var(--hero-accent); }
  .sub { margin: 0; max-width: 52ch; font-size: clamp(1.05rem, 2vw, 1.25rem); color: rgba(255,255,255,.88); position: relative; }
  .cross { position: absolute; right: clamp(8px, 4vw, 56px); top: clamp(16px, 4vw, 48px); width: clamp(64px, 10vw, 124px); height: auto;
    filter: drop-shadow(0 18px 24px rgba(0,0,0,.25)); animation: float 6s ease-in-out infinite; pointer-events: none; }
  @keyframes float { 0%, 100% { transform: translateY(0) rotate(-8deg) } 50% { transform: translateY(-14px) rotate(4deg) } }

  .form { display: grid; grid-template-columns: minmax(0, .8fr) minmax(0, 1.3fr) minmax(0, 1.3fr) auto; gap: .9rem; align-items: end; margin-top: .75rem; position: relative; z-index: 2; }
  .field { display: grid; gap: .4rem; min-width: 0; }
  .field label, .field .label { font-weight: 600; font-size: .92rem; color: rgba(255,255,255,.92); }
  .opt { font-weight: 400; opacity: .75; }
  input, .picker-btn, select { width: 100%; height: 64px; border-radius: 18px; border: 1.5px solid rgba(255,255,255,.45); background: rgba(255,255,255,.14);
    color: #fff; padding: 0 1rem; backdrop-filter: blur(8px); transition: background .15s, border-color .15s, box-shadow .15s; }
  input::placeholder { color: rgba(255,255,255,.7); }
  input { font: 600 1.15rem var(--font-display); letter-spacing: .02em; }
  input:hover, .picker-btn:hover, select:hover { background: rgba(255,255,255,.22); border-color: #fff; }
  input:focus, select:focus { outline: none; background: #fff; color: var(--ink); box-shadow: 0 0 0 4px rgba(4,225,203,.5); }
  input:focus::placeholder { color: #7A8AA5; }
  .picker { position: relative; }
  .picker-btn { display: grid; grid-template-columns: 44px minmax(0, 1fr) 22px; align-items: center; gap: .6rem; text-align: left; padding: 0 .9rem 0 .6rem; }
  .picon { width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center; background: rgba(255,255,255,.95); color: var(--hero-a); }
  .picon :global(svg) { width: 36px; height: 36px; stroke-width: 3; }
  .ptext { display: grid; line-height: 1.2; min-width: 0; }
  .ptext strong { font-family: var(--font-display); font-weight: 600; font-size: 1.05rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .ptext small { opacity: .78; font-size: .82rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .caret :global(svg) { width: 22px; height: 22px; }
  .picker-btn[aria-expanded="true"] .caret { transform: rotate(180deg); }
  .menu { position: absolute; left: 0; right: 0; top: calc(100% + 8px); background: var(--panel); color: var(--ink); border-radius: 20px; box-shadow: 0 24px 48px -12px rgba(2,15,46,.45);
    padding: .5rem; z-index: 50; animation: rise .2s var(--ease); max-height: 360px; overflow: auto; }
  .menu ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 2px; }
  .menu li button { width: 100%; border: 0; background: transparent; display: grid; grid-template-columns: 44px minmax(0, 1fr) 22px; gap: .6rem; align-items: center;
    text-align: left; padding: .45rem .5rem; border-radius: 14px; }
  .menu li button:hover, .menu li[aria-selected="true"] button { background: var(--accent-soft); }
  .menu .picon { background: var(--accent-soft); color: var(--accent); }
  .menu li[aria-selected="true"] .picon { background: var(--accent); color: var(--accent-ink); }
  .tick :global(svg) { width: 20px; height: 20px; color: var(--accent); }
  .menu-search { display: flex; align-items: center; gap: .5rem; padding: .25rem .5rem .5rem; }
  .menu-search :global(svg) { width: 20px; height: 20px; color: var(--soft); }
  .menu-search input { height: 44px; background: var(--panel-2); color: var(--ink); border: 1px solid var(--line); font: 500 1rem var(--font-body); backdrop-filter: none; }
  .none { padding: .75rem; color: var(--soft); }
  .select { position: relative; }
  select { appearance: none; padding-right: 2.6rem; font-weight: 600; text-overflow: ellipsis; }
  select option, select optgroup { color: #08285C; background: #fff; }
  .select .caret { position: absolute; right: .9rem; top: 50%; transform: translateY(-50%); pointer-events: none; }
  .go { height: 64px; border: 0; border-radius: 999px; padding: 0 1.6rem; background: #fff; color: #08285C; font: 600 1.05rem var(--font-display);
    display: inline-flex; align-items: center; gap: .4rem; white-space: nowrap; box-shadow: 0 10px 24px -8px rgba(0,0,0,.35); transition: transform .2s var(--ease), box-shadow .2s, background .15s; }
  .go :global(svg) { width: 20px; height: 20px; transition: transform .2s var(--ease); }
  .go:hover { transform: translateY(-2px); background: #F1EDFF; }
  .go:hover :global(svg) { transform: translateX(3px); }
  .go:disabled { opacity: .7; }
  .err { margin: 0; background: #fff; color: #8C1D1D; border-radius: 14px; padding: .6rem 1rem; font-weight: 600; justify-self: start; }
  .privacy { margin: 0; font-size: .85rem; color: rgba(255,255,255,.75); }

  @media (max-width: 1000px) {
    .form { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
    .go { justify-content: center; }
  }
  @media (max-width: 560px) {
    /* on a phone the hero fills the first screen: a lighter blue and less padding keep it airy */
    .hero { background: linear-gradient(160deg, #1D4FE0 0%, #3B82FF 100%); padding: 1.75rem 1.1rem 1.4rem; gap: 1rem; }
    .form { grid-template-columns: minmax(0, 1fr); gap: .75rem; }
    input, .picker-btn, select, .go { height: 56px; }
    .cross { width: 56px; top: 14px; right: 10px; }
    h1 { padding-right: 48px; }
  }
</style>
