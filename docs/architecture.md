# Technical Requirements & Architecture: Saans

Locked stack. Do not add, swap, or upgrade a dependency without a `tracker.md` decision entry.

---

## 1. Architecture at a glance

```
Browser (vanilla JS, localStorage profile)
   │  HTML pages (Jinja2, server-rendered)   JSON (fetch)
   ▼
FastAPI app ── security middleware (headers, rate limit, request id)
   │
   ├─ api/routes.py ──► services/plan_builder.py
   │                         │
   │        ┌────────────────┼───────────────────────┐
   │        ▼                ▼                       ▼
   │  services/airdata.py   core/ (pure engine)     services/llm.py
   │  (Open-Meteo, cache,   aqi · exposure · rules  (provider chain,
   │   snapshot fallback)   indoor · emissions ·    number guard,
   │                        actions · windows       template fallback)
   └─ config/*.yaml (thresholds, assumptions, actions, providers)
```

**Rule:** `app/core` is pure (no I/O, no network, no clock access except via injected `now`). It never imports from `services` or `api`. Dependencies point inward: `api → services → core`.

## 2. Language and runtime

| Item | Choice |
|---|---|
| Language | Python 3.12 |
| Server | Uvicorn (single process; 1 worker for the free tier) |
| Packaging | `pyproject.toml` plus pinned `requirements.txt` and `requirements-dev.txt` (generated with `pip-compile`/`uv pip compile`, hashes optional) |
| Front end | HTML, CSS, vanilla ES modules (no build step, no npm in runtime) |
| Container | Optional minimal `Dockerfile` (python:3.12-slim, non-root user) |

## 3. Dependencies

Versions below are the **minimum known-good**. In Phase 0, resolve and **pin exact latest compatible versions**, then record them in `tracker.md`. After that, pins are frozen.

### Runtime

| Package | Min version | Purpose |
|---|---|---|
| fastapi | 0.115 | Web framework |
| uvicorn[standard] | 0.30 | ASGI server |
| pydantic | 2.9 | Validation and schemas |
| pydantic-settings | 2.5 | Env-based settings |
| httpx | 0.27 | Async HTTP client (air data, LLM) |
| jinja2 | 3.1 | Server-side templates |
| slowapi | 0.1.9 | Rate limiting |
| pyyaml | 6.0 | Config loading (`safe_load` only) |
| cachetools | 5.5 | In-memory TTL cache |

### Dev and test

| Package | Min version | Purpose |
|---|---|---|
| pytest, pytest-asyncio, pytest-cov | 8 / 0.24 / 5 | Tests and coverage |
| hypothesis | 6.100 | Property tests |
| respx | 0.21 | Mock httpx |
| ruff | 0.6 | Lint and format |
| mypy | 1.11 | `--strict` typing |
| types-PyYAML, types-cachetools | latest | Stubs |
| bandit | 1.7 | Security lint |
| pip-audit | 2.7 | Dependency vulnerabilities |
| playwright (+ axe-core via `axe-playwright-python` or the injected axe script) | latest | Accessibility and smoke tests |
| gitleaks (CI action) | latest | Secret scanning |

### Forbidden (see `rules.md`)
`requests`, `pandas`, `numpy`, `scikit-learn`, `langchain`/`llama-index`, any ORM, `flask`, `django`, any JS framework, Tailwind, Bootstrap, jQuery, any CDN-loaded asset, any analytics package.

## 4. External APIs

| API | Endpoint | Use | Auth |
|---|---|---|---|
| Open-Meteo Air Quality | `https://air-quality-api.open-meteo.com/v1/air-quality` | `hourly=pm10,pm2_5`, `past_days=1`, `forecast_days=2`, `timezone=auto` | None |
| Open-Meteo Forecast | `https://api.open-meteo.com/v1/forecast` | `hourly=temperature_2m,relative_humidity_2m,wind_speed_10m` | None |
| Open-Meteo Geocoding | `https://geocoding-api.open-meteo.com/v1/search` | `name=<q>&count=5&countryCode=IN&language=en` | None |
| LLM provider chain | OpenAI-compatible chat completions (see below) | Narration and Q&A | API key via env |

