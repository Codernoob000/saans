# Progress & Memory Tracker: Saans

> **The AI reads this file first and updates it last, every session.** Keep it short, factual, and current. Newest entries at the top of each log.

**Last updated:** 2026-11-28 · **Current phase:** 2 · **Next task:** 2.2
**Submission attempts used:** 0 of 3

---

## 1. Phase checklist

| Phase | Status | Notes |
|---|---|---|
| 0. Repo, tooling, decisions | ☑ Done | CI run #5 (`d7c25f5`, 2026-11-27) green; all exit items verified |
| 1. Core engine: AQI and rules | ☑ Done | Tasks 1.1–1.5 done; `app/core` 100% cov; unverified constants logged in Section 7 |
| 2. Core engine: impact model and actions | ◐ In progress | Task 2.1 done |
| 3. Data layer | ☐ Not started | |
| 4. API and templates (no LLM) | ☐ Not started | |
| 5. LLM layer | ☐ Not started | |
| 6. Front end | ☐ Not started | |
| 7. Hardening and quality gates | ☐ Not started | |
| 7B. Final cleanup and security checkup | ☐ Not started | `/cleanup`, then `/security-audit` |
| 8. Docs and submission | ☐ Not started | |

Status values: ☐ Not started · ◐ In progress · ☑ Done (exit checklist fully ticked and confirmed by the human).

## 2. Acceptance criteria status (from `prd.md`)

| ID | Status | Evidence (test name or manual check) |
|---|---|---|
| AC-01 AQI boundaries | ◐ | `tests/unit/test_aqi.py`, `tests/property/test_aqi_properties.py` (estimated CPCB breakpoints, pending verification) |
| AC-02 Sensitivity shift and monotonicity | ☑ | `tests/unit/test_rules.py`, `tests/property/test_rules_properties.py` (250+ examples) |
| AC-03 Plan endpoint contents and latency | ☐ | |
| AC-04 Action fields and ordering | ☐ | |
| AC-05 Purifier never raises indoor PM | ☐ | |
| AC-06 What-if is engine only | ☐ | |
| AC-07 Snapshot fallback with a notice | ☐ | |
| AC-08 Template fallback with no LLM | ☐ | |
| AC-09 Number guard | ☐ | |
| AC-10 Q&A refusal and grounding | ☐ | |
| AC-11 Language toggle | ☐ | |
| AC-12 One-page print view | ☐ | |
| AC-20 Security | ☐ | |
| AC-21 Accessibility | ☐ | |
| AC-22 Efficiency budgets | ☐ | |
| AC-23 Coverage | ◐ | Phase 1: `app/core` 100.00% (309/309), overall 100.00% (317/317) |
| AC-24 Lint and types | ◐ | Phase 1: `ruff check`, `ruff format --check`, `mypy --strict app` pass |
| AC-25 Submission rules | ◐ | Phase 0: `repo_guard.py` passes (0.28 MB, `main` only) |
| AC-26 README | ☐ | |

## 3. Current task detail

- **Task:** 2.2
- **State:** not started
- **Blockers:** none
- **Next exact step:** populate `config/assumptions.yaml` with cited constants (or `verified: false` estimates logged in Section 7)

## 4. Decision log

Format: `D-NNN · date · decision · reason · alternatives rejected`. A decision that changes a doc must name the doc updated.

