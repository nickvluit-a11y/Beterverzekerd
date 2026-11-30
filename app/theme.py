"""Polder & Papier — Dutch Editorial Healthcare Design System for Beterverzekerd.

Provides WCAG 2.2 AA+/AAA verified color tokens, Streamlit 1.67.0 React Aria (data-rac) and
stMarkdownContainer typography overrides, monochrome inline SVG icons, favicon SVG data URI,
and compact_html() to prevent CommonMark <pre><code> blocks inside st.markdown().
"""

from __future__ import annotations

import re
import urllib.parse

import streamlit as st

# Clean architectural monogram + medical cross mark (zero emoji in browser tab)
_RAW_FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" rx="14" fill="#0E5A53"/>'
    '<path d="M27 16h10v11h11v10H37v11H27V37H16V27h11V16z" fill="#FAF8F4"/>'
    "</svg>"
)
PAGE_ICON_SVG = "data:image/svg+xml;utf8," + urllib.parse.quote(_RAW_FAVICON_SVG)

# Programmatically auditable foreground/background token pairs (all >= 6.5:1 AA+/AAA)
WCAG_TOKEN_PAIRS: dict[str, tuple[str, str]] = {
    "ink_on_canvas": ("#142321", "#FAF8F4"),
    "ink_on_surface": ("#142321", "#FFFFFF"),
    "secondary_on_canvas": ("#3D4F4C", "#FAF8F4"),
    "secondary_on_surface": ("#3D4F4C", "#FFFFFF"),
    "muted_on_canvas": ("#465754", "#FAF8F4"),
    "muted_on_surface": ("#465754", "#FFFFFF"),
    "muted_on_subtle": ("#465754", "#F3EFE7"),
    "cta_on_brand": ("#FFFFFF", "#0E5A53"),
    "cta_on_brand_hover": ("#FFFFFF", "#09423D"),
    "brand_link_on_surface": ("#0E5A53", "#FFFFFF"),
    "brand_link_on_subtle": ("#0E5A53", "#F3EFE7"),
    "verdict_banner": ("#124540", "#E9F3F1"),
    "badge_good": ("#115433", "#E6F4EC"),
    "badge_avg": ("#384846", "#EEF0EC"),
    "badge_warn": ("#784208", "#FEF4E2"),
    "badge_bad": ("#8C1D1D", "#FCEBEB"),
    "badge_none": ("#465452", "#F4F3EF"),
    "callout_caution": ("#6E3B0E", "#FDF6EC"),
}

# Synchronized RGB palette for PyDeck ScatterplotLayer pins and HTML legend dots
MAP_COLORS: dict[str, list[int]] = {
    "boven_gemiddeld": [17, 107, 63],
    "gemiddeld": [88, 104, 101],
    "niet_beter": [88, 104, 101],
    "gemengd": [194, 116, 14],
    "onder_gemiddeld": [176, 38, 38],
    "geen_data": [140, 150, 147],
    "you": [14, 90, 83],
}