Open-Meteo is free for non-commercial use and requires attribution; the footer credits it. Re-check its terms in Phase 0. Timeouts: connect 3 s, read 6 s for Open-Meteo; 15 s total for the LLM. One retry with a 300 ms backoff on 5xx or timeouts for data APIs, none for the LLM (fail to the next provider).

### LLM provider chain (`config/providers.yaml`)

```yaml
chain:               # tried in order; first valid response wins
  - name: gemini
    base_url: https://generativelanguage.googleapis.com/v1beta/openai/
    key_env: GEMINI_API_KEY
    model: <set in Phase 0 after checking the free tier>
  - name: groq
    base_url: https://api.groq.com/openai/v1
    key_env: GROQ_API_KEY
    model: <set in Phase 0>
```

Two providers on purpose: Gemini first (strong Hindi and structured JSON output), Groq second (a separate company, so one outage or free-tier change cannot take out both). The template narrator is the final fallback, so the app still works with no keys. Adding a provider later means one new entry here and one new env var, with no code change.

A provider with no key in the environment is skipped. An empty chain means template mode. Model names and free-tier limits change often; verify them at setup and record them in `tracker.md`.

## 5. Authentication and authorisation

- **End users: none.** No accounts, sessions, cookies, or tokens. The profile never leaves the browser except as the request body of a plan call, and is never persisted or logged server-side.
- **Server to providers:** API keys from environment variables only, read via `pydantic-settings`. Keys are never logged, never returned, and never present in the repo, the templates, or the front end.
- **Admin:** none. `/healthz` returns `{"status":"ok"}` and nothing else.

## 6. Configuration files

| File | Content | Loaded by |
|---|---|---|
| `config/thresholds.yaml` | Band thresholds per sensitivity, advice matrix (band × activity), mask rules | `core/rules.py` |
| `config/assumptions.yaml` | Every physical and emission constant: `value`, `unit`, `source`, `confidence`, `verified` | `core/indoor.py`, `core/exposure.py`, `core/emissions.py` |
| `config/actions.yaml` | Action catalogue: id, category, cost in ₹, effect type and parameters, preconditions | `core/actions.py` |
| `config/providers.yaml` | LLM chain | `services/llm.py` |
| `config/cities.yaml` | Preset cities (name, lat, lon) | `services/airdata.py`, `/api/geocode` fallback |

Config is validated into Pydantic models at startup. The app **refuses to start** on invalid config (fail fast). Any constant with `verified: false` is listed on `/method` as "estimate".

## 7. Core engine specification (`app/core`)

| Module | Responsibility | Key functions |
|---|---|---|
| `aqi.py` | CPCB sub-indices and overall AQI | `sub_index(pollutant, conc) -> float`, `aqi(pm25, pm10) -> AqiResult`, `band_for(aqi) -> Band` |
| `rules.py` | Sensitivity shift and advice matrix | `sensitivity_shift(household) -> int`, `effective_band(band, shift) -> Band`, `advice(effective_band, activity) -> Advice` |
| `windows.py` | Best and worst hours | `rank_hours(hourly, activity) -> list[HourScore]`, `best_window(hourly, min_len) -> Window` |
| `indoor.py` | Mass-balance indoor PM2.5 | `indoor_pm25(c_out, params) -> float` |
| `exposure.py` | Commute dose by mode | `commute_dose(c_out, mode, km) -> Dose` |
| `emissions.py` | CO₂e per trip | `co2e_kg(mode, km) -> float`, `co2e_saved(from_mode, to_mode, km)` |
| `actions.py` | Build, score, and rank actions | `build_actions(profile, ctx) -> list[Action]`, `rank(actions, budget)` |
| `plan.py` | Assemble the plan object | `build_plan(profile, air, now) -> Plan` |

