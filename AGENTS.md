# AGENTS.md: Saans (always-on project rules)

Project: **Saans**, an Urban Air Quality Assistant (FastAPI + vanilla JS). The engine decides; the LLM only explains. Full protocol: `docs/MASTER_PROMPT.md`.

## Where things are

Docs named without a folder in other docs live as follows:

| File | Location |
|---|---|
| `rules.md`, `tracker.md` | repo root |
| `prd.md`, `flow.md`, `design.md`, `architecture.md`, `schema.md`, `plan.md` | `docs/` |

Open these on demand with your file tools. Do not load them all at once.

## Every session, in this order

1. Read `tracker.md`, then the current phase in `docs/plan.md`, then `rules.md`.
2. State: current phase, current task id, the docs you will consult, the files you will touch, the acceptance criteria covered.
3. Wait for my approval of your Plan before editing code.
4. Work on **one task** only. Tests first. Then code.
5. Run the gate: `ruff check . && ruff format --check . && mypy --strict app && pytest`. Paste the real output.
6. Update `tracker.md`, commit to `main`, stop.

## Which doc to open for which work

| Work | Open |
|---|---|
| Scope question ("should we build X?") | `docs/prd.md` sections 4 and 5 |
| `app/core`, config YAML | `docs/architecture.md` sections 6 and 7, `docs/schema.md` sections 1 to 3 and 6 |
| API, middleware, caching | `docs/architecture.md` sections 9 to 11, `docs/schema.md` sections 2 and 3 |
| LLM, guard, Q&A | `docs/architecture.md` section 8, `docs/schema.md` (`NarrationOut`, `AnswerOut`) |
| Templates, CSS, JS | `docs/design.md` (all), the relevant screen in `docs/flow.md`, `docs/schema.md` section 4 |
| Security | `docs/architecture.md` section 10, `rules.md` section 4 |
| Tests | `rules.md` section 8, the matching AC in `docs/prd.md` |
| Git, size, submission | `rules.md` section 9, `docs/plan.md` task 8.4 |

## Non-negotiable

- One branch: `main`. Never create another. Repo under 10 MB. Never commit secrets.
- Never refactor working code, add a dependency, add a route or screen, or change a design token or API contract without my written approval and a decision entry in `tracker.md`.
- Never invent a constant, citation or breakpoint. Unknown means `verified: false` plus a `tracker.md` entry.
- Never let the LLM compute numbers or decide safety. Never bypass the number guard.
- Never claim a check passed without running it and showing the output.
- If docs conflict or something is unclear, stop and ask.
- Do not start the next phase until I say `APPROVED PHASE N`.

## Workflows (slash commands)

`/start-session` · `/build-task <id>` · `/fix-bug` · `/phase-gate` · `/end-session` · `/cleanup` · `/security-audit` · `/pre-submit`

Deleting files is allowed only through `/cleanup`, and only after I approve the deletion list.