# Crisp 16x16 monochrome inline SVGs (aria-hidden; paired with explicit Dutch text)
ICONS: dict[str, str] = {
    "shield": (
        '<svg class="bv-ico" viewBox="0 0 16 16" fill="none" aria-hidden="true" focusable="false">'
        '<path d="M8 1.5L2.5 3.8v3.9c0 3.4 2.3 6.3 5.5 7.1 3.2-.8 5.5-3.7 5.5-7.1V3.8L8 1.5z" '
        'stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>'
        '<path d="M5.6 8.1l1.6 1.6 3.3-3.4" stroke="currentColor" stroke-width="1.5" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    ),
    "check": (
        '<svg class="bv-ico" viewBox="0 0 16 16" fill="none" aria-hidden="true" focusable="false">'
        '<circle cx="8" cy="8" r="6.25" stroke="currentColor" stroke-width="1.5"/>'
        '<path d="M5.3 8.2l1.8 1.8 3.6-3.8" stroke="currentColor" stroke-width="1.6" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    ),
    "minus": (
        '<svg class="bv-ico" viewBox="0 0 16 16" fill="none" aria-hidden="true" focusable="false">'
        '<circle cx="8" cy="8" r="6.25" stroke="currentColor" stroke-width="1.4"/>'
        '<path d="M5.2 8h5.6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>'
    ),
    "alert": (
        '<svg class="bv-ico" viewBox="0 0 16 16" fill="none" aria-hidden="true" focusable="false">'
        '<path d="M8 2.2L1.8 13.2h12.4L8 2.2z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>'
        '<path d="M8 6.3v3.3M8 11.5h.01" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>'
    ),
    "clock": (
        '<svg class="bv-ico" viewBox="0 0 16 16" fill="none" aria-hidden="true" focusable="false">'
        '<circle cx="8" cy="8" r="6.25" stroke="currentColor" stroke-width="1.45"/>'
        '<path d="M8 4.6v3.6l2.4 1.5" stroke="currentColor" stroke-width="1.45" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    ),
    "trend": (
        '<svg class="bv-ico" viewBox="0 0 16 16" fill="none" aria-hidden="true" focusable="false">'
        '<path d="M2.2 11.2l3.6-3.6 2.5 2.4 5.2-5.2" stroke="currentColor" stroke-width="1.55" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M10.3 4.8h3.2V8" stroke="currentColor" stroke-width="1.55" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    ),
    "external": (
        '<svg class="bv-ico-xs" viewBox="0 0 12 12" fill="none" aria-hidden="true" focusable="false">'
        '<path d="M4.2 2.5h5.3v5.3M9.2 2.8L3 9" stroke="currentColor" stroke-width="1.4" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    ),
    "chevron": (
        '<svg class="bv-chevron-svg" viewBox="0 0 16 16" fill="none" aria-hidden="true" focusable="false">'
        '<path d="M4.5 6.2L8 9.8l3.5-3.6" stroke="currentColor" stroke-width="1.6" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    ),
    "info": (
        '<svg class="bv-ico" viewBox="0 0 16 16" fill="none" aria-hidden="true" focusable="false">'
        '<circle cx="8" cy="8" r="6.25" stroke="currentColor" stroke-width="1.45"/>'
        '<path d="M8 7.2v3.8M8 5h.01" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>'
    ),
}


def compact_html(raw: str) -> str:
    """Collapse newlines and indentation so CommonMark never terminates raw HTML blocks
    or wraps indented tags into <pre><code> blocks inside st.markdown()."""
    if not raw:
        return ""
    return re.sub(r"\n\s*", " ", raw).strip()


POLDER_PAPIER_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,500;0,6..72,600;1,6..72,500&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
  color-scheme: light !important;
  --bv-canvas: #FAF8F4;
  --bv-surface: #FFFFFF;
  --bv-surface-subtle: #F3EFE7;
  --bv-border: #DDD8CE;
  --bv-border-strong: #C6BFB2;
  --bv-border-subtle: #EAE6DD;
  --bv-ink: #142321;
  --bv-ink-secondary: #3D4F4C;
  --bv-ink-muted: #465754;
  --bv-brand: #0E5A53;
  --bv-brand-hover: #09423D;
  --bv-brand-soft: #E9F3F1;
  --bv-brand-ink: #124540;
  --bv-brand-border: #BDD8D4;
  --bv-good-bg: #E6F4EC;
  --bv-good-fg: #115433;
  --bv-good-bd: #B7DFC7;
  --bv-avg-bg: #EEF0EC;
  --bv-avg-fg: #384846;
  --bv-avg-bd: #D5DAD4;
  --bv-warn-bg: #FEF4E2;
  --bv-warn-fg: #784208;
  --bv-warn-bd: #F0D5A3;
  --bv-bad-bg: #FCEBEB;
  --bv-bad-fg: #8C1D1D;
  --bv-bad-bd: #EEBDBD;
  --bv-none-bg: #F4F3EF;
  --bv-none-fg: #465452;
  --bv-none-bd: #C7CCC6;
  --bv-caution-bg: #FDF6EC;
  --bv-caution-fg: #6E3B0E;
  --bv-caution-bd: #E8D2B5;
  --bv-font-serif: 'Newsreader', 'Source Serif 4', Georgia, serif;
  --bv-font-sans: 'Plus Jakarta Sans', 'Source Sans 3', system-ui, -apple-system, sans-serif;
  --bv-radius-sm: 6px;
  --bv-radius-md: 8px;
  --bv-radius-lg: 12px;
  --bv-shadow-card: 0 1px 2px rgba(20, 35, 33, 0.04), 0 3px 10px rgba(20, 35, 33, 0.025);
  --bv-shadow-console: 0 2px 6px rgba(20, 35, 33, 0.05), 0 10px 28px rgba(20, 35, 33, 0.04);
  --bv-shadow-hover: 0 4px 14px rgba(20, 35, 33, 0.07);
}

/* Global canvas & color-scheme lock (prevents dark-OS inversion) */
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], [data-testid="stMain"] {
  background-color: var(--bv-canvas) !important;
  color: var(--bv-ink) !important;
  font-family: var(--bv-font-sans) !important;
  color-scheme: light !important;
}

[data-testid="stHeader"] {
  background: transparent !important;
}

[data-testid="stMainBlockContainer"] {
  max-width: 1060px !important;
  margin: 0 auto !important;
  padding-top: 1.5rem !important;
  padding-left: 1.5rem !important;
  padding-right: 1.5rem !important;
  padding-bottom: 4rem !important;
}

/* Defeat Streamlit 1.67.0 "Source Sans" overrides across Markdown & native widgets */
[data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stMarkdownContainer"] div,
[data-testid="stMarkdownContainer"] span,
[data-testid="stMarkdownContainer"] summary,
[data-testid="stMarkdownContainer"] a,
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p,
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p,
[data-testid="stTextInputField"],
[data-testid="stSelectbox"] input[role="combobox"],
[data-testid="stSelectbox"] div[role="group"],
[data-testid="stSelectboxVirtualDropdown"],
[role="listbox"],
[role="option"],
[data-testid="stFormSubmitButton"] button,
[data-testid="stFormSubmitButton"] button p,
[data-testid="stButton"] button,
[data-testid="stButton"] button p,
[data-testid="stButtonGroup"] button,
[data-testid="stButtonGroup"] button p,
[data-testid="stAlertContainer"],
[data-testid="stAlertContainer"] p {
  font-family: var(--bv-font-sans) !important;
}

/* Editorial Serif display hierarchy (placed after sans reset with higher specificity) */
[data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h3,
[data-testid="stMarkdownContainer"] h4,
[data-testid="stMarkdownContainer"] .bv-hero-title,
[data-testid="stMarkdownContainer"] .bv-hero-title span,
[data-testid="stMarkdownContainer"] .bv-section-title,
[data-testid="stMarkdownContainer"] .bv-section-title span,
[data-testid="stMarkdownContainer"] .bv-card-title,
[data-testid="stMarkdownContainer"] .bv-card-title span,
[data-testid="stMarkdownContainer"] .bv-policy-title,
[data-testid="stMarkdownContainer"] .bv-policy-title span,
[data-testid="stMarkdownContainer"] .bv-colophon-title,
[data-testid="stMarkdownContainer"] .bv-colophon-title span {
  font-family: var(--bv-font-serif) !important;
  color: var(--bv-ink) !important;
}

/* Caption legibility floor (>= 14px) */
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {
  font-size: 0.875rem !important;
  line-height: 1.5 !important;
  color: var(--bv-ink-muted) !important;
}

/* Tabular numeric precision */
.bv-num, .bv-distance, .bv-price, .bv-wait, .bv-meta, .bv-fact-row, .bv-policy-price {
  font-variant-numeric: tabular-nums lining-nums;
}

/* Inline SVG sizing */
.bv-ico {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
  display: inline-block;
  vertical-align: -3px;
}
.bv-ico-xs {
  width: 12px;
  height: 12px;
  flex-shrink: 0;
  display: inline-block;
  vertical-align: -1px;
  margin-left: 3px;
}
.bv-chevron-svg {
  width: 17px;
  height: 17px;
  flex-shrink: 0;
  transition: transform 160ms ease;
  color: var(--bv-brand);
}

/* Component 1: Editorial Masthead */
.bv-masthead {
  margin-bottom: 1.15rem;
}
.bv-eyebrow {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 6px 16px;
  padding-bottom: 10px;
  margin-bottom: 14px;
  border-bottom: 1px solid var(--bv-border);
  font-size: 0.875rem;
  font-weight: 600;
  letter-spacing: 0.02em;
  color: var(--bv-ink-muted);
}
.bv-eyebrow-brand {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  color: var(--bv-brand);
  font-weight: 700;
  letter-spacing: 0.03em;
  text-transform: uppercase;
}
.bv-eyebrow-trust {
  color: var(--bv-ink-muted);
  font-weight: 500;
}
.bv-hero-title {
  font-size: 2.3rem !important;
  font-weight: 600 !important;
  line-height: 1.16 !important;
  letter-spacing: -0.02em !important;
  margin: 0 0 0.55rem 0 !important;
  max-width: 26ch;
}
.bv-hero-lead {
  font-size: 1.08rem !important;
  line-height: 1.55 !important;
  color: var(--bv-ink-secondary) !important;
  margin: 0 !important;
  max-width: 66ch;
}

/* Unified Search Console ([data-testid="stForm"]) & React Aria (data-rac) controls */
[data-testid="stForm"] {
  background: var(--bv-surface) !important;
  border: 1px solid var(--bv-border) !important;
  border-radius: var(--bv-radius-lg) !important;
  padding: 20px 22px 18px 22px !important;
  box-shadow: var(--bv-shadow-console) !important;
  margin-top: 0.35rem !important;
  margin-bottom: 0.35rem !important;
}

[data-testid="stWidgetLabel"] p {
  font-size: 0.94rem !important;
  font-weight: 600 !important;
  line-height: 1.35 !important;
  color: var(--bv-ink) !important;
  margin-bottom: 4px !important;
}

[data-testid="stTextInputRootElement"],
[data-testid="stSelectbox"] .react-aria-ComboBox > div[role="group"] {
  background-color: var(--bv-surface) !important;
  border: 1px solid var(--bv-border-strong) !important;
  border-radius: var(--bv-radius-md) !important;
  min-height: 46px !important;
  color: var(--bv-ink) !important;
  transition: border-color 140ms ease, box-shadow 140ms ease !important;
}

[data-testid="stTextInputRootElement"]:hover,
[data-testid="stSelectbox"] .react-aria-ComboBox > div[role="group"]:hover {
  border-color: #9E9687 !important;
}

[data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stSelectbox"] .react-aria-ComboBox > div[role="group"]:focus-within {
  border-color: var(--bv-brand) !important;
  box-shadow: 0 0 0 3px rgba(14, 90, 83, 0.18) !important;
}

[data-testid="stTextInputField"],
[data-testid="stSelectbox"] input[role="combobox"] {
  color: var(--bv-ink) !important;
  font-size: 1rem !important;
  font-weight: 500 !important;
  min-height: 44px !important;
}

[data-testid="stFormSubmitButton"] button {
  background-color: var(--bv-brand) !important;
  border: 1px solid var(--bv-brand) !important;
  color: #FFFFFF !important;
  min-height: 46px !important;
  border-radius: var(--bv-radius-md) !important;
  font-size: 1rem !important;
  font-weight: 600 !important;
  letter-spacing: 0.005em !important;
  box-shadow: 0 1px 2px rgba(14, 90, 83, 0.18) !important;
  transition: background-color 150ms ease, border-color 150ms ease !important;
}
[data-testid="stFormSubmitButton"] button:hover {
  background-color: var(--bv-brand-hover) !important;
  border-color: var(--bv-brand-hover) !important;
  color: #FFFFFF !important;
}
[data-testid="stFormSubmitButton"] button:focus-visible {
  outline: 3px solid var(--bv-brand) !important;
  outline-offset: 2px !important;
}
[data-testid="stFormSubmitButton"] button p {
  color: #FFFFFF !important;
  font-size: 1rem !important;
  font-weight: 600 !important;
}

.bv-form-helper {
  font-size: 0.875rem;
  color: var(--bv-ink-muted);
  display: flex;
  align-items: center;
  gap: 6px;
  padding-top: 8px;
}

/* Quick-try regional postcode pills (st.pills / stButtonGroup below form) */
[data-testid="stButtonGroup"] {
  gap: 6px !important;
}
[data-testid="stButtonGroup"] button {
  background-color: var(--bv-surface) !important;
  border: 1px solid var(--bv-border) !important;
  border-radius: var(--bv-radius-md) !important;
  color: var(--bv-ink-secondary) !important;
  min-height: 38px !important;
  padding: 4px 12px !important;
  font-size: 0.875rem !important;
  font-weight: 500 !important;
  transition: border-color 140ms ease, background-color 140ms ease !important;
}
[data-testid="stButtonGroup"] button:hover {
  border-color: var(--bv-brand) !important;
  color: var(--bv-brand) !important;
  background-color: var(--bv-brand-soft) !important;
}
[data-testid="stButtonGroup"] button[aria-checked="true"],
[data-testid="stButtonGroup"] button[kind="pillsActive"] {
  background-color: var(--bv-brand-soft) !important;
  border-color: var(--bv-brand) !important;
  color: var(--bv-brand-ink) !important;
  font-weight: 600 !important;
}

/* Cold-start preview strip */
.bv-preview-strip {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  background: var(--bv-surface-subtle);
  border: 1px solid var(--bv-border);
  border-radius: var(--bv-radius-md);
  padding: 10px 14px;
  margin: 8px 0 14px 0;
  font-size: 0.9rem;
  color: var(--bv-ink-secondary);
}
.bv-preview-tag {
  display: inline-block;
  background: var(--bv-surface);
  border: 1px solid var(--bv-border-strong);
  border-radius: var(--bv-radius-sm);
  padding: 2px 8px;
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--bv-ink);
}

/* Component 2: Answer-First Compact Verdict Strip & Guidance Cards */
.bv-verdict-banner {
  background: var(--bv-brand-soft);
  border: 1px solid var(--bv-brand-border);
  border-radius: var(--bv-radius-md);
  padding: 12px 18px;
  margin: 8px 0 14px 0;
  color: var(--bv-brand-ink);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 18px;
}
.bv-verdict-lead {
  font-size: 1.02rem;
  font-weight: 600;
  line-height: 1.4;
  color: var(--bv-ink);
  margin: 0;
}
.bv-verdict-pill {
  background: var(--bv-surface);
  border: 1px solid var(--bv-brand-border);
  border-radius: var(--bv-radius-sm);
  padding: 4px 10px;
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--bv-ink);
}

.bv-lookup-box {
  background: var(--bv-surface);
  border: 1px solid var(--bv-border);
  border-radius: var(--bv-radius-lg);
  padding: 16px 20px 6px 20px;
  margin: 18px 0 10px 0;
}

.bv-guidance-card {
  background: var(--bv-caution-bg);
  border: 1px solid var(--bv-caution-bd);
  border-radius: var(--bv-radius-lg);
  padding: 18px 22px;
  margin: 14px 0 18px 0;
  color: var(--bv-caution-fg);
  font-size: 0.98rem;
  line-height: 1.55;
}
.bv-guidance-title {
  font-size: 1.06rem;
  font-weight: 700;
  color: var(--bv-caution-fg);
  margin: 0 0 6px 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Component 3: Framed PyDeck Map + Flush Legend Bar */
[data-testid="stDeckGlJsonChart"] {
  border: 1px solid var(--bv-border) !important;
  border-radius: 12px 12px 0 0 !important;
  overflow: hidden !important;
  background: #EAE6DD !important;
  margin-bottom: 0 !important;
}
div:has(> [data-testid="stDeckGlJsonChart"]) {
  margin-bottom: 0 !important;
}
.bv-map-legend {
  background: var(--bv-surface);
  border: 1px solid var(--bv-border);
  border-top: 0;
  border-radius: 0 0 12px 12px;
  padding: 10px 16px;
  margin: -1rem 0 1.4rem 0;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 18px;
  font-size: 0.875rem;
  color: var(--bv-ink-secondary);
}
.bv-legend-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  white-space: nowrap;
  font-weight: 500;
}
.bv-legend-dot {
  width: 11px;
  height: 11px;
  border-radius: 50%;
  display: inline-block;
  border: 1.5px solid #FFFFFF;
  box-shadow: 0 0 0 1px rgba(20, 35, 33, 0.22);
}

/* Section Headers */
.bv-section-header {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 6px 16px;
  margin: 1.65rem 0 0.75rem 0;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--bv-border);
}
.bv-section-title {
  font-size: 1.45rem !important;
  font-weight: 600 !important;
  line-height: 1.25 !important;
  letter-spacing: -0.015em !important;
  margin: 0 !important;
}
.bv-section-sub {
  font-size: 0.9rem;
  color: var(--bv-ink-muted);
}

/* Hospital Card (.bv-card) & Flush <details class="bv-drawer"> */
.bv-card {
  background: var(--bv-surface);
  border: 1px solid var(--bv-border);
  border-radius: var(--bv-radius-lg);
  padding: 20px 22px 0 22px;
  margin: 0 0 14px 0;
  box-shadow: var(--bv-shadow-card);
  transition: border-color 150ms ease, box-shadow 150ms ease;
  box-sizing: border-box;
  max-width: 100%;
}
.bv-card:hover {
  border-color: var(--bv-border-strong);
  box-shadow: var(--bv-shadow-hover);
}
.bv-card.bv-card-good {
  border-color: var(--bv-good-bd);
}
.bv-card.bv-card-good:hover {
  border-color: #8CC9A5;
}

.bv-card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px 16px;
  flex-wrap: wrap;
}
.bv-card-heading-group {
  min-width: 0;
  flex: 1 1 280px;
}
.bv-card-title {
  font-size: 1.24rem !important;
  font-weight: 600 !important;
  line-height: 1.3 !important;
  letter-spacing: -0.01em !important;
  margin: 0 0 4px 0 !important;
  overflow-wrap: anywhere;
}
.bv-meta {
  font-size: 0.9rem;
  color: var(--bv-ink-muted);
  line-height: 1.45;
}
.bv-card-badges {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.bv-distance {
  display: inline-flex;
  align-items: center;
  padding: 5px 10px;
  border-radius: var(--bv-radius-sm);
  background: var(--bv-surface-subtle);
  border: 1px solid var(--bv-border);
  color: var(--bv-ink);
  font-size: 0.875rem;
  font-weight: 600;
  white-space: nowrap;
}

/* Semantic Quality & Contract Status Badges (all >= 6.6:1 contrast) */
.bv-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 11px;
  border-radius: var(--bv-radius-sm);
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1.25;
  border: 1px solid transparent;
  white-space: nowrap;
}
.bv-badge.good {
  background: var(--bv-good-bg);
  color: var(--bv-good-fg);
  border-color: var(--bv-good-bd);
}
.bv-badge.avg {
  background: var(--bv-avg-bg);
  color: var(--bv-avg-fg);
  border-color: var(--bv-avg-bd);
}
.bv-badge.mixed, .bv-badge.warn {
  background: var(--bv-warn-bg);
  color: var(--bv-warn-fg);
  border-color: var(--bv-warn-bd);
}
.bv-badge.bad {
  background: var(--bv-bad-bg);
  color: var(--bv-bad-fg);
  border-color: var(--bv-bad-bd);
}
.bv-badge.none {
  background: var(--bv-none-bg);
  color: var(--bv-none-fg);
  border: 1px dashed var(--bv-none-bd);
}

/* Clinical Highlights, Waiting Time & Case-Mix Note */
.bv-points {
  list-style: none !important;
  padding: 0 !important;
  margin: 12px 0 0 0 !important;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.bv-points li {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 1.0rem;
  line-height: 1.5;
  color: var(--bv-ink);
  margin: 0 !important;
}
.bv-points li.beter .bv-ico {
  color: var(--bv-good-fg);
  margin-top: 3px;
}
.bv-points li.slechter .bv-ico {
  color: var(--bv-bad-fg);
  margin-top: 3px;
}

.bv-wait {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-top: 10px;
  font-size: 0.96rem;
  line-height: 1.48;
  color: var(--bv-ink);
}
.bv-wait .bv-ico {
  color: var(--bv-ink-secondary);
  margin-top: 3px;
}
.bv-wait-qual {
  color: var(--bv-ink-muted);
  font-size: 0.875rem;
}

/* Spelled-Out Contract Strip Inside Hospital Card */
.bv-contracts-strip {
  margin-top: 13px;
  padding-top: 12px;
  border-top: 1px solid var(--bv-border-subtle);
}
.bv-contract-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(205px, 1fr));
  gap: 8px;
}
.bv-contract-cell {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 7px 10px;
  border-radius: var(--bv-radius-sm);
  font-size: 0.875rem;
  line-height: 1.35;
  border: 1px solid var(--bv-border);
}
.bv-contract-cell.ok {
  background: var(--bv-good-bg);
  color: var(--bv-good-fg);
  border-color: var(--bv-good-bd);
}
.bv-contract-cell.soft {
  background: var(--bv-brand-soft);
  color: var(--bv-brand-ink);
  border-color: var(--bv-brand-border);
}
.bv-contract-cell.wait {
  background: var(--bv-warn-bg);
  color: var(--bv-warn-fg);
  border-color: var(--bv-warn-bd);
}
.bv-contract-cell.no {
  background: var(--bv-bad-bg);
  color: var(--bv-bad-fg);
  border-color: var(--bv-bad-bd);
}
.bv-contract-cell.unknown {
  background: var(--bv-none-bg);
  color: var(--bv-none-fg);
  border: 1px dashed var(--bv-none-bd);
}
.bv-contract-brand {
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}
.bv-contract-status {
  font-weight: 500;
}
.bv-contract-single {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 14px;
}
.bv-provenance {
  margin-top: 6px;
  font-size: 0.875rem;
  line-height: 1.48;
  color: var(--bv-ink-muted);
}
.bv-ext-link {
  color: var(--bv-brand) !important;
  font-weight: 600;
  text-decoration: underline;
  text-underline-offset: 2px;
  font-size: 0.875rem;
  white-space: nowrap;
}
.bv-ext-link:hover {
  color: var(--bv-brand-hover) !important;
}
.bv-contract-cell .bv-ext-link {
  color: inherit !important;
  font-weight: 600;
  opacity: 0.92;
}

/* Flush Integrated <details class="bv-drawer"> (Zero Streamlit Expander Seam) */
.bv-drawer {
  margin: 14px -22px 0 -22px;
  background: var(--bv-surface-subtle);
  border-top: 1px solid var(--bv-border-subtle);
  border-radius: 0 0 11px 11px;
}
.bv-drawer-summary {
  list-style: none;
  min-height: 46px;
  padding: 10px 22px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  cursor: pointer;
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--bv-brand);
  user-select: none;
  transition: background-color 140ms ease;
}
.bv-drawer-summary::-webkit-details-marker {
  display: none;
}
.bv-drawer-summary::marker {
  content: "";
}
.bv-drawer-summary:hover {
  background: #EAE5DA;
  color: var(--bv-brand-hover);
}
.bv-drawer-summary:focus-visible {
  outline: 3px solid var(--bv-brand);
  outline-offset: -3px;
  border-radius: 0 0 11px 11px;
}
.bv-drawer[open] .bv-drawer-summary {
  border-radius: 0;
}
.bv-drawer[open] .bv-chevron-svg {
  transform: rotate(180deg);
}
.bv-drawer-body {
  padding: 14px 22px 18px 22px;
  border-top: 1px solid var(--bv-border);
  background: var(--bv-surface-subtle);
  border-radius: 0 0 11px 11px;
}
.bv-fact-group {
  padding: 10px 0;
  border-bottom: 1px solid var(--bv-border);
}
.bv-fact-group:first-child {
  padding-top: 0;
}
.bv-fact-title {
  font-size: 0.94rem;
  font-weight: 700;
  color: var(--bv-ink);
  margin-bottom: 4px;
}
.bv-fact-row {
  font-size: 0.92rem;
  line-height: 1.52;
  color: var(--bv-ink-secondary);
  margin: 3px 0;
}
.bv-fact-verdict {
  font-weight: 600;
}
.bv-fact-verdict.beter {
  color: var(--bv-good-fg);
}
.bv-fact-verdict.slechter {
  color: var(--bv-bad-fg);
}
.bv-fact-verdict.avg {
  color: var(--bv-ink-muted);
}
.bv-trend-list {
  margin: 10px 0 4px 0;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.bv-trend-item {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  font-size: 0.9rem;
  font-weight: 500;
  color: var(--bv-ink);
}
.bv-trend-item .bv-ico {
  color: var(--bv-brand);
  margin-top: 2px;
}
.bv-drawer-note {
  margin: 10px 0 0 0 !important;
  font-size: 0.875rem !important;
  line-height: 1.5 !important;
  color: var(--bv-ink-muted) !important;
}

/* Component 4: Policy Switcher & Quality-First Comparison Block */
.bv-policy-section {
  background: var(--bv-surface);
  border: 1px solid var(--bv-border);
  border-radius: var(--bv-radius-lg);
  padding: 22px 24px;
  margin: 24px 0 26px 0;
  box-shadow: var(--bv-shadow-card);
}
.bv-policy-title {
  font-size: 1.4rem !important;
  font-weight: 600 !important;
  line-height: 1.25 !important;
  letter-spacing: -0.015em !important;
  margin: 0 0 6px 0 !important;
}
.bv-policy-lead {
  font-size: 0.95rem;
  color: var(--bv-ink-secondary);
  line-height: 1.5;
  margin: 0 0 14px 0;
}
.bv-policy-callout {
  background: var(--bv-brand-soft);
  border: 1px solid var(--bv-brand-border);
  border-radius: var(--bv-radius-md);
  padding: 12px 16px;
  margin: 0 0 14px 0;
  font-size: 0.95rem;
  line-height: 1.5;
  color: var(--bv-brand-ink);
}
.bv-policy-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.bv-policy-row {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(0, 1.45fr) auto;
  gap: 10px 16px;
  align-items: center;
  padding: 12px 14px;
  background: var(--bv-canvas);
  border: 1px solid var(--bv-border);
  border-radius: var(--bv-radius-md);
  box-sizing: border-box;
}
.bv-policy-row.mine {
  background: var(--bv-brand-soft);
  border-color: var(--bv-brand);
}
.bv-policy-ident {
  min-width: 0;
}
.bv-policy-name {
  font-size: 0.98rem;
  font-weight: 700;
  color: var(--bv-ink);
  line-height: 1.35;
  overflow-wrap: anywhere;
}
.bv-policy-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 10px;
  margin-top: 4px;
  font-size: 0.875rem;
  color: var(--bv-ink-muted);
}
.bv-ptype-tag {
  display: inline-block;
  padding: 1px 7px;
  border-radius: var(--bv-radius-sm);
  background: var(--bv-surface);
  border: 1px solid var(--bv-border);
  color: var(--bv-ink-secondary);
  font-size: 0.875rem;
  font-weight: 500;
}
.bv-collective-tag {
  display: inline-block;
  padding: 1px 8px;
  border-radius: var(--bv-radius-sm);
  background: var(--bv-warn-bg);
  border: 1px solid var(--bv-warn-bd);
  color: var(--bv-warn-fg);
  font-size: 0.875rem;
  font-weight: 600;
}
.bv-policy-access {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  min-width: 0;
}
.bv-access-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 9px;
  border-radius: var(--bv-radius-sm);
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1.3;
  border: 1px solid transparent;
}
.bv-access-pill.ok {
  background: var(--bv-good-bg);
  color: var(--bv-good-fg);
  border-color: var(--bv-good-bd);
}
.bv-access-pill.soft {
  background: var(--bv-brand-soft);
  color: var(--bv-brand-ink);
  border-color: var(--bv-brand-border);
}
.bv-access-pill.wait {
  background: var(--bv-warn-bg);
  color: var(--bv-warn-fg);
  border-color: var(--bv-warn-bd);
}
.bv-access-pill.no {
  background: var(--bv-bad-bg);
  color: var(--bv-bad-fg);
  border-color: var(--bv-bad-bd);
}
.bv-access-pill.unknown {
  background: var(--bv-none-bg);
  color: var(--bv-none-fg);
  border: 1px dashed var(--bv-none-bd);
}
.bv-policy-price {
  text-align: right;
  white-space: nowrap;
}
.bv-price-amount {
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--bv-ink);
}
.bv-price-unit {
  font-size: 0.875rem;
  color: var(--bv-ink-muted);
}

