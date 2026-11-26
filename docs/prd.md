# PRD: Saans — Urban Air Quality Assistant

> Working title: **Saans** ("breath"). Rename freely; nothing else depends on it.
> Challenge: **[Challenge 6] Urban Air Quality Assistant**. Status: v1 (MVP) spec, frozen unless `tracker.md` records a change.

---

## 1. Core problem

Every winter, the Indo-Gangetic Plain (Delhi-NCR, Lucknow, Patna, Kanpur and others) spends weeks under severe smog. Families know the air is bad but not what to *do* about it:

- Raw AQI numbers don't say whether a 6-year-old can play outside at 4 pm, or when to open a window.
- Generic advice ("stay indoors", "buy a purifier") ignores budget, home size, cooking fuel, and commute.
- Nobody shows the *effect* of a choice, so people can't prioritise. Is a ₹600 DIY filter box worth more than an N95 for the school run?

**Saans turns live air data plus a household profile into a ranked daily plan, and shows the number behind every recommendation.**

## 2. Target users (personas)

| Persona | Context | What they need |
|---|---|---|
| **Primary: Meera, parent, Noida** | Two kids (7, 11), mother-in-law (68), 2BHK, no purifier, cooks on LPG, kids take a school bus, ₹ budget-conscious | A one-line daily verdict, safe play windows, cheap indoor fixes |
| **Secondary: Rajesh, senior, Lucknow** | Lives with spouse, one has a respiratory condition, commutes by two-wheeler | Stricter thresholds, mask guidance, commute alternatives |
| **Tertiary: RWA volunteer** | Wants to share a printable sheet with neighbours | Printable one-page plan, community-level actions |

Language: English and Hindi. Devices: mid-range Android phones on slow networks are the baseline.

## 3. Product principles

1. **The engine decides, the LLM explains.** All safety calls and numbers come from deterministic, tested Python. The LLM only words and personalises them.
2. **Every recommendation shows its impact** as a number with its formula and assumptions one click away.
3. **Works with zero keys and zero network.** Template explanations and a bundled sample snapshot guarantee a runnable app.
4. **No accounts, no stored personal data.** The profile lives in the user's browser.
5. **Honest about limits.** Not medical advice; assumptions are visible.

## 4. MVP scope (version 1)

### 4.1 Features

| ID | Feature | Summary |
|---|---|---|
| F1 | Location + household profile | City search or preset; household members; home; purifier; commute; cooking fuel; budget |
| F2 | Live air data | Open-Meteo hourly PM2.5, PM10, wind; cached; sample-snapshot fallback |
| F3 | CPCB AQI | Computed locally from PM2.5/PM10 with CPCB breakpoints |
| F4 | Today's verdict | One plain sentence plus AQI band and reason |
| F5 | Hourly ribbon | 24-hour strip showing best/worst windows for outdoor play, commute, ventilation |
| F6 | Ranked actions | Masks, DIY Corsi-Rosenthal box, purifier use, cooking ventilation, commute swaps, community actions, ranked by impact per rupee |
| F7 | Impact explainer | Indoor PM2.5 before/after, commute exposure by mode, CO₂e saved, each with formula |
| F8 | What-if controls | Change commute mode, purifier, window behaviour; numbers update live (engine only) |
| F9 | Grounded Q&A | Short follow-up chat limited to the engine's JSON context |
| F10 | English + Hindi | UI strings via i18n files; narration via LLM or templates |
| F11 | Fridge sheet | Print stylesheet for a one-page plan |
| F12 | Haze skyline | SVG masthead whose haze reflects live PM2.5 |
| F13 | Method page | Formulas, assumptions with sources, limitations, disclaimer |

### 4.2 Problem-statement mapping

| Brief phrase | Feature |
|---|---|
| "low-emission daily routines" | F5, F6 (commute swaps, cooking timing), F7 (CO₂e) |
| "indoor air quality hacks" | F6 (DIY box, sealing, ventilation timing), F7 (indoor model) |
| "sustainable alternatives" | F6 (metro, carpool, induction/LPG over biomass, no waste burning), F7 |
| "tailored to location and lifestyle" | F1, F2, F4 |
| "clearly explaining the direct impact" | F7, F8, F13 |
| "smart, dynamic assistant" | F4 to F9 |

## 5. Non-goals: NOT building in v1

Do not build, scaffold, stub, or add dependencies for any of these. If one seems necessary, record it in `tracker.md` and ask.

