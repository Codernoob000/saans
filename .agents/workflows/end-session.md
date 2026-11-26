# /end-session

Save state so the next conversation can pick up exactly where this one stopped. Run it even after a short or failed session.

## Steps

1. Update `tracker.md`:
   - Last-updated date, current phase, next task, and the exact next step
   - Task and phase status
   - New decisions (id, date, decision, reason, documents updated)
   - New or changed bugs
   - New "Assumptions to verify" and "Parked ideas"
   - A session-log line: date, task, what was done, tests added, commands run and results, commit hash
2. If a decision changed a document, confirm that document was updated in the same commit.
3. Run `git status`. Commit everything meant to be kept, using an imperative message. Never commit secrets, `.env`, caches, or large files.
4. Run `git push origin main`, then `git branch -a` to confirm that only `main` exists.
5. Reply with a five-line summary: done, not done, blockers, decisions needed from me, and the next command I should run.
