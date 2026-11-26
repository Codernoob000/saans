# App Flow & User Journey: Saans

Every route, screen state, control, and transition is listed here. **If it is not in this file, it does not exist.** Every screen must have a way forward and a way back. No dead ends.

---

## 1. Route map

| Route | Type | Purpose | Reachable from |
|---|---|---|---|
| `/` | Page | **Bulletin**: today's plan (main screen) | Header nav, post-onboarding redirect, logo |
| `/start` | Page | **Onboarding**: location and household profile | First visit redirect, "Edit profile" |
| `/sheet` | Page | **Fridge sheet**: print-optimised plan | Bulletin "Print" button |
| `/method` | Page | **Method**: formulas, assumptions, limits, disclaimer | Footer, "How is this calculated?" links |
| `/404` | Page | Not found, with a link home | Any unknown route |
| `/api/geocode` | API GET | City search (proxy to Open-Meteo geocoding) | Onboarding location field |
| `/api/plan` | API POST | Full plan | Bulletin load, profile save |
| `/api/whatif` | API POST | Recompute impact for changed inputs (engine only) | What-if controls |
| `/api/ask` | API POST | Grounded Q&A | Ask panel |
| `/healthz` | API GET | Liveness | CI, deploy |

There is no login, dashboard, settings, or admin route. Do not add one.

## 2. Global elements (on every page)

- **Skip link** ("Skip to main content"): first focusable element, visible on focus.
- **Masthead**: logo/title (link to `/`), haze skyline SVG (decorative, `aria-hidden`), date line, nav: Bulletin | Method | Language toggle (EN / हिन्दी).
- **Footer**: "Not medical advice" line, Method link, data credit (Open-Meteo), source link.
- **Language toggle**: a button group (`aria-pressed`). On click, sets `lang` on `<html>`, saves the choice to `localStorage.saans.lang`, re-renders strings, and (on `/`) re-requests narration in the new language. The page does not reload and no state is lost.

## 3. First-visit logic

```
GET /
 └─ localStorage has valid saans.profile?
     ├─ yes → render Bulletin (load state)
     └─ no  → redirect to /start
```

A corrupted or schema-mismatched saved profile is treated as "no profile". It is discarded and the user is sent to `/start` with a notice: "We couldn't read your saved profile. Please enter it again."

## 4. Screen: Onboarding (`/start`)

One page with three numbered fieldsets. Progress is shown by headings, not a wizard, so every field stays reachable by keyboard and screen reader.

### 4.1 Fieldsets

| # | Fieldset | Fields |
|---|---|---|
| 1 | **Where you live** | City search (combobox with typeahead), or a "Pick a preset" select (Delhi, Noida, Gurugram, Ghaziabad, Lucknow, Kanpur, Patna) |
| 2 | **Who lives with you** | Adults (stepper 1–10), Children under 12 (0–10), Seniors 65+ (0–10), "Anyone with asthma or a lung/heart condition" (checkbox) |
| 3 | **Your home and routine** | Home floor area (select: under 400 / 400–800 / 800–1200 / over 1200 sq ft), Purifier (none / DIY filter box / one room / several), Cooking fuel (LPG / PNG / induction / biomass or wood), Commute mode (walk / two-wheeler / auto / bus / car / metro / work from home), One-way commute distance in km (0–60), Monthly budget for air quality (₹0 / up to 500 / up to 2,000 / over 2,000) |

### 4.2 States

| State | Behaviour |
|---|---|
| **Empty (initial)** | Fields at defaults, no errors shown, "Build my plan" enabled |
| **Location searching** | Combobox listbox shows "Searching…" (`aria-busy`); 300 ms debounce; min 2 chars |
| **Location no results** | Inline message "No match. Try a nearby larger city or use the preset list." Preset select remains usable |
| **Location error** | Inline message "City search is unavailable. Use the preset list." Preset select remains usable |
| **Validation error** | Submit blocked; error summary at top (`role="alert"`, focus moves to it) with links to each invalid field; inline message under each field |
| **Submitting** | Button shows "Building…", is disabled, `aria-busy` on the form |
| **Editing existing profile** | Fields prefilled from `localStorage`; the primary button reads "Update my plan"; a "Cancel" link returns to `/` |

