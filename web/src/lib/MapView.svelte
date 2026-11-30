<script>
  import { onMount, onDestroy } from "svelte";
  import L from "leaflet";
  import { hospitalLabel, kmText } from "./util.js";

  let { center, radius, better, others, hotKey, onpick, onhot } = $props();

  let el;
  let map;
  let layer;
  const markers = new Map();

  // Kadaster's own background map (BRT Achtergrondkaart, grey), the government source for Dutch maps
  const TILES = "https://service.pdok.nl/brt/achtergrondkaart/wmts/v2_0/grijs/EPSG:3857/{z}/{x}/{y}.png";

  onMount(() => {
    map = L.map(el, { zoomControl: true, scrollWheelZoom: false, attributionControl: true });
    L.tileLayer(TILES, { maxZoom: 19, minZoom: 6, attribution: "Kaart: Kadaster / PDOK" }).addTo(map);
    map.attributionControl.setPrefix(false);
    layer = L.layerGroup().addTo(map);
    draw();
  });
  onDestroy(() => map?.remove());

  function draw() {
    if (!map) return;
    layer.clearLayers();
    markers.clear();
    const c = [center.lat, center.lon];
    map.fitBounds(L.latLng(c).toBounds(radius * 2000), { padding: [12, 12] });
    L.circle(c, { radius: radius * 1000, color: "#066AFE", weight: 1.5, opacity: .5, fillColor: "#066AFE", fillOpacity: .05, interactive: false }).addTo(layer);
    for (const h of others) {
      const m = L.marker([h.lat, h.lon], { icon: L.divIcon({ className: "", html: '<div class="bv-dot"></div>', iconSize: [12, 12] }), keyboard: false })
        .bindTooltip(`${hospitalLabel(h)} · ${kmText(h.dist)} km`, { className: "bv-tip", direction: "top", offset: [0, -6] })
        .addTo(layer);
      markers.set(h.key, m);
    }
    for (const h of better) {
      const m = L.marker([h.lat, h.lon], {
        icon: L.divIcon({ className: "", html: `<div class="bv-marker">${h.n}</div>`, iconSize: [34, 34] }),
        zIndexOffset: 1000, title: `${h.n}. ${hospitalLabel(h)}`, alt: `${h.n}. ${hospitalLabel(h)}`,
      })
        .bindTooltip(`${h.n}. ${hospitalLabel(h)} · ${kmText(h.dist)} km`, { className: "bv-tip", direction: "top", offset: [0, -18] })
        .on("click", () => onpick(h.key))
        .on("mouseover", () => onhot(h.key))
        .on("mouseout", () => onhot(null))
        .addTo(layer);
      markers.set(h.key, m);
    }
    L.marker(c, { icon: L.divIcon({ className: "", html: '<div class="bv-you"><span></span></div>', iconSize: [44, 44] }), interactive: false, zIndexOffset: 2000 }).addTo(layer);
  }

  $effect(() => {
    // redraw when the search changes
    center; radius; better; others;
    draw();
  });

  $effect(() => {
    for (const [key, m] of markers) {
      const node = m.getElement()?.firstElementChild;
      node?.classList.toggle("hot", key === hotKey);
    }
  });
</script>

<div class="map-box">
  <div class="map" bind:this={el} role="region" aria-label="Kaart met ziekenhuizen rond {center.pc}"></div>
  <div class="legend">
    <span><i class="b"></i>Aantoonbaar beter (klik voor details)</span>
    <span><i class="o"></i>Geen duidelijk verschil of nog geen metingen</span>
  </div>
</div>

<style>
  .map-box { background: var(--panel); border-radius: var(--radius-lg); padding: .6rem; box-shadow: var(--lift); }
  .map { height: clamp(320px, 62vh, 560px); border-radius: calc(var(--radius-lg) - 8px); overflow: hidden; z-index: 0; }
  @media (max-width: 860px) { .map { height: 320px; } }
  .legend { display: flex; gap: 1rem; flex-wrap: wrap; font-size: .85rem; color: var(--soft); padding: .6rem .5rem .2rem; }
  .legend i { display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: .4rem; vertical-align: -1px; }
  .legend .b { background: linear-gradient(135deg, var(--hero-b), var(--hero-a)); }
  .legend .o { background: #8A97AD; }
</style>
