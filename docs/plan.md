# Phased Implementation Plan: Saans

**Build one phase at a time.** Never ask the AI to build the whole app in one prompt. Each phase ends with an exit checklist; the human confirms before the next phase starts. Update `tracker.md` at the end of every session.

Order logic: **foundations → pure engine (tests first) → data → API → LLM → UI → hardening → submission.** The engine is the product's core and the highest-scoring part, so it is built and proven before any UI exists.

---

## How to run each session

Paste this at the start of every AI session:

> Read `tracker.md`, `rules.md`, and the section of `plan.md` for the current phase. Tell me the phase, the next unchecked task, and the files you will touch. Do only that task, with tests. Then update `tracker.md`.

---

## Phase 0: Repo, tooling, and decisions

**Goal:** a clean, empty, CI-green skeleton on `main`.

Tasks
- [x] 0.1 Create the public GitHub repo; clone it; the only branch is `main`.
- [x] 0.2 Add the docs (`docs/*.md`), `rules.md`, `tracker.md`, `LICENSE`, `.gitignore`, `.gitattributes`.
- [x] 0.3 `pyproject.toml` (ruff, mypy strict, pytest config) and resolve and pin dependencies from `architecture.md` section 3 into `requirements*.txt`; record exact versions in `tracker.md`.
- [x] 0.4 Create the folder structure with empty modules and `__init__.py` files; a `/healthz` route only.
- [x] 0.5 `.github/workflows/ci.yml` (ruff, mypy, pytest, bandit, pip-audit, gitleaks, repo guard script).
- [x] 0.6 Verify the free-tier limits and model names for the LLM chain; fill `config/providers.yaml`. Re-check the Open-Meteo terms.
- [x] 0.7 `scripts/repo_guard.py` (standard library only: size, branch count, files over 500 KB).

Exit checklist
- [x] CI is green on `main`; `GET /healthz` works locally. (CI run `#5` on `d7c25f5`, `2026-11-27`; local `GET /healthz` `200 {"status":"ok"}`)
- [x] `git branch -a` shows only `main`.
- [x] Pinned versions and provider choices are logged in `tracker.md`.

---

## Phase 1: Core engine, part 1 (AQI and rules), tests first

**Goal:** trustworthy air-quality maths and the safety logic.