.bv-caveat-list {
  list-style: disc !important;
  padding-left: 1.2rem !important;
  margin: 14px 0 0 0 !important;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.bv-caveat-list li {
  font-size: 0.875rem !important;
  line-height: 1.5 !important;
  color: var(--bv-ink-muted) !important;
}

/* Harmonized Streamlit Expander (used ONLY for secondary policy list) */
[data-testid="stExpander"] {
  background: var(--bv-surface) !important;
  border: 1px solid var(--bv-border) !important;
  border-radius: var(--bv-radius-md) !important;
  overflow: hidden !important;
  margin-top: 8px !important;
}
[data-testid="stExpander"] summary {
  font-weight: 600 !important;
  font-size: 0.92rem !important;
  color: var(--bv-brand) !important;
  min-height: 44px !important;
}
[data-testid="stExpander"] summary p {
  font-weight: 600 !important;
  font-size: 0.92rem !important;
  color: var(--bv-brand) !important;
}

/* Component 5: 3-Step Patient Action Checklist & 3-Column Trust Colophon */
.bv-checklist {
  background: var(--bv-surface);
  border: 1px solid var(--bv-border);
  border-radius: var(--bv-radius-lg);
  padding: 22px 24px;
  margin: 30px 0 20px 0;
}
.bv-checklist-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-top: 12px;
}
.bv-step-item {
  padding-top: 10px;
  border-top: 2px solid var(--bv-brand-border);
}
.bv-step-num {
  font-size: 0.875rem;
  font-weight: 700;
  color: var(--bv-brand);
  text-transform: uppercase;
  letter-spacing: 0.03em;
  margin-bottom: 4px;
}
.bv-step-title {
  font-size: 0.98rem;
  font-weight: 700;
  color: var(--bv-ink);
  margin-bottom: 4px;
}
.bv-step-body {
  font-size: 0.9rem;
  line-height: 1.5;
  color: var(--bv-ink-secondary);
}