### Formulas (documented on `/method`)

**CPCB sub-index:** `I = (I_hi − I_lo)/(BP_hi − BP_lo) × (C − BP_lo) + I_lo`, over the CPCB breakpoints for PM2.5 and PM10. AQI = max of the sub-indices; in the plan, only PM2.5 and PM10 are used (state this as an assumption). Breakpoints live in `core/aqi.py` as a constant table, are verified against the official CPCB table in Phase 1, and are covered by boundary tests. The official AQI uses 24-hour averages; the verdict uses the trailing 24 h mean of hourly values, while the ribbon bands use hourly values (state both on `/method`).

**Indoor PM2.5 (steady-state mass balance):**
`C_in = (P · a · C_out + S/V) / (a + k + CADR/V)`

- `P` penetration factor, `a` air exchange per hour (set by the window routine: closed, vented at the best hour, open), `k` deposition rate per hour, `CADR` clean air delivery rate in m³/h (from purifier or DIY box), `V` room volume in m³ (floor-area band × ceiling height), `S` indoor source emission rate in µg/h (cooking fuel).
- Constants come from `assumptions.yaml`. The DIY box CADR and typical exchange rates must carry a source, or be marked `verified: false`.

**Commute dose:** `dose = C_out × mode_factor × inhalation_rate(mode) × minutes/60`, where `mode_factor` is the in-vehicle to ambient ratio and `inhalation_rate` is higher for walking and cycling. Both come from `assumptions.yaml`.

**CO₂e:** `kg = distance_km × ef_mode` (per passenger-km where applicable), with factors from `assumptions.yaml`.

**Sensitivity shift:** `shift = 1` if any child under 12, a senior 65+, or the respiratory flag is present; otherwise `0`. `effective_band = min(band + shift, SEVERE)`. **Monotonicity invariant:** for any fixed household, a higher AQI never yields a less restrictive advice level (property-tested).

**Action ranking:** each action gets `impact` (a numeric effect in a stated unit, derived from the formulas above), `cost_inr`, and `within_budget`. Order: within-budget first; inside that group, `cost_inr == 0` first by absolute impact, then by `impact / cost_inr` descending; then the over-budget group under a "If you can spend more" heading. Ties break on id for determinism.

**Best window:** the contiguous run of ≥ 2 hours (play, commute) or ≥ 1 hour (ventilation) with the lowest mean PM2.5 within the person's waking hours (06:00–22:00 local), using forecast hours only.

## 8. LLM layer specification (`app/services/llm.py`)

| Component | Detail |
|---|---|
| `LLMProvider` protocol | `async def complete(system, user, *, json_schema, max_tokens) -> str` |
| `OpenAICompatProvider` | One class for all chain members (base URL, key, model from config) |
| `Narrator` | Builds the prompt from the **engine JSON only**; requests a strict JSON output (`NarrationOut`); validates with Pydantic; runs the number guard; falls through the chain; ends at the templates |
| `NumberGuard` | Extracts all numerals from the output (normalising Devanagari digits, "1,00,000", "1.4"); every one must appear in the engine's allowed-number set (the engine JSON values plus formatted variants); also checks that referenced `action_id`s exist; rejects on any extra number |
| `TemplateNarrator` | Pure Python templates in `app/i18n/templates_{en,hi}.json` |
| `QAService` | Context is the engine JSON; the input is sanitised and length-capped; the system prompt forbids use of outside knowledge; output is validated against `AnswerOut` and number-guarded; refusal on a classifier hit (see below); max 3 turns per client-provided thread |
| Injection guard | Pre-filter patterns (role overrides, "ignore previous", system prompt requests, URLs, code fences) plus the post-filter number guard; user text is wrapped in delimiters and labelled untrusted; the model never receives secrets or raw upstream data beyond the engine JSON |
| Limits | `max_tokens` 500 for narration, 300 for Q&A; temperature 0.3; 1 call per plan; Q&A up to 3 calls per thread |
| Cache | TTL cache keyed on `sha256(engine_json + language + prompt_version)`; 30 min |