### 4.3 Actions

| Control | Action | Result |
|---|---|---|
| Location option (click or Enter) | Sets lat/lon/name | Combobox shows the chosen city |
| Preset select | Sets lat/lon/name | Same |
| **Build my plan** (submit) | Validate client-side, then save to `localStorage.saans.profile`, then navigate to `/` | Bulletin loads |
| **Use sample data instead** (link) | Loads the bundled Delhi profile and snapshot flag | Bulletin loads with sample notice |
| Cancel (only when editing) | Discard changes | `/` |
| **Clear my data** (link at the bottom) | Confirm dialog; on confirm, removes all `saans.*` keys | Stays on `/start`, form reset, confirmation message |

## 5. Screen: Bulletin (`/`)

### 5.1 Layout order (top to bottom)

1. Masthead (haze SVG reflects the current PM2.5)
2. **Verdict** block: big sentence, AQI number, band name, band pattern swatch, "as of" time, location name, data-source notice if sample data
3. **Why** line: reason in one sentence (e.g. "PM2.5 is 142 µg/m³ and your household includes a child")
4. **Hourly ribbon**: 24 cells, with a legend and a text-table toggle
5. **Actions** list: ranked, each expandable for "Why this helps" (formula and numbers)
6. **Impact summary**: indoor before/after, commute exposure, CO₂e
7. **What-if** controls
8. **Ask** panel (Q&A)
9. Utility row: Edit profile, Print sheet, How is this calculated?
10. Disclaimer and footer

### 5.2 Page states

| State | Trigger | What the user sees | Exits |
|---|---|---|---|
| **Loading** | Page load, profile save, language change | Skeleton lines in the verdict and ribbon positions (`aria-busy="true"`, status text "Building your plan…"). Reduced-motion users see static placeholders | Success, Error |
| **Success (live)** | `/api/plan` OK | Full bulletin | All controls |
| **Success (sample data)** | Air API failed or user chose sample | Full bulletin plus a persistent, non-dismissible banner: "Showing sample data from [date]. Live air data is unavailable." with a **Retry live data** button | Retry |
| **Success (template narration)** | No key, LLM failed, or guard rejected | Full bulletin; narration is templated. No visible error. A small "Plain-language summary" label replaces "Personalised summary" | None needed |
| **Error: network** | Fetch rejects | Replace content with: "We couldn't reach the server." plus **Try again** and **Use sample data** | Retry, Sample, Edit profile |
| **Error: validation (422)** | Stored profile invalid | "Your saved profile needs updating." plus a link to `/start` | `/start` |
| **Error: rate limited (429)** | Too many requests | "Too many requests. Try again in N seconds." with a countdown (text only, no motion). Retry enabled after the countdown | Retry |
| **Error: server (5xx)** | Server fault | Same as network, with a request id for the bug report | Retry, Sample |

### 5.3 Controls and actions

| Control | Action | Result |
|---|---|---|
| Hourly cell (focusable, arrow keys move) | Select hour | Detail line beneath the ribbon: hour, PM2.5, band, advice for play/commute/ventilation. Announced via `aria-live="polite"` |
| "Show as table" toggle | Toggle | Replaces the ribbon with an accessible `<table>` of the same data; the state persists in `sessionStorage` |
| Action row (expand/collapse button) | `aria-expanded` toggle | Shows rationale, formula id, numbers, assumption link to `/method#<id>` |
| What-if: Commute mode (select) | Change | Debounce 150 ms, then `POST /api/whatif`; impact summary updates and announces "Updated" via `aria-live` |
| What-if: Purifier (select) | Change | Same |
| What-if: Window routine (select: always closed / open at the best hour / open all day) | Change | Same |
| What-if: **Reset** | Restore the saved profile values | Impact summary returns to baseline |
| What-if: **Save as my profile** | Writes the changed values to `localStorage.saans.profile` | Confirmation text: "Saved." |
| **Edit profile** | Navigate | `/start` (prefilled) |
| **Print fridge sheet** | Navigate | `/sheet` (opens in the same tab) |
| **Language toggle** | See section 2 | Re-render |
| **How is this calculated?** | Navigate | `/method` |
| **Ask** form submit | `POST /api/ask` | See section 6 |
| Retry live data | Re-request `/api/plan` | Loading, then Success |