.bv-policy-footnote {
  margin: 12px 0 0 0 !important;
  font-size: 0.875rem !important;
  line-height: 1.5 !important;
  color: var(--bv-ink-muted) !important;
}

.bv-policy-which {
  flex-basis: 100%;
  font-size: 0.85rem;
  line-height: 1.4;
  color: var(--bv-ink-muted);
}

.bv-policy-zoom {
  flex-basis: 100%;
  font-size: 0.88rem;
}
.bv-policy-zoom summary {
  cursor: pointer;
  color: var(--bv-brand);
  text-decoration: underline;
  text-underline-offset: 3px;
}
.bv-policy-zoom ul {
  list-style: none;
  margin: 8px 0 0 0;
  padding: 0;
}
.bv-policy-zoom li {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  padding: 6px 0;
  border-top: 1px solid var(--bv-border-subtle);
  line-height: 1.4;
}
.bv-policy-zoom li svg { flex: 0 0 auto; width: 18px; height: 18px; margin-top: 2px; }
.bv-policy-zoom li.ok svg { color: var(--bv-good-fg); }
.bv-policy-zoom li.wait svg { color: var(--bv-warn-fg); }
.bv-policy-zoom li.unknown svg { color: var(--bv-ink-muted); }

.bv-policy-explain {
  margin: 10px 0 0 0;
  padding: 10px 14px;
  background: var(--bv-surface);
  border: 1px solid var(--bv-border);
  border-radius: var(--bv-radius-md);
  font-size: 0.9rem;
  line-height: 1.55;
  color: var(--bv-ink-secondary);
}
.bv-policy-explain summary { cursor: pointer; color: var(--bv-ink); }
.bv-policy-explain p { margin: 8px 0 0 0 !important; }