## 9. Caching, performance, and limits

| Item | Value |
|---|---|
| Air data cache | `cachetools.TTLCache`, 15 min TTL, key `round(lat,2),round(lon,2)` |
| Narration cache | 30 min (see above) |
| Geocode cache | 24 h, key lowercased query |
| Plan response size | < 40 KB JSON |
| Rate limits (per IP) | `/api/plan` 20/min, `/api/whatif` 60/min, `/api/ask` 10/min, `/api/geocode` 30/min, pages 120/min |
| Request body cap | 8 KB (reject larger with 413) |
| Home page weight | ≤ 150 KB excl. fonts; JS ≤ 20 KB; CSS ≤ 25 KB |

Caches are in-process and are not shared across workers (acceptable for a single worker). Do not add Redis. If `plan_fingerprint` is missing from `plan_cache` (e.g. after a restart or TTL expiry), `/api/ask` and `/api/whatif` recompute the plan from the `profile` in the request.

## 10. Security architecture

- **Headers (middleware):**
  `Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'`,
  `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy: geolocation=(), camera=(), microphone=()`, `Cross-Origin-Opener-Policy: same-origin`, and `Strict-Transport-Security` when served over HTTPS.
- **CORS:** disabled (same origin only).
- **Input validation:** Pydantic models with `extra="forbid"` and bounds on every field (see `schema.md`); lat/lon range checks; free-text length caps; no user text is ever rendered as HTML (Jinja autoescape on; JS uses `textContent`).
- **Outbound safety:** the app calls only the allow-listed hosts in config (no user-controlled URLs, so no SSRF).
- **Errors:** generic client messages with a request id; stack traces only in server logs; no secrets in logs.
- **Logging:** structured JSON; no profile data, no raw coordinates (rounded to 2 decimals at most), no prompts or LLM output text.
- **Supply chain:** pinned dependencies, `pip-audit` and `bandit` in CI, gitleaks in CI, Dependabot (or a documented manual process), SHA-pinned GitHub Actions.
- **Container (if used):** non-root, read-only filesystem where possible, no secrets baked in.

## 11. API contracts (summary; full models in `schema.md`)

| Method / path | Request | Response | Errors |
|---|---|---|---|
| `GET /api/geocode?q=` | `q` 2–60 chars | `[{name, admin1, lat, lon}]` (≤ 5) | 422, 429, 502 (client falls back to presets) |
| `POST /api/plan` | `PlanRequest` | `PlanOut` | 413, 422, 429, 500 |
| `POST /api/whatif` | `WhatIfRequest` | `ImpactOut` (engine only) | 422, 429 |
| `POST /api/ask` | `AskRequest` | `AnswerOut` | 422, 429 |
| `GET /healthz` | none | `{"status":"ok"}` | none |

Errors share one shape: `{"error": {"code": "...", "message": "...", "request_id": "...", "retry_after_s": ...}}` (`retry_after_s` is `int | None`, set on `429`). The plan call's source flags are `data_source: "live" | "snapshot"` and `narration: "llm" | "template"`.

`/api/ask` and `/api/whatif` are stateless: the client sends `profile` and `plan_fingerprint`, and the server reads the engine context from `plan_cache` or recomputes the plan from the `profile` in the request on a cache miss. No server session.

## 12. Folder structure (final)

