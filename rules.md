# AI Rules & Guardrails: Saans

You are the coding assistant on this repo. These rules override convenience. If a rule blocks you, **stop and ask**; do not work around it. Copy this file to `.cursorrules` / `CLAUDE.md` / your platform's rules file if it uses one.

---

## 0. Session protocol

1. **Start of every session:** read `tracker.md`, then `plan.md` (current phase only), then the docs relevant to the task (`prd.md`, `flow.md`, `design.md`, `architecture.md`, `schema.md`). Say which phase and task you are on.
2. Work on **one task of one phase** at a time. Do not start the next phase until the current phase's exit checklist in `plan.md` is fully ticked and the human confirms.
3. **End of every session:** update `tracker.md` (done, decisions, bugs, next step) and commit. Do this even if the session was short.
4. If a requirement is unclear or conflicts with a doc, **ask**. Do not guess, and do not silently pick one.
5. If the task needs something outside `prd.md` section 4 (MVP scope), refuse it and record it in `tracker.md` under "Parked ideas".

## 1. Scope and change control

- Build only what the docs specify. No extra routes, pages, features, config options, or dependencies.
- **Never refactor, rename, reformat, or "improve" working code without explicit permission.** Fix only what the task requires. Unrelated cleanup goes in `tracker.md` as a suggestion.
- **Never change** design tokens, component styles, the route map, API contracts, or the data schema without a decision entry in `tracker.md` approved by the human, and the matching doc updated in the same commit.
- Do not delete or weaken tests to make them pass. If a test is wrong, explain why and ask.
- Do not touch files outside the task's scope. List the files you plan to change before editing, when more than three are involved.

## 2. Code limits

| Limit | Value |
|---|---|
| Max lines per file | 300 (templates and CSS: 400) |
| Max lines per function | 40 |
| Max function parameters | 5 (use a model or dataclass beyond that) |
| Max cyclomatic complexity | 10 (ruff `C901`) |
| Max nesting depth | 3 |
| Line length | 100 |

- Type hints on every function, parameter, and return. `mypy --strict` must pass. No `Any` unless justified with a comment.
- Docstrings explain **why** and the units/assumptions, not what. Every public function in `app/core` states its units.
- No dead code, commented-out code, or unused imports. No `TODO` without a matching `tracker.md` entry (`# TODO(T-012): …`).
- Names: descriptive, no abbreviations except standard ones (`aqi`, `pm25`, `cadr`). Units in names for numbers (`distance_km`, `cost_inr`, `rate_per_h`).
- No magic numbers in code. Constants for domain values come from `config/*.yaml`; others become named module constants.
- Pure functions in `app/core`. No I/O, global state, randomness, or `datetime.now()` there; take `now` as a parameter.

## 3. Error handling

- Validate at the boundary (Pydantic). Inside `core`, assume valid types but still guard domain invariants with explicit exceptions (`DomainError` subclasses).
- Never use a bare `except:` or `except Exception: pass`. Catch specific exceptions, and either handle meaningfully or re-raise with context (`raise X from err`).
- External calls: timeouts always set; failures degrade gracefully per `architecture.md` (snapshot for air data, next provider then templates for the LLM). The user never sees a raw exception.
- API errors use the `ErrorOut` shape with a request id. No stack traces or internals in responses.
- Fail fast on invalid config at startup.
- Log at the correct level with structured fields; never log secrets, profiles, prompts, LLM outputs, or precise coordinates.

## 4. Security rules

- Secrets only via environment variables. Never hard-code, print, log, commit, or echo keys. `.env` is git-ignored; only `.env.example` (empty values) is committed.
- Never construct URLs from user input. Outbound hosts are allow-listed in config.
- Never render user or LLM text as HTML. Use Jinja autoescape and `textContent`. Never use `innerHTML`, `eval`, `new Function`, or `document.write`.
- No inline `<script>`, inline event handlers, or inline `style=""` attributes (strict CSP).
- `yaml.safe_load` only. No `pickle`, `shell=True`, `os.system`, or dynamic imports from input.
- Treat all LLM output as untrusted: schema-validate, number-guard, and length-cap before use.
- Do not add a dependency without approval. Never loosen the CSP, rate limits, or validation bounds to make something work.

## 5. Dependency rules