.bv-colophon {
  background: var(--bv-surface-subtle);
  border: 1px solid var(--bv-border);
  border-radius: var(--bv-radius-lg);
  padding: 14px 20px;
  margin-top: 22px;
}
.bv-colophon-bar {
  font-size: 0.875rem;
  line-height: 1.5;
  color: var(--bv-ink-secondary);
  margin: 0;
}
.bv-footer-details {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid var(--bv-border);
}
.bv-footer-details summary {
  list-style: none;
  cursor: pointer;
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--bv-brand);
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.bv-footer-details summary::-webkit-details-marker {
  display: none;
}
.bv-footer-details[open] .bv-chevron-svg {
  transform: rotate(180deg);
}
.bv-colophon-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px 24px;
  margin-top: 10px;
}
.bv-colophon-title {
  font-size: 1.0rem !important;
  font-weight: 600 !important;
  line-height: 1.3 !important;
  margin: 0 0 4px 0 !important;
}
.bv-colophon-text {
  font-size: 0.875rem !important;
  line-height: 1.5 !important;
  color: var(--bv-ink-secondary) !important;
  margin: 0 !important;
}

/* Responsive Breakpoints (Tablet & Mobile 390x844) */
@media (max-width: 820px) {
  .bv-verdict-grid,
  .bv-checklist-grid,
  .bv-colophon-grid {
    grid-template-columns: 1fr;
  }
  .bv-policy-row {
    grid-template-columns: minmax(0, 1fr) auto;
  }
  .bv-policy-access {
    grid-column: 1 / -1;
  }
}