| ID | Date | Decision | Reason | Docs updated |
|---|---|---|---|---|
| D-001 | (setup) | Engine decides, LLM only explains | Testable logic, no hallucinated health advice | prd, architecture |
| D-002 | (setup) | No server database, no accounts in v1 | Health-adjacent inputs are never stored; simpler and safer | schema, prd |
| D-003 | (setup) | FastAPI plus Jinja2 plus vanilla JS, no build step | Small, fast, easy for evaluators to run | architecture |
| D-004 | (setup) | Open-Meteo for air data, with a bundled snapshot fallback | Free, no key, always runnable | architecture |
| D-005 | (setup) | LLM chain: Gemini → Groq → templates (two providers only) | Free tiers; two independent vendors plus templates give enough resilience for the expected traffic, with less to test and secure; verify in Phase 0 | architecture, prd |
| D-006 | (setup) | Almanac / printed-bulletin visual concept, with a haze skyline | Distinctive, and the data is the artwork | design |
| D-007 | (setup) | English and Hindi only | Inclusivity within scope | prd |
| D-008 | 2026-11-27 | Add `diy_box` ("DIY filter box") to purifier options on `/start` | Aligns onboarding with `PurifierLevel` in `schema.md` and What-if in `design.md` | flow |
| D-009 | 2026-11-27 | Rename request models in `architecture.md` section 11 to `PlanRequest`, `WhatIfRequest`, `AskRequest` | Aligns `architecture.md` with `schema.md` | architecture |
| D-010 | 2026-11-27 | `ErrorOut` inner error includes optional `retry_after_s: int | None`, set on `429` | Aligns `architecture.md` and `schema.md` with `flow.md` countdown | schema, architecture |
| D-011 | 2026-11-27 | File line limit is 300 for Python/JS, 400 for templates/CSS | Aligns `architecture.md` and `plan.md` 7B checklist with `rules.md` | architecture, plan |
| D-012 | 2026-11-27 | Keep 9 MB limit in repo guard as a 1 MB margin under the 10 MB rule | Prevents accidental submission bloat | architecture |
| D-013 | 2026-11-27 | Task 4.5 adds `templates_hi.json` + engine/API/action keys in `en.json`/`hi.json`; Phase 6 adds page/control keys together | Matches build order; keeps `en` and `hi` in sync | plan |
| D-014 | 2026-11-27 | `/api/ask` and `/api/whatif` recompute plan from request `profile` on `plan_cache` miss | Keeps both endpoints stateless across restarts/TTL expiry | architecture, schema |
| D-015 | 2026-11-27 | Replace `scripts/repo_guard.sh` with stdlib-only `scripts/repo_guard.py`; add `.gitattributes` with `* text=auto eol=lf` | Windows PowerShell compatibility and consistent LF line endings | architecture, plan, tracker |
| D-016 | 2026-11-27 | Repo was initialised locally on `main` and `origin` remote added instead of cloning an empty repo | Same end state (`https://github.com/Codernoob000/saans.git`) | tracker |
| D-017 | 2026-11-27 | Use Python 3.13.1 locally (`requires-python = ">=3.12"` in `pyproject.toml`) while targeting `py312` in ruff/mypy/CI | Python 3.13.1 is installed locally; keeps CI on 3.12 | tracker |
| D-018 | 2026-11-28 | AQI gap & edge rules: round concentrations half-up (`floor(x + 0.5)`), cap at 500, tie goes to `pm25`, document partial AQI (PM2.5+PM10 only) and estimated CPCB breakpoints (`380`/`510` Severe bounds) as `verified: false` | Preserves bracket endpoints without continuous-interval drift; avoids unverified constants | tracker, plan |
| D-019 | 2026-11-28 | Duplicate hours in the hourly list raise `DomainError` (Option A); the data layer must supply unique hours `0..23`. A ribbon spanning midnight would be a schema change | Keeps `windows.py` unambiguous and deterministic without silent deduplication | tracker |
| D-020 | 2026-11-28 | `trailing_24h_mean` uses strict Option A: `MIN_VALID_TRAILING_HOURS = 18` out of trailing 24 positions; fewer valid readings raise `DomainError` | Avoids misleading 24h AQI averages from sparse series | tracker |

## 5. Exact versions pinned (fill in Phase 0)

| Package | Version | Date checked |
|---|---|---|
| python | 3.13.1 (local) / 3.12 (CI target) | 2026-11-27 |
| fastapi | 0.165.0 | 2026-11-27 |
| uvicorn[standard] | 0.54.0 | 2026-11-27 |
| pydantic / pydantic-settings | 2.14.4 / 2.16.3 | 2026-11-27 |
| httpx | 0.29.0 | 2026-11-27 |
| jinja2 | 3.1.6 | 2026-11-27 |
| slowapi | 0.1.10 | 2026-11-27 |
| pyyaml | 6.0.4 | 2026-11-27 |
| cachetools | 8.0.3 | 2026-11-27 |
| pytest, pytest-asyncio, pytest-cov | 9.2.0, 1.5.0, 7.1.0 | 2026-11-27 |
| hypothesis, respx | 6.170.17, 0.23.1 | 2026-11-27 |
| ruff, mypy, types-PyYAML, types-cachetools | 0.17.6, 2.4.1, 6.0.12.20261122, 7.0.0.20260713 | 2026-11-27 |
| bandit, pip-audit | 1.9.4, 2.10.1 | 2026-11-27 |
| playwright, axe-playwright-python | 1.65.2, 0.1.9 | 2026-11-27 |

## 6. LLM providers (fill in Phase 0)

