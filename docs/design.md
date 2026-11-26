# UI/UX Design Brief: Saans

**Concept: a printed municipal smog bulletin / almanac.** Warm paper, black ink, ruled columns, a big headline sentence, and one signature graphic: a skyline that disappears into haze as the air worsens.

This file is **locked**. Do not change a token, component style, or font without a `tracker.md` decision entry. All styling uses the CSS variables in section 11. **No hard-coded colours or sizes in component CSS.**

---

## 1. Anti-slop rules (non-negotiable)

Never use any of the following:

- Purple/blue gradients, glassmorphism, blur backdrops, glow shadows, neumorphism
- Rounded-pill cards in a uniform grid, "dashboard tiles", icon-in-a-circle feature rows
- Emoji as icons or as decoration
- Inter, Roboto, Poppins, system-ui-as-a-brand-choice, or Space Grotesk
- Stock hero illustrations, 3D blobs, mesh backgrounds, gradient text
- Generic copy: "Stay safe!", "Empower your…", "Seamless", "Unlock", "Your AI-powered…"
- Centered-everything layouts, and a card around every element
- Animations that exist only to look fancy

Always do:

- Use ruled lines and whitespace to group content, not boxes
- Left-align text, with editorial columns on wide screens
- Use specific, calm, plain copy
- Make data the artwork (haze skyline, hourly ribbon)
- Show numbers in monospace, with units

## 2. Colour

### 2.1 Core palette (light, default)

| Token | Hex | Use |
|---|---|---|
| `--paper` | `#F4EEE2` | Page background |
| `--paper-sunk` | `#EAE2D2` | Inset areas, table zebra, skeleton |
| `--ink` | `#1C1A16` | Text, rules, primary button |
| `--ink-muted` | `#5A5448` | Secondary text, captions |
| `--rule` | `#1C1A16` | 1px dividers (thick 3px for the masthead rule) |
| `--rule-soft` | `#C9BFAA` | Hairlines inside tables |
| `--accent` | `#A33A1F` | Links, key emphasis, current-hour marker |
| `--focus` | `#0B4F8A` | Focus ring only |
| `--paper-ink` | `#F4EEE2` | Text on dark fills |

### 2.2 Dark mode (`prefers-color-scheme: dark`, also `data-theme="dark"`)

| Token | Hex |
|---|---|
| `--paper` | `#16140F` |
| `--paper-sunk` | `#201D16` |
| `--ink` | `#EDE6D6` |
| `--ink-muted` | `#B3AA97` |
| `--rule` | `#EDE6D6` |
| `--rule-soft` | `#4A4538` |
| `--accent` | `#E58A6B` |
| `--focus` | `#7DB7F0` |
| `--paper-ink` | `#16140F` |

### 2.3 Air quality bands (data only; never for decoration)

Hues follow the CPCB ramp, adjusted where needed so that text passes 4.5:1. The band's **name, number, and pattern are always shown alongside the colour.**

| Band | AQI range | Fill | Text on fill | Pattern (SVG `<pattern>` / CSS) |
|---|---|---|---|---|
| Good | 0–50 | `#00B050` | `--ink` light value `#1C1A16` | none |
| Satisfactory | 51–100 | `#92D050` | `#1C1A16` | sparse dots |
| Moderate | 101–200 | `#FFE600` | `#1C1A16` | dense dots |
| Poor | 201–300 | `#FF9900` | `#1C1A16` | diagonal hatch |
| Very Poor | 301–400 | `#C8281E` | `#F4EEE2` | cross-hatch |
| Severe | 401–500 | `#6E0F14` | `#F4EEE2` | heavy cross-hatch plus a solid border |

Band fills and their text colours are the same in light and dark mode. Each fill sits on a 1px `--ink` outline so it separates from the background in both modes.

**Contrast gate:** `tests/a11y/test_contrast.py` computes the ratio for every text/background pair in this file and fails below 4.5:1 (3:1 for non-text UI such as focus rings and the large ribbon numerals).

## 3. Typography

All fonts are self-hosted WOFF2 subsets in `app/web/static/fonts/`. No Google Fonts requests. `font-display: swap`. Total ≤ 250 KB.

| Role | Family | Weights | Notes |
|---|---|---|---|
| Headlines, verdict | **Newsreader** (variable, optical size) | 500, 700 | Latin subset |
| Body, UI | **Atkinson Hyperlegible** | 400, 700 | Built for legibility |
| Numbers, data, labels | **IBM Plex Mono** | 400, 500 | `font-variant-numeric: tabular-nums` |
| Hindi (all roles) | **Noto Serif Devanagari** (headlines), **Noto Sans Devanagari** (body) | 400, 700 | Subset to the glyphs in `hi.json` plus digits |

