# /cleanup

Final cleanup and code-quality pass, run after Phase 7 is approved and before the README (Phase 8). Inventory first, propose, wait for my approval, then delete. **Never delete anything without my approval.** Never change behaviour; this workflow only removes things and fixes standards violations.

## Steps

1. **Freeze.** Confirm in `tracker.md` that Phases 0 to 7 are done and approved. Run `git status` and `git branch -a`; the tree must be clean and only `main` may exist. No new features from here on.

2. **Inventory.** Run:
   - `git ls-files`
   - `git ls-files -z | xargs -0 du -k | sort -rn | head -30`
   - `git status --ignored --short`
   - `du -sh .git .`

3. **Bucket A: files that must never be tracked.** Find any of these tracked or present: `.env`, `.venv`, `__pycache__`, `*.pyc`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.coverage`, `coverage.xml`, `htmlcov`, `node_modules`, `playwright-report`, `test-results`, `.DS_Store`, `*.log`, `*.egg-info`, `dist`, `build`, `.idea`, `.vscode`, scratch or temp files, duplicate or old snapshots, screenshots over 150 KB, font files the CSS does not load. Plan to remove them with `git rm --cached` or `git rm`, and to add the patterns to `.gitignore`.

4. **Bucket B: dead code.**
   - `ruff check --select F401,F841,ERA001 .` (unused imports and variables, commented-out code)
   - One-off, without adding it to the dependencies: `pipx run vulture app --min-confidence 80` (ask me before running anything that installs software)
   - `grep -rnE "print\(|breakpoint\(|pdb|console\.log|debugger" app`
   - `grep -rnE "TODO|FIXME|XXX" .` (each must have a `tracker.md` id, otherwise report it)
   - Functions, classes, and modules that nothing imports or calls

5. **Bucket C: unused assets, config, and dependencies.**
   - i18n keys in `en.json` and `hi.json` that no template or script references, and keys that exist in one language but not the other
   - CSS selectors with no matching markup; JS exports that nothing imports
   - Entries in `config/assumptions.yaml`, `actions.yaml`, `thresholds.yaml` that no code reads
   - Packages in `requirements*.txt` that nothing imports (compare imports against requirements; or one-off `pipx run deptry .` with my approval)
   - Any package on the forbidden list in `rules.md` section 5

6. **Bucket D: process files.** Present a table of `tracker.md`, `rules.md`, `AGENTS.md`, `docs/MASTER_PROMPT.md`, `.agents/`, and each file in `docs/`, with a keep or remove recommendation and a reason. Default recommendation: keep `docs/prd.md`, `architecture.md`, `schema.md`, `design.md`, `flow.md` (they support problem-alignment scoring); remove `tracker.md`, `docs/MASTER_PROMPT.md` and `.agents/`; ask me about `rules.md`, `plan.md`, and `AGENTS.md`. **I decide.**

7. **Standards audit** (report only; fixes need my approval because `rules.md` forbids unrequested refactors):
   - Files over 300 lines: `find app tests -name "*.py" | xargs wc -l | awk '$1>300'`
   - Complexity and size: `ruff check --select C901,PLR0912,PLR0913,PLR0915 --config "lint.mccabe.max-complexity=10" app`
   - `mypy --strict app` with zero errors; list every `Any` and `type: ignore` with its justification
   - Public functions in `app/core` missing a docstring or units
   - Magic numbers outside `config/` and named constants
   - Tests: `grep -rnE "skip|xfail|pytest.mark.skip" tests`; tests without assertions; coverage on `app/core` (≥ 90 percent) and overall (≥ 85 percent)
   - No hard-coded user-facing strings or colours (compare against `design.md` tokens)

8. **Proposal.** Give me one table: path or finding, bucket, reason, risk of removal, and the verification you will run. **Stop and wait for my approval.**

9. **Execute the approved items.** One commit per bucket so each is reversible. Use `git rm` for deletions. Do not refactor logic while deleting.

10. **Verify after every commit:**
    - `ruff check . && ruff format --check . && mypy --strict app && pytest --cov`
    - Start the app with `FORCE_SNAPSHOT=true FORCE_TEMPLATES=true`, load `/start` and `/`, build a plan, switch to Hindi, open `/sheet` and `/method`
    - Run the axe check

11. **History check.** Run `git count-objects -vH` and list the largest blobs ever committed: `git rev-list --objects --all | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' | sort -k3 -n -r | head -10`. Deleting a file does not shrink `.git`. If `.git` is over 5 MB, or a large or secret file exists in history, report it. A history rewrite and force-push is a hard stop and needs my explicit approval.

12. **Links.** Grep the README and docs for every removed filename; fix broken links and make sure any file tree shown in the README matches reality.

13. **Record.** Update `tracker.md` (what was removed, what was kept and why, standards violations found, and what remains), commit, `git push origin main`, confirm `git branch -a`. Stop.