@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] {
    padding-left: 1rem !important;
    padding-right: 1rem !important;
    padding-top: 1rem !important;
  }
  [data-testid="stForm"] {
    padding: 16px !important;
  }
  .bv-hero-title {
    font-size: 1.82rem !important;
  }
  .bv-hero-lead {
    font-size: 1.0rem !important;
  }
  .bv-section-title, .bv-policy-title {
    font-size: 1.26rem !important;
  }
  .bv-card {
    padding: 16px 16px 0 16px;
  }
  .bv-card-title {
    font-size: 1.12rem !important;
  }
  .bv-drawer {
    margin: 12px -16px 0 -16px;
  }
  .bv-drawer-summary {
    padding: 10px 16px;
  }
  .bv-drawer-body {
    padding: 12px 16px 16px 16px;
  }
  .bv-policy-section, .bv-checklist, .bv-colophon {
    padding: 16px;
  }
  .bv-policy-row {
    grid-template-columns: 1fr;
    gap: 8px;
  }
  .bv-policy-price {
    text-align: left;
  }
  .bv-contract-grid {
    grid-template-columns: 1fr;
  }
  .bv-badge, .bv-access-pill, .bv-eyebrow {
    font-size: 0.85rem;
    white-space: normal;
  }
}
"""


def inject_theme() -> None:
    """Inject Polder & Papier design tokens and Streamlit 1.67.0 widget overrides."""
    st.markdown(compact_html(f"<style>{POLDER_PAPIER_CSS}</style>"), unsafe_allow_html=True)
