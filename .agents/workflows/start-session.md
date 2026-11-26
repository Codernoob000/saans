# /start-session

Rebuild context from the project documents at the start of any new conversation. No code is written in this workflow.

## Steps

1. Read `tracker.md`. Note the current phase, the next task, open bugs, and assumptions still to verify.
2. Read the current phase section of `docs/plan.md`, then `rules.md`.
3. Run `git status`, `git branch -a`, and `git log --oneline -5`. Confirm the only branch is `main` and the working tree is clean. If not, report it and stop.
4. Reply with exactly this, and nothing else:
   - Current phase and next task id
   - Documents you will consult for that task (use the routing table in `AGENTS.md`)
   - Open bugs that affect the task
   - Any conflict or gap between the documents and `tracker.md`
5. Stop and wait for me to say `/build-task <id>`.