Fallback stacks: `Georgia, 'Times New Roman', serif` / `'Segoe UI', Verdana, sans-serif` / `ui-monospace, Menlo, Consolas, monospace`.

### Scale (fluid; base 18 px body for readability)

| Token | Size | Line height | Use |
|---|---|---|---|
| `--fs-verdict` | `clamp(2rem, 1.2rem + 4vw, 3.75rem)` | 1.1 | The verdict sentence |
| `--fs-h1` | `clamp(1.75rem, 1.2rem + 2vw, 2.5rem)` | 1.15 | Page titles |
| `--fs-h2` | `1.5rem` | 1.25 | Section heads |
| `--fs-h3` | `1.2rem` | 1.3 | Sub-heads, action titles |
| `--fs-body` | `1.125rem` | 1.55 | Body |
| `--fs-small` | `0.9375rem` | 1.45 | Captions, footnotes (never below 15 px) |
| `--fs-num-xl` | `clamp(3rem, 2rem + 5vw, 5.5rem)` | 1 | The AQI number |
| `--fs-num` | `1.125rem` | 1.2 | Inline numerics |

Rules: measure 60–72 characters for prose (`max-width: 68ch`). No all-caps paragraphs. Small caps or letter-spaced uppercase labels only for section "kickers" (`--fs-small`, +0.08em, `--ink-muted`). Hindi text gets +0.1 line height. Never use font weights below 400.

## 4. Spacing, grid, and layout

- **Base unit 4 px.** Tokens: `--s-1: 4px`, `--s-2: 8px`, `--s-3: 12px`, `--s-4: 16px`, `--s-5: 24px`, `--s-6: 32px`, `--s-7: 48px`, `--s-8: 72px`.
- **Container:** `max-width: 70rem` (1120 px); side padding `--s-4` on mobile, `--s-6` ≥ 640 px.
- **Breakpoints:** 40em (640 px), 64em (1024 px). Mobile-first.
- **Grid:** 12 columns on ≥ 64em with a `--s-5` gutter. Below that, a single column.
- **Section rhythm:** `--s-7` between sections on desktop, `--s-6` on mobile. Each section opens with a 1px `--rule` line and a kicker label.
- **Columns:** on ≥ 64em the bulletin uses a 7/5 split: left column holds verdict, ribbon, actions; right column holds impact, what-if, ask. A 1px vertical `--rule-soft` line separates the columns. On mobile the order is verdict, ribbon, actions, impact, what-if, ask.
- **Wide content** (ribbon, tables) scrolls inside its own `overflow-x: auto` container. The page itself never scrolls sideways.
- **Radius:** `0` everywhere. Exception: the focus ring has a `2px` radius.
- **Shadows:** none. Depth comes from rules and the `--paper-sunk` fill.

## 5. Masthead and the signature skyline

- Masthead: a 3px `--rule` top line, a title in Newsreader 700, the date and location as a kicker line, then a 1px rule.
- **Haze skyline SVG** (inline, generated server-side from a Jinja macro; `aria-hidden="true"`, decorative):
  - Three building layers (far, mid, near) drawn as simple rectangles and stepped silhouettes in `--ink`, plus a sun disc in `--accent`.
  - A haze overlay `<rect>` fills the viewBox with `--paper`. Its opacity is `haze = 0.04 + 0.86 × min(PM2.5, 350) / 350`.
  - Far layers fade faster than near ones: layer opacity = `max(0, 1 − haze × k)` with `k = 1.4 (far), 1.0 (mid), 0.7 (near)`. At PM2.5 ≥ 300 the far layer and the sun are essentially gone.
  - Static render only. **No animation.** Under `prefers-reduced-motion` nothing changes, since there is nothing to disable.
  - Alt text is not needed (decorative); the verdict states the same information in words.
- Height: 120 px mobile, 180 px desktop. `preserveAspectRatio="xMidYMax slice"`.

## 6. Component styles

### 6.1 Buttons

| Variant | Style |
|---|---|
| **Primary** | Background `--ink`, text `--paper-ink`, 2px solid `--ink`, padding `--s-3 --s-5`, Atkinson 700, radius 0. Hover: background `--accent`, border `--accent`. Active: translateY(1px). |
| **Secondary** | Background transparent, text `--ink`, 2px solid `--ink`. Hover: background `--paper-sunk`. |
| **Text / link button** | Underlined (2px, offset 3px), colour `--accent`. Hover: `--ink`. |
| **Disabled** | `opacity: 1`; text `--ink-muted`, border `--rule-soft`, `cursor: not-allowed`. Also set `aria-disabled` / `disabled` (no opacity-only signalling). |