## 6. Ask panel (Q&A) states

| State | Behaviour |
|---|---|
| **Idle** | Text input (max 300 chars, live counter), three suggested questions as buttons that fill the input, **Ask** button. Turn counter "0 of 3 questions" |
| **Submitting** | Input and button disabled, "Thinking…" in `aria-live` |
| **Answered** | Answer appended above the input; it shows "Based on today's plan" and sources (engine fields used). The counter increments |
| **Refused** | Fixed message: "I can only answer questions about today's air and your plan." No further detail |
| **Template mode** | No LLM available: "Q&A needs an AI provider. Here are the most relevant parts of your plan:" followed by the matching action or ribbon entries, picked by keyword matching |
| **Limit reached** | After 3 turns: "That's the limit for this plan. Edit your profile or reload for a fresh plan." Input disabled. A **Start over** button clears the thread |
| **Error / rate limited** | Inline message with retry; the thread is preserved |

## 7. Screen: Fridge sheet (`/sheet`)

- Loads the profile from `localStorage` and calls `/api/plan` (or reuses the cached plan from `sessionStorage`).
- Layout: verdict, 24-hour ribbon as a table-like strip, the top 5 actions with impact, household summary, date, "Not medical advice".
- Controls (hidden in print): **Print** (`window.print()`), **Back to bulletin**.
- States: Loading, Success, Error (same pattern as 5.2, with **Back to bulletin**). With no profile, redirect to `/start`.

## 8. Screen: Method (`/method`)

- Static content, anchors per formula and per assumption (`#indoor-model`, `#cpcb-aqi`, `#commute-exposure`, `#emissions`, `#assumptions`, `#limits`, `#disclaimer`).
- Assumptions table is rendered from `assumptions.yaml` (value, unit, source, confidence).
- Controls: **Back** (browser history, or a link to `/` if no history), in-page contents list.
- No loading or error states beyond a template render failure, which falls under the 5xx page.

## 9. Screen: Not found (`/404`) and server error (`/500`)

- Message, **Go to the bulletin** link, **Method** link. Never blank.

## 10. Navigation paths (complete)

```
First visit:      /  → /start → (Build my plan) → /
Return visit:     / (profile found)
Edit:             / → (Edit profile) → /start → (Update) → /
                                      └─ (Cancel) → /
Print:            / → (Print fridge sheet) → /sheet → (Back) → /
Method:           any page → (footer / link) → /method → (Back) → previous or /
Sample data:      /start → (Use sample data) → /  (sample banner shown)
Clear data:       /start → (Clear my data) → confirm → /start (reset)
Errors:           any error state → Retry | Sample | /start
Unknown URL:      /404 → /
```

## 11. Keyboard map

| Key | Where | Action |
|---|---|---|
| Tab / Shift+Tab | Everywhere | Logical order following the section 5.1 layout |
| Arrow Left/Right, Home/End | Hourly ribbon | Move between hours |
| Enter / Space | Action rows, buttons, toggles | Activate |
| Arrow Up/Down, Enter, Esc | Location combobox | Navigate, select, close |
| Esc | Confirm dialog | Cancel |

## 12. Data persistence summary

| Store | Key | Content | Cleared by |
|---|---|---|---|
| `localStorage` | `saans.profile` | Profile JSON (versioned) | Clear my data |
| `localStorage` | `saans.lang` | `en` or `hi` | Clear my data |
| `sessionStorage` | `saans.plan` | Last plan JSON (for the sheet and what-if) | Tab close |
| `sessionStorage` | `saans.ribbonTable` | Table view toggle | Tab close |

The server stores nothing about users.

## 13. Dead-end audit checklist (run before each submission)

- [ ] Every page has the global header and footer links.
- [ ] Every error state offers at least one forward action.
- [ ] `/sheet` and `/method` can return to `/`.
- [ ] No button without a handler; no link to a nonexistent route.
- [ ] Every state in sections 4.2, 5.2, and 6 has been reached in a test or manual run.