| Provider | Model chosen | Free-tier limits seen | Date checked | Smoke test passed |
|---|---|---|---|---|
| Gemini | `gemini-3.5-flash-lite` | Per-project RPM/TPM/RPD via AI Studio Rate Limit Dashboard (dynamic; `2.0`/`2.5-flash` deprecated) | 2026-11-27 | ☐ |
| Groq | `llama-3.3-70b-versatile` | 30 RPM, 1,000 RPD, 100,000 TPD (org-level) | 2026-11-27 | ☐ |

Open-Meteo terms checked `2026-11-27`: free tier is strictly non-commercial under CC BY 4.0 (requires attribution, provided in footer); limits < 10,000 calls/day, 5,000/hour, 600/min.

## 7. Assumptions to verify

Anything marked `verified: false` in `assumptions.yaml` is listed here. Before submission, each must be either verified with a source or labelled as an estimate in the UI and the README.

| Key | Current value | Source or "to verify" | Status |
|---|---|---|---|
| CPCB PM2.5 and PM10 breakpoints (entire table + Severe bounds 380 / 510) | `0–30, 31–60, 61–90, 91–120, 121–250, 251–380` (PM2.5); `0–50, 51–100, 101–250, 251–350, 351–430, 431–510` (PM10) | unverified, from memory (`verified: false`). Fetch attempts on `2026-11-28`: `https://app.cpcbccr.com/ccr_docs/About_AQI.pdf` (HTTP 200 HTML page, no numeric table/formula); `https://cpcb.nic.in/National-Air-Quality-Index/` (TLS/timeout); `https://pib.gov.in/newsite/PrintRelease.aspx?relid=110654` (HTTP 401). **Verify CPCB breakpoint table and Severe bounds against the official technical document; user to supply text.** | ☐ |
| indoor.penetration_factor | | | ☐ |
| indoor.deposition_rate | | | ☐ |
| indoor.air_exchange (closed / vented / open) | | | ☐ |
| indoor.diy_box_cadr | | | ☐ |
| commute.in_vehicle_ratio (per mode) | | | ☐ |
| commute.inhalation_rate (per mode) | | | ☐ |
| emissions.ef (per mode) | | | ☐ |
| cooking.source_rate (per fuel) | | | ☐ |
| action costs in ₹ (all, labelled as estimates) | | | ☐ |
| `thresholds.yaml` (`advice_matrix` and `mask_rules.min_effective_band`) | 6 bands × 4 activities; `mask_min_band: poor` | Project assumption (`verified: false`, pending review) | ☐ |
| `windows.py` (`WAKING_START_HOUR`, `WAKING_END_HOUR`, `min_len`) | `6`, `22`; `2` (play), `2` (commute), `1` (ventilation) | Project assumption (`verified: false`, pending review) | ☐ |
| Hourly AQI approximation (for `/method`) | Hourly readings scored with the same breakpoints as 24h AQI | Project assumption (`verified: false`; CPCB breakpoints are likely defined for 24-hour averages) | ☐ |
| `aqi.py` (`MIN_VALID_TRAILING_HOURS`) | `18` of trailing `24` positions | Project assumption (`verified: false`, pending review) | ☐ |

## 8. Known bugs

| ID | Found | Description | Severity | Status |
|---|---|---|---|---|
| B-001 | 2026-11-27 | CI failed before job startup (`jobs_count=0`) because `actions/setup-python` SHA `0d5721d...` did not exist; fixed by looking up `v5` (`a26af69...`) from GitHub API | High | fixed |
| B-002 | 2026-11-27 | CI failed before job startup (`jobs_count=0`) because `hashFiles()` was used in job-level `if:` (`repo-guard`, `a11y`); removed from `repo-guard`, moved to step-level `if:` on `a11y` with visible skip notice + Phase 7 task 7.7 to remove the skip | High | fixed |

Rule: a fixed bug stays in the table (status "fixed", with the commit and test name) until the final submission.

## 9. Parked ideas (out of scope for v1; do not build)

| Date | Idea | Why parked |
|---|---|---|
| | | |

## 10. Risks being watched

| Risk | Mitigation status |
|---|---|
| Free LLM tier changes or runs out | Chain plus templates (Phase 5) |
| Open-Meteo outage or terms change | Snapshot fallback (Phase 3) |
| Unverified constants shown as fact | Assumptions table and "estimate" labels (Phase 2 and 8) |
| Repo over 10 MB or more than one branch | `repo_guard.py` in CI (Phase 0), checklist (Phase 8) |
| Hindi copy quality | Review by a Hindi reader (Phase 4) |

## 11. Session log

Format: `date · phase.task · what was done · tests added · commands run and results · commit hash · next step`