Minimum target size 44×44 px. One primary button per view.

### 6.2 Links
Always underlined. Colour `--accent`. Visited state is the same as unvisited.

### 6.3 Form controls
- Inputs, selects, and textareas: background `--paper`, 2px solid `--ink`, radius 0, padding `--s-3`, font Atkinson 400 at `--fs-body`.
- Labels sit above the field, Atkinson 700 at `--fs-small`. Help text under the label in `--ink-muted`.
- Error: a 2px solid `--accent` border, an error message in `--accent` prefixed with the word "Error:" (never colour alone), and `aria-describedby`.
- Checkbox and radio: native controls with `accent-color: var(--ink)` and a 24 px size.
- Stepper: `−` and `+` buttons (secondary style) around a mono number input.
- Fieldsets: a legend in Newsreader 500 at `--fs-h3`, a 1px `--rule` top border, no box.

### 6.4 Focus
`:focus-visible { outline: 3px solid var(--focus); outline-offset: 2px; border-radius: 2px; }`. Never `outline: none` without a replacement.

### 6.5 Hourly ribbon
- A horizontal strip of 24 cells in a scroll container (`role="listbox"` with a roving tabindex; see `flow.md`).
- Each cell: width 44 px minimum, height 96 px. It contains the hour (mono, `--fs-small`), a band-filled bar whose **height encodes PM2.5** (scaled to 0–350+), the band's pattern overlay, and a single-letter band code (G, S, M, P, V, X) under the bar.
- The current hour has a 3px `--accent` top marker and the word "now" under it.
- The best window (lowest contiguous hours) is bracketed by a thick `--ink` underline with the label "Best window" (text, not colour).
- A legend shows the six bands with swatch, pattern, code, and name.
- "Show as table" swaps it for a `<table>` with `<caption>`.

### 6.6 Verdict block
- The verdict sentence in Newsreader 500 at `--fs-verdict`, max 22ch per line on desktop, left-aligned.
- The AQI number in IBM Plex Mono at `--fs-num-xl`, next to a band label chip: a rectangle with the band fill, pattern, a 1px `--ink` outline, the band name in Atkinson 700 (uppercase not required).
- Under it, a "why" line in `--fs-body` and an "as of" timestamp in `--ink-muted`.

### 6.7 Action list
- An ordered list. Each item is a row separated by a 1px `--rule-soft` line (no card).
- Row layout (desktop): rank number in mono (left, 3ch), title (Newsreader 500 at `--fs-h3`), cost and impact as a mono "₹0 · −38 µg/m³ indoors" line, and an expand button ("Why this helps").
- The expanded panel: a rationale paragraph, the formula in a mono block on `--paper-sunk` with a 3px left `--ink` rule, a link to the assumption on `/method`.
- A category kicker above the title: INDOOR / COMMUTE / COOKING / COMMUNITY.

### 6.8 Impact summary
- A definition-list layout: label (small, muted), value (mono, large), unit and a before to after arrow written as `142 → 61 µg/m³` (an arrow character is fine in text).
- Changes are shown as signed numbers with a word ("lower", "higher"), never by colour alone.

### 6.9 Banners and notices
- A full-width block with a 2px `--ink` top and bottom border and a `--paper-sunk` background. A bold lead-in word ("Sample data.") followed by one sentence. No icons. `role="status"` (or `alert` for errors).

### 6.10 Tables
- `<caption>` required, `scope` on headers, a 1px `--rule` header bottom border, `--rule-soft` row lines, mono tabular numerals, right-aligned numeric columns.

### 6.11 Ask panel
- A text input and a primary "Ask" button on one row (stacked on mobile). Answers are set as prose in Newsreader 400 with a kicker "Answer" and "Based on today's plan" in `--ink-muted`.

### 6.12 Skeleton / loading
- Blocks in `--paper-sunk` at the target dimensions. A static state; the optional shimmer is allowed only when `prefers-reduced-motion: no-preference`, using a 1.2 s opacity pulse between 0.6 and 1.

## 7. Motion

- Default: none. Allowed: 120 ms colour transitions on hover and focus; the skeleton pulse (see above).
- Respect `prefers-reduced-motion: reduce` by disabling all transitions and pulses.
- No parallax, no scroll-jacking, no auto-playing anything.

## 8. Iconography

- No icon font or emoji. If an icon is needed, use inline SVG of simple geometric glyphs (chevron for expand, plus/minus for steppers) drawn at 2px stroke in `currentColor`, with `aria-hidden` and always paired with text.

