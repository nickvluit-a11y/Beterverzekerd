// Hand-drawn line icons (24-48 px). Procedure icons are anatomical: what the operation replaces.
const svg = (body, vb = 48) =>
  `<svg viewBox="0 0 ${vb} ${vb}" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;

// Procedure icons: one body pictogram, with the joint that is replaced ringed; staar is an eye.
const body =
  '<circle cx="24" cy="6.5" r="3.5"/><path d="M17 14h14"/><path d="M17 14l-2.5 8"/><path d="M31 14l2.5 8"/>' +
  '<path d="M24 11v11"/><path d="M19.5 22h9"/><path d="M20 22l-1.5 10L17 43"/><path d="M28 22l1.5 10L31 43"/>';
const ring = (x, y) => `<circle cx="${x}" cy="${y}" r="5.2" fill="currentColor" fill-opacity=".22" stroke-width="2.4"/>`;

export const PROC_ICONS = {
  heup: svg(body + ring(20, 22.5)),
  knie: svg(body + ring(18.6, 32)),
  // eye with a cloudy lens (cataract) and a highlight
  staar: svg(
    '<path d="M4 24s7-11 20-11 20 11 20 11-7 11-20 11S4 24 4 24z"/><circle cx="24" cy="24" r="6.5" fill="currentColor" fill-opacity=".22"/>' +
      '<path d="M21 21.5a4 4 0 0 1 4-1.5" stroke-width="2"/>'
  ),
};

export const ICON = {
  check: svg('<path d="M5 12.5l4.5 4.5L19 7.5"/>', 24),
  alert: svg('<path d="M12 4l9 16H3z"/><path d="M12 10v4"/><path d="M12 17.2v.1"/>', 24),
  question: svg('<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.5v.4"/><path d="M12 16.8v.1"/>', 24),
  chevron: svg('<path d="M9 6l6 6-6 6"/>', 24),
  down: svg('<path d="M6 9l6 6 6-6"/>', 24),
  pin: svg('<path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>', 24),
  clock: svg('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>', 24),
  search: svg('<circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.2-4.2"/>', 24),
  external: svg('<path d="M14 5h5v5"/><path d="M19 5l-8 8"/><path d="M17 14v5H5V7h5"/>', 24),
  shield: svg('<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/><path d="M9 12l2 2 4-4"/>', 24),
};