Tasks
- [x] 1.1 `core/models.py`: enums and domain dataclasses (`schema.md` section 1).
- [x] 1.2 `core/aqi.py`: estimated CPCB breakpoints, pending verification (source status and assumptions recorded in `tracker.md`), sub-index, AQI, band. Table-driven tests at every boundary.
- [x] 1.3 `config/thresholds.yaml` and `core/rules.py`: the sensitivity shift, effective band, advice matrix (band × activity). Property test: monotonicity.
- [x] 1.4 `core/windows.py`: hour ranking and the best contiguous window, with tests for edge cases (all bad, all good, window at the day's end).
- [x] 1.5 Trailing 24 h mean helper, with tests for short or missing series.

Exit checklist
- [x] Coverage of `app/core` ≥ 90 percent; `mypy --strict` clean. (`app/core` 100.00%, 309/309 stmts; `mypy --strict app` 0 issues across 24 files)
- [x] Breakpoint source recorded in `tracker.md`. (recorded as unverified, from memory, `verified: false`; fetch attempts and failures logged; pending verification against the official CPCB document)
- [x] Property tests pass over 200+ generated examples (`test_aqi_properties.py`, `test_rules_properties.py`, `test_windows_properties.py`: 250 examples each, all passed).

---

## Phase 2: Core engine, part 2 (impact model and actions)

**Goal:** every recommendation has a number with a formula.

Tasks
- [ ] 2.1 `config/assumptions.yaml` loader and validator (required keys; the loader test).
- [ ] 2.2 Fill assumptions with **cited** values (penetration, deposition, air exchange rates, the DIY box CADR, in-vehicle factors, inhalation rates, emission factors, cooking source rates). Anything unverifiable gets `verified: false` and an entry under "Assumptions to verify" in `tracker.md`.
- [ ] 2.3 `core/indoor.py` with tests (units, limits as CADR → ∞, CADR = 0 baseline) and a property test (a bigger CADR never raises `C_in`).
- [ ] 2.4 `core/exposure.py` and `core/emissions.py` with tests.
- [ ] 2.5 `config/actions.yaml` and `core/actions.py`: build, score, filter on preconditions and ranking per `architecture.md` section 7. Tests for ordering, the budget grouping, and determinism.
- [ ] 2.6 `core/plan.py`: assemble the engine plan (no narration yet) and a fingerprint (canonical JSON hash).

Exit checklist
- [ ] A sample profile produces a full engine plan object in a unit test.
- [ ] Every constant used traces to `assumptions.yaml`.
- [ ] Coverage of `core` ≥ 90 percent.

---

## Phase 3: Data layer

**Goal:** real air data with a guaranteed fallback.

Tasks
- [ ] 3.1 `data/snapshot_delhi.json` from a real Open-Meteo capture (72 hourly rows, with the capture date).
- [ ] 3.2 `services/airdata.py`: the httpx client, timeouts, one retry, parsing into the domain series, a TTL cache, and the snapshot fallback with a `data_source` flag.
- [ ] 3.3 `FORCE_SNAPSHOT` setting honoured.
- [ ] 3.4 Geocoding service plus the preset cities fallback.
- [ ] 3.5 `respx` tests: success, timeout, 5xx, malformed JSON, and missing hours (each falls back safely).

Exit checklist
- [ ] With the network blocked, the plan still builds from the snapshot.
- [ ] No test touches the real network.

---

## Phase 4: API and templates (without the LLM)

**Goal:** a working plan endpoint with template narration.

Tasks
- [ ] 4.1 `api/schemas.py` per `schema.md`; `api/errors.py` (the error shape and request id).
- [ ] 4.2 Security middleware: headers, rate limits, the body size cap; tests that assert each header and limit.
- [ ] 4.3 `services/plan_builder.py` orchestrating air data and the engine and the **template narrator** (`i18n/templates_*.json`, English first).
- [ ] 4.4 `POST /api/plan`, `POST /api/whatif`, `GET /api/geocode` with contract tests (valid, invalid, boundary values, 413, 429).
- [ ] 4.5 Hindi templates (`templates_hi.json`) plus `en.json` and `hi.json` keys for the engine, API, and actions (reviewed by a Hindi reader if possible). Keys are always added to `en.json` and `hi.json` together.

Exit checklist
- [ ] `curl` the plan endpoint with a sample profile and get a valid `PlanOut` in both languages.
- [ ] A 422 is returned for every invalid-field case in the contract tests.
- [ ] The snapshot works with no key set.

---

## Phase 5: LLM layer

**Goal:** personalised narration and grounded Q&A that can't go wrong.

Tasks
- [ ] 5.1 `services/guard.py`: number extraction (Devanagari and Indian grouping aware), the allowed-set builder, and the injection pre-filter. Heavy unit tests, including adversarial strings.
- [ ] 5.2 `services/llm.py`: the `OpenAICompatProvider`, the chain with fall-through, JSON validation, caching.
- [ ] 5.3 Narrator integration into `plan_builder`: any failure leads to templates, with `narration_mode` set.
- [ ] 5.4 `POST /api/ask`: the context from the plan cache, the 3-turn cap, the refusal path, and template-mode keyword answers.
- [ ] 5.5 Mocked provider tests: success, rate limit then fallback, invalid JSON, a guard rejection, an injected number, an off-topic question, a prompt-injection attempt.
- [ ] 5.6 One manual smoke test with a real key (record the result, never the key, in `tracker.md`).

Exit checklist
- [ ] With no keys, the app behaves identically except `narration_mode: template`.
- [ ] Guard tests prove an extra number is always rejected.
- [ ] Logs contain no prompts or outputs.

---

## Phase 6: Front end

**Goal:** the bulletin, designed per `design.md` and wired per `flow.md`. Build in this order, one screen at a time. Add page and control i18n keys to `en.json` and `hi.json` together as each screen is built.

Tasks
- [ ] 6.1 `saans.css` tokens, base, layout, and components; fonts (subset to the limits in `design.md`). A page shell with the masthead, skip link, and footer.
- [ ] 6.2 Haze skyline SVG macro; the contrast test script.
- [ ] 6.3 `/start` onboarding: fieldsets, validation, the location combobox, storage, "use sample data", and "clear my data".
- [ ] 6.4 `/` bulletin: verdict, why line, and states (loading, success, sample, error, rate limit).
- [ ] 6.5 Hourly ribbon (patterns, keyboard model, table toggle).
- [ ] 6.6 Actions list and the impact summary.
- [ ] 6.7 What-if controls (debounced, `aria-live`, reset, save).
- [ ] 6.8 Ask panel (all states).
- [ ] 6.9 Language toggle (EN/हिन्दी) end to end.
- [ ] 6.10 `/sheet` print layout (one A4 page), `/method` (rendered from `assumptions.yaml`), 404/500 pages.
- [ ] 6.11 Walk the dead-end audit in `flow.md` section 13.

Exit checklist
- [ ] Every state in `flow.md` has been reached at least once.
- [ ] Light, dark, 320 px, 1280 px, and Hindi all checked.
- [ ] Page weight and JS/CSS budgets are met.

---

## Phase 7: Hardening and quality gates

**Goal:** score on security, accessibility, efficiency, and testing.

Tasks
- [ ] 7.1 Playwright and axe on every page and state in CI; fix all serious and critical issues; a keyboard-only walkthrough.
- [ ] 7.2 Lighthouse (mobile): Performance ≥ 90, Accessibility 100, Best Practices ≥ 95; fix what's cheap.
- [ ] 7.3 Security review: headers verified against the live app, rate limits, an input fuzz pass (Hypothesis on request models), `bandit`, `pip-audit`, `gitleaks` on the full history.
- [ ] 7.4 Coverage gap pass; add missing tests (not padding).
- [ ] 7.5 `ruff`, `mypy --strict`, file/function length audit against `rules.md`.
- [ ] 7.6 A real-world sanity check of three sample cities against a public AQI source; record the differences and reasons in the README limitations.
- [ ] 7.7 Remove the `hashFiles` skip from the `a11y` job in `.github/workflows/ci.yml` so the axe check is mandatory.

Exit checklist
- [ ] All of the `prd.md` acceptance criteria AC-01 to AC-26 are checked off in `tracker.md`.

---

## Phase 7B: Final cleanup and security checkup

**Goal:** the repo contains only what belongs in it, meets every standard in `rules.md`, and passes a full security audit. Run after Phase 7 is approved and before the README. No new features.

Tasks
- [ ] 7B.1 Feature freeze: confirm Phases 0 to 7 are approved in `tracker.md`.
- [ ] 7B.2 `/cleanup` inventory: never-tracked files, dead code, unused assets, config and dependencies, and the decision on process files (`tracker.md`, `rules.md`, `AGENTS.md`, `docs/MASTER_PROMPT.md`, `.agents/`). **The owner approves the deletion list before anything is removed.**
- [ ] 7B.3 Execute the approved removals, one commit per bucket, with the gate re-run after each.
- [ ] 7B.4 Standards audit: file and function limits, complexity, typing, docstrings, magic numbers, test quality, and coverage.
- [ ] 7B.5 `/security-audit` (read-only): static analysis, secrets in history, live checks S01 to S20, and the repo and pipeline checks.
- [ ] 7B.6 Fix findings test-first, one per commit; re-run `/security-audit` until every row is PASS.
- [ ] 7B.7 History check: `.git` size, largest blobs, and any secret ever committed. A rewrite needs explicit owner approval.
- [ ] 7B.8 Final regression: the full gate, the axe check, a Lighthouse run, and a no-keys boot, so the removals broke nothing.

Exit checklist
- [ ] No Bucket A file is tracked, and `.gitignore` covers them.
- [ ] No unused imports, dead code, unused dependencies, or unreferenced i18n and config entries remain.
- [ ] No file over 300 lines (templates and CSS: 400), no function over 40 lines, complexity ≤ 10, and `mypy --strict` is clean.
- [ ] `/security-audit` shows all PASS, with accepted risks (if any) recorded in `tracker.md`.
- [ ] `.git` is under 5 MB; `gitleaks` is clean on the full history.
- [ ] The README and docs contain no links to removed files.

---

## Phase 8: Docs and submission

**Goal:** a submission that cannot be disqualified on a technicality.

Tasks
- [ ] 8.1 `README.md`: chosen vertical and persona; problem-to-feature mapping; architecture diagram; decision logic; formulas with sources; assumptions and limitations; run, test, and deploy; security notes; accessibility notes; the "not medical advice" statement; at most two WebP screenshots (≤ 150 KB each).
- [ ] 8.2 `.env.example` is complete and has no real values.
- [ ] 8.3 **Clean-clone test:** clone into a fresh folder, follow only the README, run the app (with no keys), and run the tests.
- [ ] 8.4 Pre-submission checks, all ticked:
  - [ ] `git branch -a` shows exactly one local and one remote branch (`main`)
  - [ ] `du -sh .git .` is under 10 MB (aim for under 5)
  - [ ] The repo is **public** (check in a logged-out browser window)
  - [ ] `gitleaks detect` is clean on the full history
  - [ ] CI is green on the latest commit
  - [ ] The README renders correctly on GitHub
  - [ ] Phase 7B is complete: `/cleanup` and `/security-audit` finished with every row PASS
- [ ] 8.5 Submit. Record the attempt number in `tracker.md` (**3 attempts maximum**). Don't push after submitting unless fixing a disqualifying issue.

---

## Time-boxing guide

| Phase | Share of effort |
|---|---|
| 0 | 5% |
| 1–2 | 25% |
| 3–4 | 15% |
| 5 | 10% |
| 6 | 25% |
| 7 and 7B | 10% |
| 8 | 10% |

If time runs short, cut in this order (and log it in `tracker.md`): Q&A chat (F9) → Hindi narration via the LLM (keep the UI strings) → the print sheet polish → extra actions. **Never cut:** the engine tests, the number guard, the fallback paths, accessibility, or the README.

## Reusable prompt templates

**Start a task:** "Phase X, task X.Y from `plan.md`. Follow `rules.md`. List the files you'll touch, write the tests first, then the code. Don't touch anything else."

**Fix a bug:** "Bug: <what you saw>. Write a failing test that reproduces it, then the smallest fix. Don't refactor. Add it to `tracker.md` Known bugs and mark it fixed."

**End a session:** "Update `tracker.md`: tasks completed, decisions made (with reasons), bugs found, assumptions to verify, and the exact next task. Then commit and push to `main`."