| Date | Entry |
|---|---|
| 2026-11-28 | 2.1 · Implemented `app/core/assumptions.py` (`parse_assumptions`, `Assumptions`, `unverified_keys`), placeholder `config/assumptions.yaml`, unit + Hypothesis tests. Gate passed. Next: 2.2. |
| 2026-11-28 | Phase 1 gate · All 5 tasks (`1.1`–`1.5`) verified: `app/core` 100% cov, 6 Hypothesis properties (250 examples each), `ruff` & `mypy --strict` clean; unverified items logged in Section 7. Approved. |
| 2026-11-28 | 1.5 · Implemented `trailing_24h_mean` (`MIN_VALID_TRAILING_HOURS = 18`, Option A) in `app/core/aqi.py`, unit + Hypothesis tests, logged D-020. Gate passed. Ready for `/phase-gate`. |
| 2026-11-28 | 1.4 · Implemented `app/core/windows.py`, `tests/unit/test_windows.py`, `tests/property/test_windows_properties.py`; logged D-019 and window/hourly assumptions. Gate passed. Next: 1.5. |
| 2026-11-28 | 1.3 · Added `config/thresholds.yaml` (`verified: false`), `app/core/rules.py`, `tests/unit/test_rules.py`, and `tests/property/test_rules_properties.py`. Gate passed. Next: 1.4. |
| 2026-11-28 | 1.2 · Implemented `app/core/aqi.py` (`ESTIMATED_CPCB_BREAKPOINTS`, `verified: false`), `tests/unit/test_aqi.py`, `tests/property/test_aqi_properties.py`; logged D-018 and CPCB fetch/verification item. Gate passed. Next: 1.3. |
| 2026-11-27 | 1.1 · Implemented 12 domain enums, `DomainError`, and 11 Phase 1 frozen dataclasses in `app/core/models.py` with contract tests in `tests/unit/test_models.py`. Gate passed. Next: 1.2. |
| 2026-11-27 | Phase 0 gate · CI run #5 (`d7c25f5`, 2026-11-27) green on all 4 jobs; Phase 0 marked ☑ Done. Awaiting `APPROVED PHASE 1`. |
| 2026-11-27 | CI fix · Verified all 3 action SHAs via GitHub API, fixed `actions/setup-python` SHA (`a26af69be951a213d495a4c3e4e4022e16d87065 # v5`), added SHA-pinning rule to `rules.md`, logged `B-001`. |
| 2026-11-27 | 0.7 · Added `scripts/repo_guard.py` (stdlib-only) and `tests/unit/test_repo_guard.py`. Gate passed. Ready for Phase 0 exit gate. |
| 2026-11-27 | 0.6 · Verified Gemini (`gemini-3.5-flash-lite`), Groq (`llama-3.3-70b-versatile`), and Open-Meteo terms; created `config/providers.yaml` and `tests/unit/test_providers_config.py`. Gate passed. Next: 0.7. |
| 2026-11-27 | 0.5 · Added `.github/workflows/ci.yml` with SHA-pinned actions (ruff, mypy, pytest, bandit, pip-audit, gitleaks, repo-guard, a11y). Gate passed. Next: 0.6. |
| 2026-11-27 | 0.4 · Created `app/` package skeleton, directory placeholders, `/healthz` route, and `tests/api/test_healthz.py`. Gate passed. Next: 0.5. |
| 2026-11-27 | 0.3 · Created `pyproject.toml`, pinned `requirements.txt` and `requirements-dev.txt`, recorded versions + D-017 in `tracker.md`. Next: 0.4. |
| 2026-11-27 | 0.1–0.2 · Verified `main` branch, added `origin` remote, created `.gitignore` and `LICENSE`, logged D-016, marked 0.1 and 0.2 done. Next: 0.3. |
| (first session) | Docs written: prd, flow, design, architecture, schema, rules, plan, tracker. Next: Phase 0, task 0.1. |

## 12. Pre-submission gate (copy of `plan.md` 8.4; tick on the final run)

- [ ] One local and one remote branch, both `main`
- [ ] `du -sh .git .` under 10 MB
- [ ] The repo is public (checked logged out)
- [ ] `gitleaks` is clean on the full history
- [ ] CI is green on the latest commit
- [ ] A clean-clone run works from the README alone
- [ ] The README has: vertical, approach and logic, how it works, assumptions
- [ ] Phase 7B done: `/cleanup` and `/security-audit` finished, every audit row PASS, accepted risks recorded
- [ ] Attempt number recorded above
