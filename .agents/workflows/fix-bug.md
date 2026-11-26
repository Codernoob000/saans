# /fix-bug

Fix one bug with a failing test first and the smallest possible change. Describe the bug after the command.

## Steps

1. **Record.** Add the bug to "Known bugs" in `tracker.md` with an id, what was seen, and its severity.
2. **Reproduce.** Write a failing test that captures it. Run it and show the failure.
3. **Plan artifact.** State the suspected cause, the minimal fix, and the files you will touch. If the fix needs a refactor, a new dependency, or a contract change, flag it as a hard stop. **Stop and wait for my approval.**
4. **Fix** with the smallest change. No cleanup of unrelated code.
5. **Verify.** Run the new test, then `ruff check . && ruff format --check . && mypy --strict app && pytest`. Show the real output.
6. **Record.** Mark the bug fixed in `tracker.md` with the test name and commit hash. Commit and `git push origin main`.
7. **Stop.**
