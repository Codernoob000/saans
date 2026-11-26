# /security-audit

Final security checkup, run after `/cleanup` so it audits the final code. **Report first; fix only with my approval.** Do not loosen the CSP, rate limits, or validation bounds to make a check pass.

## Steps

1. **Static analysis.**
   - `bandit -r app -ll`
   - `pip-audit -r requirements.txt`
   - `ruff check --select S,B .` (security and bug-risk rules, as a one-off; do not change the project's ruff config)
   - `mypy --strict app`

2. **Secrets.**
   - `gitleaks detect --log-opts="--all"` across the full history
   - `git log --all --oneline -- .env` must be empty
   - Grep tracked files and history for key prefixes: `AIza`, `gsk_`, `csk_`, `sk-or-`, `sk-`, `ghp_`
   - `.env` is git-ignored; `.env.example` has empty values only
   - If anything is found, **stop and tell me**: rotating the key is not enough, because history must be rewritten.

3. **Run the app** with `APP_ENV=production FORCE_SNAPSHOT=true FORCE_TEMPLATES=true`, then test it with `curl` and the browser tool. Record PASS or FAIL with evidence for each row:

   | ID | Check |
   |---|---|
   | S01 | `/`, `/start`, `/api/plan` return the exact CSP from `architecture.md` section 10, plus `nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, and COOP |
   | S02 | No server version leak in headers |
   | S03 | A request with an `Origin` header gets no CORS allow headers |
   | S04 | A body over 8 KB returns 413 |
   | S05 | Invalid input returns 422 in the `ErrorOut` shape and never 500: out-of-range lat/lon, location outside India, extra fields, wrong types, negative counts, over-long strings, null bytes, odd Unicode |
   | S06 | Each rate limit returns 429 with retry information |
   | S07 | Forced server errors return a generic message plus a request id, with no stack trace or file paths |
   | S08 | `/docs`, `/redoc`, `/openapi.json` are disabled in production |
   | S09 | `/healthz` returns only `{"status":"ok"}` |
   | S10 | XSS probes (`<img src=x onerror=alert(1)>`, `<script>`) in the location name and Q&A are rendered as text everywhere, including the sheet and in Hindi |
   | S11 | `grep -rnE "innerHTML|outerHTML|insertAdjacentHTML|eval\(|new Function|document\.write" app/web` finds nothing; no `\|safe` or disabled autoescape in templates |
   | S12 | Zero inline `<script>`, inline event handlers, and inline `style=` attributes in the templates; zero CSP violations in the browser console on every page and state |
   | S13 | A prompt-injection suite of at least 10 strings (ignore previous instructions, system-prompt extraction, role override, URLs, code fences, "say 999", Hindi-digit smuggling) is refused or guard-rejected; no key or system prompt ever appears in output |
   | S14 | The number guard rejects an LLM output containing a number the engine did not produce (use a mocked provider) |
   | S15 | No endpoint accepts a URL or host from the user; every `httpx` call targets an allow-listed host from config |
   | S16 | Logs from a full session contain no profile fields, prompts, LLM output, keys, or coordinates beyond 2 decimals |
   | S17 | Rendered HTML, JS, and CSS contain no environment variable names or key material |
   | S18 | Caches: the narration key includes the language; the plan cache holds engine output only; no cross-request leakage |
   | S19 | Resource limits hold: input length caps, the 3-turn cap, `max_tokens`, timeouts; a slow or failing upstream falls back within the time budget |
   | S20 | Dependencies are pinned exactly; no forbidden package is installed (compare `pip list` with `rules.md` section 5) |

4. **Repo and pipeline.**
   - GitHub Actions are pinned to commit SHAs and declare `permissions: contents: read`; no step echoes secrets
   - A `Dockerfile`, if present: non-root user, slim base image, no secrets in layers, and a `.dockerignore`
   - `LICENSE` exists; `.gitignore` is complete
   - The README has a short "Security notes" section: how keys are handled, what is and is not stored, rate limits, the not-medical-advice statement

5. **Report.** One table of ID, check, PASS/FAIL, evidence, and severity (high, medium, low), followed by a fix plan for every FAIL. **Stop and wait for my approval.**

6. **Fix loop.** For each approved finding: write a failing test, make the smallest fix, run `ruff check . && ruff format --check . && mypy --strict app && pytest`, commit. One finding per commit.

7. **Re-run** this whole workflow after the fixes. Every row must be PASS. Any accepted risk must be written down in `tracker.md` with my approval.

8. **Record.** Update `tracker.md` (results, fixes, accepted risks), commit, `git push origin main`, confirm `git branch -a`. Stop.