```
.
├── app/
│   ├── main.py                 # app factory, middleware, router wiring
│   ├── settings.py             # pydantic-settings
│   ├── api/
│   │   ├── routes.py           # JSON endpoints
│   │   ├── pages.py            # HTML routes
│   │   ├── schemas.py          # request/response models
│   │   └── errors.py           # exception handlers, error shape
│   ├── core/                   # PURE engine (no I/O)
│   │   ├── models.py           # domain dataclasses/enums (Band, Profile…)
│   │   ├── aqi.py
│   │   ├── rules.py
│   │   ├── windows.py
│   │   ├── indoor.py
│   │   ├── exposure.py
│   │   ├── emissions.py
│   │   ├── actions.py
│   │   └── plan.py
│   ├── services/
│   │   ├── airdata.py          # Open-Meteo client, cache, snapshot fallback
│   │   ├── llm.py              # providers, narrator, Q&A
│   │   ├── guard.py            # number guard, injection filter
│   │   ├── cache.py
│   │   └── plan_builder.py     # orchestrates air + core + narration
│   ├── i18n/
│   │   ├── en.json, hi.json
│   │   └── templates_en.json, templates_hi.json
│   └── web/
│       ├── templates/          # base, bulletin, start, sheet, method, 404, 500
│       └── static/
│           ├── css/saans.css
│           ├── js/             # app.js, plan.js, whatif.js, ask.js, ribbon.js, i18n.js, storage.js
│           ├── fonts/          # woff2 subsets
│           └── img/            # none required (SVG inline)
├── config/
│   ├── thresholds.yaml, assumptions.yaml, actions.yaml, providers.yaml, cities.yaml
├── data/
│   └── snapshot_delhi.json     # bundled sample air data (< 50 KB)
├── tests/
│   ├── unit/                   # aqi, rules, windows, indoor, exposure, emissions, actions
│   ├── property/               # hypothesis invariants
│   ├── api/                    # contract tests with respx mocks
│   ├── guard/                  # number guard and injection tests
│   ├── a11y/                   # contrast test, axe via playwright
│   └── conftest.py
├── docs/                       # prd.md, flow.md, design.md, architecture.md, schema.md, plan.md
├── .github/workflows/ci.yml
├── scripts/
│   └── repo_guard.py
├── rules.md  tracker.md        # AI working files (kept in repo root)
├── README.md  LICENSE  .env.example  .gitignore  .gitattributes
├── pyproject.toml  requirements.txt  requirements-dev.txt
└── Dockerfile                  # optional
```

Limits: ≤ 300 lines per file for Python and JS, ≤ 400 lines for templates and CSS, ≤ 40 lines per function (see `rules.md`).

## 13. Environment variables (`.env.example`)

```
APP_ENV=development            # development | production
LOG_LEVEL=INFO
GEMINI_API_KEY=
GROQ_API_KEY=
AIR_CACHE_TTL_SECONDS=900
FORCE_SNAPSHOT=false           # true = never call Open-Meteo (demo and tests)
FORCE_TEMPLATES=false          # true = never call an LLM
```

All optional: the app runs with none set.

## 14. CI pipeline (`.github/workflows/ci.yml`)

Jobs on push and PR to `main`: (1) `ruff check`, `ruff format --check`; (2) `mypy --strict app`; (3) `pytest --cov` with fail-under 85 (core 90); (4) `bandit -r app`; (5) `pip-audit -r requirements.txt`; (6) gitleaks; (7) Playwright axe check against a launched app with `FORCE_SNAPSHOT=true FORCE_TEMPLATES=true`; (8) `python scripts/repo_guard.py`, which fails if the repo is over 9 MB (a deliberate 1 MB margin under the 10 MB rule), has more than one branch, or contains a file over 500 KB (except fonts).

## 15. Run, test, deploy (to appear in the README)

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # optional
uvicorn app.main:app --reload
pytest                          # after: pip install -r requirements-dev.txt
```

Deploy (optional): any free container host (Render, Fly.io, Railway) using the Dockerfile; set provider keys as host secrets. The deployed URL is optional for submission, and the local run path must always work.