**Allowed:** exactly the packages in `architecture.md` section 3 at the pinned versions.
**Forbidden:** `requests`, `pandas`, `numpy`, `scikit-learn`, `langchain`, `llama-index`, any ORM or database driver, `flask`, `django`, any front-end framework or bundler, Tailwind, Bootstrap, jQuery, CDN-loaded scripts, styles, or fonts, analytics or tracking code, and any package that needs a build step at runtime.
Adding any package requires a `tracker.md` decision entry and human approval.

## 6. Front-end rules

- Vanilla ES modules, no framework, no build step, no `npm` in runtime. JS ≤ 20 KB total, CSS ≤ 25 KB.
- Use only the tokens and components in `design.md`. No new colours, fonts, radii, shadows, or spacing values. If something is missing, ask for a design decision.
- Follow `flow.md` exactly: every state and control listed must exist; do not add routes or screens.
- Accessibility is part of "done": semantic HTML, labels, focus order, `aria-live` updates, `lang` attributes, keyboard operation, no colour-only meaning.
- Strings go through i18n files. No hard-coded user-facing text in JS or templates, and both `en` and `hi` keys are added together.
- **Copy rules:** no emoji, no exclamation marks, and none of the banned phrases listed in `design.md` section 1. Specific, calm sentences.

## 7. Truthfulness and domain rules (this is health-adjacent)

- **The engine decides; the LLM explains.** Never let the LLM compute a number, choose a band, or decide safety. Never bypass the number guard.
- **Never invent** a constant, citation, URL, statistic, or breakpoint. If you don't have a verified source, set `verified: false`, label the figure an estimate in the UI, and log it in `tracker.md` under "Assumptions to verify".
- Keep the disclaimer ("Not medical advice") on every plan, the fridge sheet, and `/method`.
- Do not write diagnostic, treatment, or medication language anywhere.
- Never claim a number is exact when it is a model estimate; show units and the word "estimate" where appropriate.

## 8. Testing rules

- Write tests **with** each unit of code, in the same change. A feature isn't done without them.
- `app/core`: table-driven boundary tests plus Hypothesis property tests (monotonicity, non-negativity, purifier never raises indoor PM).
- Network and LLM calls are always mocked (`respx`) in tests. No test may need a real key or internet.
- Coverage ≥ 90 percent on `app/core`, ≥ 85 percent overall. Do not lower the threshold.
- Run before every commit: `ruff check . && ruff format --check . && mypy --strict app && pytest`. Fix failures; do not skip hooks or checks.
- Bug fix = a failing test first, then the fix.

## 9. Git and repo rules (submission-critical)

- **One branch only: `main`.** Never create, push, or leave another branch (no feature branches, no tags that create refs of concern). Before any push, run `git branch -a` and confirm only `main` and `remotes/origin/main` appear.
- Commit small and often, with imperative messages (`Add CPCB sub-index calculation`). Push after each completed task.
- **Repo size < 10 MB.** No binaries beyond the WOFF2 fonts; no screenshots above 150 KB (WebP only); no virtualenvs, caches, coverage output, or node_modules. Run `du -sh .git .` before submission-related pushes.
- Never commit secrets. Run `gitleaks` before pushing if configured. If a secret is ever committed, **stop and tell the human**; rotating the key is not enough, because history must be rewritten.
- Do not rewrite history on `main` except to remove a leaked secret, with human approval.
- Never commit generated or large data files; the only data file is `data/snapshot_delhi.json` (< 50 KB).
- Pin GitHub Actions only to SHAs looked up from the GitHub API for the intended tag. Never write a SHA from memory.

## 10. Communication rules

- Before coding a task: state the plan in ≤ 5 bullets and the files you'll touch.
- After coding: summarise what changed, what tests were added, and the commands you ran with results. Report failures honestly; never claim something passes without running it.
- If you are uncertain about a fact (a library API, a CPCB value, a free-tier limit), say so and verify it rather than guessing.
- Keep answers short and concrete. No filler.

## 11. Quick "never" list

Never: refactor unasked · add a dependency · add a route or screen · hard-code a colour or string · log personal data · commit a secret · create a second branch · invent a number or a source · let the LLM decide safety · skip tests · use `innerHTML` · weaken the CSP · exceed the file or function limits · start the next phase uninvited.