## 9. Voice and copy

- Specific, calm, second person, short sentences. State the action, the time, and the reason.
- Good: "Keep windows shut until 1 pm, then open the kitchen window for 20 minutes."
- Bad: "Stay safe out there! 🌬️"
- Units always shown: µg/m³, ₹, km, min. Numbers use the locale's grouping (en-IN: 1,00,000).
- Hindi copy is written for natural reading in Hindi, not word-for-word translated; digits stay Western Arabic in both languages for consistency with the number guard.
- Every plan carries: "Not medical advice. If anyone has trouble breathing, contact a doctor."

## 10. Page templates (wireframe, desktop ≥ 64em)

```
┌──────────────────────────────────────────────────────────────┐
│ ━━━━━━━━━━━━━━━━━━━━━ 3px rule ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ │
│ SAANS            Bulletin  Method        [EN | हिन्दी]       │
│ Thursday 26 November · Noida ───────────────────────────────│
│ [        skyline + haze SVG (decorative)                   ] │
├───────────────────────────────────┬──────────────────────────┤
│ TODAY'S VERDICT                   │ IMPACT                   │
│ Keep windows shut until           │ Indoor PM2.5  142 → 61   │
│ 1 pm, then air the kitchen        │ Commute dose  −52 %      │
│ for 20 minutes.        312 [VERY  │ CO₂e saved   1.4 kg/day  │
│ Why: PM2.5 142 µg/m³…   POOR]     │ ──────────────────────── │
│ ───────────────────────────────── │ WHAT IF                  │
│ NEXT 24 HOURS (ribbon)            │ Commute [ Metro      ▾ ] │
│ ▁▂▃▅▇█▇▅▃▂▂▁ … (scrolls)          │ Purifier [ DIY box   ▾ ] │
│ ───────────────────────────────── │ ──────────────────────── │
│ WHAT TO DO, RANKED                │ ASK                      │
│ 1  Shut windows 6am–1pm  ₹0  ▸    │ [ question … ] [Ask]     │
│ 2  Build a DIY filter box ₹1,800 ▸│                          │
├───────────────────────────────────┴──────────────────────────┤
│ Edit profile · Print fridge sheet · How is this calculated?  │
│ Not medical advice … · Data: Open-Meteo                      │
└──────────────────────────────────────────────────────────────┘
```

Mobile: a single column in the order given in section 4.

## 11. CSS architecture

- One stylesheet, `app/web/static/css/saans.css`, ≤ 25 KB, organised as: `tokens`, `base`, `layout`, `components`, `utilities`, `print`, in that order, using `@layer`.
- All tokens as custom properties on `:root`, with the dark values in `@media (prefers-color-scheme: dark)` guarded by `:root:not([data-theme="light"])`, plus `:root[data-theme="dark"]`.
- Class naming: BEM-lite (`.ribbon`, `.ribbon__cell`, `.ribbon__cell--now`). No ids for styling. No `!important` (except the reduced-motion reset).
- No inline `style` attributes in templates (strict CSP). Dynamic values (haze opacity, bar heights) are set as SVG attributes or via `data-*` and `element.style.setProperty` in JS, which CSP allows.

## 12. Print stylesheet (`@media print`, `/sheet`)

- A4 portrait, 14 mm margins, background forced to white, text black, no skyline animation or controls.
- Verdict at 28 pt, then the ribbon as a 24-cell strip with printed band letters and patterns (patterns carry the meaning in greyscale), the top 5 actions with impact, the household summary, and the disclaimer. Everything on **one page** (`break-inside: avoid`, a font-size ceiling).

## 13. Accessibility requirements baked into design

- Contrast ≥ 4.5:1 for text and ≥ 3:1 for UI components and graphical objects.
- Colour is never the only carrier of meaning (band name, code, pattern, and number always appear).
- 44 px minimum targets; 200 percent zoom and 320 px reflow without horizontal page scroll.
- `lang` attribute is correct per page and per language switch; the Hindi font stack is applied via `:lang(hi)`.
- Visible focus on everything; the skip link; headings in order (one `h1` per page).
- `prefers-reduced-motion`, `prefers-color-scheme`, and `forced-colors` (use system colours for borders and text; patterns remain) are respected.

## 14. Definition of done for any UI change

- [ ] Uses only existing tokens and components
- [ ] Passes the contrast test and the axe check
- [ ] Looks correct at 320, 768, and 1280 px, in light and dark, and in Hindi
- [ ] Keyboard-only walkthrough works
- [ ] Matches `flow.md` states; no new routes
