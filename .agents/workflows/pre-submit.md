# /pre-submit

Final disqualification check before each of the (maximum 3) submission attempts. Report results; do not fix anything without my approval.

## Steps

0. **Prerequisites.** Confirm in `tracker.md` that `/cleanup` and `/security-audit` (Phase 7B) finished with every row PASS. If not, stop and tell me.
1. **Branches.** Run `git branch -a`. Expect exactly `main` and `remotes/origin/main`. Report anything else.
2. **Size.** Run `du -sh .git .` and list files over 500 KB. The repo must be under 10 MB.
3. **Secrets.** Run `gitleaks detect` across the full history. Check that `.env` is git-ignored and `.env.example` has no real values.
4. **Quality gates.** Run `ruff check . && ruff format --check . && mypy --strict app && pytest --cov`. Run `bandit -r app` and `pip-audit -r requirements.txt`. Report coverage for `app/core` and overall.
5. **Clean-clone test.** Clone the repo into a fresh temporary folder. Following **only** `README.md`, install, run the app with no keys, load `/start` and `/`, and run the tests. Report every place the README was wrong or incomplete.
6. **Accessibility and performance.** Run the axe check on every page, and report Lighthouse mobile scores if available.
7. **Acceptance criteria.** Walk AC-01 to AC-26 in `docs/prd.md` and `tracker.md`. List any without evidence.
8. **Dead-end audit.** Walk the checklist in `docs/flow.md` section 13.
9. **README.** Confirm it covers the chosen vertical, approach and logic, how it works, assumptions and limitations, run and test steps, security and accessibility notes, and the "not medical advice" statement.
10. **Assumptions.** List every constant with `verified: false`. Confirm each is labelled an estimate in the UI and the README.
11. **Visibility.** I will confirm myself that the repo is public in a logged-out browser window. Remind me to do it.
12. Produce a PASS/FAIL table for all of the above, plus the attempt number to record in `tracker.md`. **Stop.** Do not push or submit.
