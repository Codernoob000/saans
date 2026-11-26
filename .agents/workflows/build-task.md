# /build-task <id>

Build exactly one task from `docs/plan.md` (for example `/build-task 1.2`), tests first, with an approval gate before any code.

## Steps

1. **Orient.** Find task `<id>` in `docs/plan.md`. Confirm it belongs to the current phase in `tracker.md` and that every earlier task in the phase is done. If not, stop and tell me.
2. **Read** the documents the routing table in `AGENTS.md` assigns to this kind of work, plus `rules.md`. Note which acceptance criteria (AC-xx) the task covers.
3. **Plan artifact.** List: files to create or change and why, tests to write first, commands to run, risks, and open questions. Flag anything that touches a hard stop in `docs/MASTER_PROMPT.md` section 6. **Stop and wait for my approval.**
4. **Tests first.** Write the tests. Run them and show that they fail for the right reason, where practical.
5. **Implement** the smallest change that makes them pass. Touch only the approved files. Keep to the `rules.md` limits.
6. **Verify.** Run `ruff check . && ruff format --check . && mypy --strict app && pytest`. If it is a UI task, also check the browser at 320, 768, and 1280 px, light and dark, English and Hindi, keyboard-only, and attach screenshots.
7. **Walkthrough artifact.** Report what changed, the tests added, the exact commands with real output, and any deviation from the docs.
8. **Record.** Update `tracker.md`: task state, decisions, bugs, assumptions to verify, and the next task. Commit with an imperative message and `git push origin main`. Confirm with `git branch -a` that only `main` exists.
9. **Stop.** Do not begin the next task.

## If something fails

Do not skip, delete, or weaken tests. Fix the cause, or stop and ask. Never report a check as passing unless you ran it in this session.
