# /phase-gate

Run at the end of a phase. It proves the exit checklist with evidence and then stops for my approval.

## Steps

1. Open the current phase in `docs/plan.md`. List every task and every exit-checklist item.
2. For each task, confirm it is marked done in `tracker.md`. Report any that are not.
3. For each exit-checklist item, give evidence: a test name, a command with its real output, or a screenshot. No evidence means the item is not ticked.
4. Run the full gate: `ruff check . && ruff format --check . && mypy --strict app && pytest --cov`. Report coverage for `app/core` and overall.
5. From Phase 3 onward, also run `bandit -r app` and `pip-audit -r requirements.txt`. From Phase 6 onward, also run the axe check and the contrast test.
6. Update the acceptance-criteria table in `tracker.md` for every AC this phase affects. Link the evidence.
7. Check that every `verified: false` constant added in this phase appears under "Assumptions to verify".
8. Run `git branch -a` and `du -sh .git .`. Report both.
9. Mark the phase as done in `tracker.md` **only if every item has evidence**. Otherwise list what is missing.
10. **Stop.** Do not start the next phase until I reply `APPROVED PHASE N`.
