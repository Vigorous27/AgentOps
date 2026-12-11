# Verification record

Local checks on Windows, Python 3.12.5, Node 22.16, Chrome and Docker Desktop 29.9.3. The same 44 backend cases ran on SQLite and a separate PostgreSQL 16 test database. These are repeated runs of one suite.

| Check | Result |
|---|---|
| Unit | 14 passed, including provider validation, hunk mapping, deduplication and mocked process behavior |
| Integration | 22 passed, including real Bandit, mocked GitHub transport, persistence, readiness and failure paths |
| Security | 8 passed, counting the four disallowed URLs and four security-prefixed API tests |
| Backend coverage | 94% on SQLite. API 97%, AI 96%, GitHub 91%, static analysis 89% |
| React | 6 Vitest / Testing Library cases passed. Lines 83.82%, branches 77.87%. Bootstrap excluded |
| Browser | 2 Playwright runs passed on Docker, Chrome at 1440×950 and 390×844. Firefox untested |
| Build quality | Ruff, ESLint, Prettier, TypeScript and Vite production build passed |
| Dependency checks | pip-audit runtime pins and npm audit returned zero known vulnerabilities |
| Static checks | Bandit reported two low-severity process warnings reviewed in security.md |
| Docker | Both service images and Dockerfile.demo built. All three Compose services healthy. Three review IDs survived API restart. Hosted entry tested in a container with TestClient |
| Remote CI | Workflow configured. No GitHub run |
| External services | Mocked PR and LLM responses only. No GitHub writes, live model, public deployment or Firefox run |

The tests use mocked transports and harmless examples. They exercise redirects, timeouts, rate limits, malicious file names, traversal, partial diffs, empty and merged PRs, invalid AI data, misleading instructions, redaction, size limits, expired sessions, ownership, denied writes, same-origin restrictions, output escaping and cleanup. Starlette emitted a TestClient compatibility deprecation warning about HTTPX. The browser tests check page errors and overflow, then verify decisions and notes after reload.

## Reproduce

Use the environment in the README. From backend run the following.

~~~text
python -m pytest -q --cov=app --cov-report=term --cov-report=xml
ruff check app tests
ruff format --check app tests
bandit -r app
pip-audit -r requirements.txt --no-deps --disable-pip
python benchmark.py
~~~

The suite migrates a fresh temporary SQLite database unless TEST_DATABASE_URL points at a dedicated disposable PostgreSQL database. Never use a real account database for tests. The full Bandit report exits nonzero for its low warnings. CI fails on medium and above. Run python scripts/scan.py from the root with the virtual environment active.

From frontend run npm ci, npm run lint, npm test, npm run build, npm audit and npm run e2e. Windows uses installed Chrome and backend/.venv. Linux uses Chromium installed by npx playwright install chromium and Python on PATH. Playwright starts separate test servers on 18347 and 18517. To test the running demo set COMPOSE_TEST to http://localhost:18727 instead. Screenshots in docs/screenshots are refreshed by this test.

## Small local measurement

FastAPI TestClient, temporary SQLite, one worker, deterministic mode, three sequential requests of each size. The small sample took 17.99, 30.18 and 13.57 ms end to end. The 48,000-byte sample with 1,200 lines took 28.12, 28.45 and 29.00 ms. All six succeeded. Two concurrent requests produced one 201 and one intentional 503. A separate Bandit process took 394.87 ms for one line. Docker stats after restart showed 78.78 MiB API, 28.46 MiB database and 26.30 MiB Nginx. These are point samples, with no peak memory or production throughput inference.

## Regression practice

The timezone and nonadjacent-fragment tests were observed failing before the fixes. Keep them when changing serializers or diff handling. For new defects isolate a small failing input, verify the failure, fix the cause and rerun the suite.