- User accounts, login, OAuth, sessions, or any server-side user database
- Storing health data or any personal data on the server
- Push, SMS, WhatsApp, or email notifications and alerts
- Native mobile apps or PWA offline install (a working responsive site only)
- IoT/sensor integration, indoor air monitor pairing, or Bluetooth
- Machine-learning air quality forecasting (we display provider forecasts only)
- Medical diagnosis, symptom checking, or medication advice
- Multi-city comparison maps, heatmaps, or historical analytics dashboards
- Community features: groups, feeds, reporting portals, RWA admin tools
- E-commerce, affiliate links, product checkout, or price scraping (cost figures are static estimates)
- Languages beyond English and Hindi
- Voice input or output
- Frontend frameworks (React/Vue/etc.), CSS frameworks, or a JS bundler
- Third-party analytics, trackers, or CDN-hosted assets
- Streaming LLM responses, multi-turn memory beyond 3 Q&A turns, or file uploads
- Dark-pattern gamification (streaks, badges, leaderboards)

## 6. Acceptance criteria

Each criterion is testable and maps to an automated test or a documented manual check (`tests/` or `tracker.md`).

### Functional

| ID | Criterion |
|---|---|
| AC-01 | Given PM2.5/PM10 inputs, the AQI and band match CPCB breakpoints at every boundary value (table-driven tests). |
| AC-02 | A household with a child, an elderly member, or a respiratory flag gets thresholds one band stricter. Worse air never yields less restrictive advice (property test). |
| AC-03 | `POST /api/plan` with a valid profile returns verdict, band, hourly ribbon (24 entries), ranked actions, and impact numbers in under 1.5 s (cached) and under 4 s (cold, excluding the LLM). |
| AC-04 | Every action has: id, title, cost in ₹, impact value, impact unit, formula id, and a short rationale. Actions are sorted by impact per ₹ (zero-cost first, ties by absolute impact). |
| AC-05 | Indoor PM2.5 after adding purifier capacity is never higher than before (property test). |
| AC-06 | What-if changes recompute impact via the engine only; no LLM call is made. |
| AC-07 | If the air API fails or times out, the app serves the bundled snapshot and shows a visible "sample data" notice. |
| AC-08 | With no LLM key, or on LLM failure or guard rejection, the app returns template narration with the same structure. The app never shows an error to the user because of the LLM. |
| AC-09 | Number guard: any figure in LLM output that isn't in the engine context causes rejection (tested with injected numbers, including Hindi numerals). |
| AC-10 | Q&A refuses off-topic or injection attempts with a fixed safe reply and answers only from the engine context. |
| AC-11 | Language toggle switches all UI strings and narration between English and Hindi without a page reload losing state. |
| AC-12 | Print view fits one A4 page and contains the verdict, ribbon summary, and top 5 actions. |

### Non-functional

| ID | Area | Criterion |
|---|---|---|
| AC-20 | Security | No secrets in repo or git history (gitleaks clean); strict CSP; all inputs bounded by Pydantic; rate limits active; `bandit` and `pip-audit` clean. |
| AC-21 | Accessibility | axe-core reports zero serious or critical issues on all pages; full keyboard operation; WCAG 2.2 AA contrast; AQI never conveyed by colour alone. |
| AC-22 | Efficiency | Home page transfer ≤ 150 KB (excluding fonts), fonts ≤ 250 KB total, JS ≤ 20 KB, no build step. Lighthouse Performance ≥ 90 on mobile profile. |
| AC-23 | Testing | Line coverage ≥ 90 percent on `app/core` and ≥ 85 percent overall; CI green. |
| AC-24 | Quality | `ruff`, `ruff format --check`, `mypy --strict` pass with zero errors. |
| AC-25 | Submission | Repo is public, one branch (`main`), under 10 MB; a clean clone runs by following only the README. |
| AC-26 | Docs | README covers vertical, approach and logic, how it works, assumptions, and limitations. |

## 7. Success metrics (for the evaluation)

- All AC items pass in CI on a clean clone.
- An evaluator can run the app and see a full plan with no API key in under 3 minutes.
- Zero dead-end screens (see `flow.md`).

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Free LLM tier is rate-limited or removed | Provider interface, fallback chain, template narration |
| Air API outage during evaluation | Bundled snapshot with visible notice |
| Health-adjacent advice misread | Engine-only rules, disclaimer on every plan, no diagnosis |
| Invented constants or citations | Every constant lives in `assumptions.yaml` with a source; unverified ones are flagged and tracked |
| Scope creep | Section 5 is binding |
| Repo size or branch rule violation | Pre-submission checklist in `plan.md` Phase 8 |

## 9. Open questions (resolve in `tracker.md`)

1. Confirm the exact Gemini and Groq model names and free-tier limits in Phase 0 (the chain is Gemini, then Groq, then templates).
2. Whether to deploy publicly (optional; the README must work regardless).
3. Final product name.
