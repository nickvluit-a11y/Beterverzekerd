export function km(lat1, lon1, lat2, lon2) {
  const r = 6371, rad = (d) => (d * Math.PI) / 180;
  const a = Math.sin(rad(lat2 - lat1) / 2) ** 2 + Math.cos(rad(lat1)) * Math.cos(rad(lat2)) * Math.sin(rad(lon2 - lon1) / 2) ** 2;
  return 2 * r * Math.asin(Math.sqrt(a));
}

export const eur = (v) =>
  v == null ? "Premie onbekend" : new Intl.NumberFormat("nl-NL", { style: "currency", currency: "EUR" }).format(v);

export const kmText = (v) => (v < 10 ? v.toLocaleString("nl-NL", { maximumFractionDigits: 1 }) : Math.round(v).toString());

export const POLICY_TYPE = {
  natura: { name: "Naturapolis", explain: "Betaalt helemaal bij ziekenhuizen met een contract. Zonder contract krijg je een deel terug." },
  combinatie: { name: "Vrije keuze", explain: "Betaalt bijna altijd helemaal, ook zonder contract. Duurder per maand." },
  budget: { name: "Budgetpolis", explain: "Goedkoopst, maar je kunt bij minder ziekenhuizen terecht zonder bij te betalen." },
};

export const PAY_TEXT = { ok: "Betaald", warn: "Misschien bijbetalen", unknown: "Nog onbekend" };

export function placeText(h) {
  return h.place || h.kind || "";
}

export function hospitalLabel(h) {
  return h.place ? `${h.name} (${h.place})` : h.name;
}

export function joinNames(names) {
  if (names.length <= 1) return names[0] || "";
  return names.slice(0, -1).join(", ") + " en " + names[names.length - 1];
}

export function cleanPostcode(text) {
  const m = /^\s*(\d{4})\s*([a-zA-Z]{2})?\s*$/.exec(text || "");
  return m ? m[1] + (m[2] ? " " + m[2].toUpperCase() : "") : null;
}
