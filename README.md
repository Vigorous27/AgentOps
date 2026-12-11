# AgentOps

A Python code review workbench for tracing a finding back to the changed line and recording what a human reviewer decided.

[Run locally](#run-locally) · [Architecture](docs/architecture.md) · [Test results](docs/testing.md) · [Security limits](docs/security.md) · [API](docs/api.md)

![Review dashboard using the three bundled demo examples](docs/screenshots/desktop-dashboard.png)

## Why I chose this project

I’m a third-year Computing Science (Honours) student at the University of Alberta. I wanted to explore a question that brings together software engineering, AI and cybersecurity. When two tools flag the same line in a pull request, what would convince me that the code actually needs to change?

The campus study-room example is deliberately small. Imagine a room with six seats.

~~~python
capacity = 6
seats = int(input())
if seats <= capacity:
    reserve(seats)
~~~

A check points out that entering text could cause a conversion error. Catching that error still leaves a problem. Entering -1 works, and the reservation passes the capacity check. The missing lower bound is easy to explain once you know what the code is supposed to do.

That gap between a warning and a useful review is the reason for AgentOps. I wanted to see the line, compare the evidence and leave a note explaining the decision. The campus example is synthetic.

## Try a review

1. Choose **Explore demo**, then open **Study room booking**.
2. Inspect the evidence for C09. Rules and Mock share one finding because they reported the same issue at the same location. They are not independent votes.
3. Write a note such as “Check that the requested seat count is between 1 and 6.” Approve the finding and reload. The note and decision persist.
4. Return to the dashboard. The pending count has changed. Nothing was posted to GitHub.

![Finding evidence and saved reviewer note](docs/screenshots/desktop-review.png)

[Mobile dashboard](docs/screenshots/mobile-dashboard.png) · [Mobile review](docs/screenshots/mobile-review.png) · [Project introduction](docs/screenshots/desktop-landing.png)

## Run locally

Docker Desktop with Linux containers and Docker Compose is the shortest route. From the repository root in PowerShell, generate a local database password once. This writes a new ignored file only if one is absent.

~~~powershell
if (!(Test-Path .env)) {
    python -c "import secrets;open('.env','x').write('POSTGRES_PASSWORD='+secrets.token_hex(32))"
}
docker compose up --build --wait -d
~~~

Open [localhost:18727](http://localhost:18727). Use the hostname localhost so the browser origin matches. Check [readiness](http://localhost:18727/ready). Run docker compose down to stop the stack and keep the volume. No paid API key is needed.

The default demo accepts only predefined examples. For an authorized public Python PR or your own Python sample, add DEMO_ONLY=0 to .env, recreate the stack and register a local account. The demo button always creates a restricted session. Use this private mode only on loopback. The Compose stack does not forward external AI credentials.

### Native development on Windows

Use Python 3.12 and Node 22.16 or compatible versions. The native setup uses SQLite. In the first terminal run the following from the repository root.

~~~powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r dev.in
alembic upgrade head
$env:HTTPS_ONLY='0'
$env:DEMO_ONLY='0'
python -m uvicorn app.main:app --host 127.0.0.1 --port 18347
~~~

In another terminal run the frontend.

~~~powershell
Set-Location frontend
npm.cmd ci
$env:API_PORT='18347'
npm.cmd run dev -- --strictPort
~~~

Open [the development UI](http://localhost:5173) or [Swagger UI](http://127.0.0.1:18347/docs). Native processes read environment variables directly. See [.env.example](.env.example) for the names. For PostgreSQL use a postgresql+psycopg connection string in DATABASE_URL before migrating. Keep credentials out of source control.

### API example

~~~powershell
$api = 'http://localhost:18727/api/v1'
$headers = @{'X-AgentOps'='1'}
Invoke-RestMethod "$api/auth/demo" -Method Post -Headers $headers -SessionVariable demo
Invoke-RestMethod "$api/reviews" -WebSession $demo
~~~

The [API guide](docs/api.md) includes review submission and a decision request.

## How it works

~~~mermaid
flowchart LR
  A[React + TypeScript] --> B[FastAPI session and input checks]
  B --> C[Fixture, sample or public PR diff]
  C --> D[Python rules and optional static tools]
  C --> E[Optional structured AI]
  D --> F[Validate and deduplicate]
  E --> F
  F --> G[(PostgreSQL or SQLite)]
  G --> H[Evidence and review history]
  H --> I[Human decision and note]
  I --> G
~~~

React Router handles navigation. TanStack Query keeps review data in memory. Tailwind, Lucide and Recharts support the interface. SQLAlchemy and Alembic manage users, repositories, reviews, findings, review events and evaluation runs.

The GitHub adapter uses HTTPX and a fixed API destination. It checks the head SHA around pagination, tracks both sides of each hunk and processes added Python lines. The rule engine uses Python syntax trees and selected patterns. Bandit runs with generated filenames, a timeout and a reduced environment. The optional Semgrep adapter uses a local rule and requires a separate installation. Missing context can cause missed findings. An incomplete scan is flagged in the review.

The OpenAI-compatible adapter requires a trusted HTTPS chat completions endpoint, AI_MODEL, AI_KEY, ALLOW_AI=1 and explicit consent per review. Code and filenames may reach a third party. Redaction is incomplete. Do not submit secrets. Model output must match a Pydantic schema and reference actual reviewed lines. Instructions inside source are untrusted. Validation cannot eliminate prompt injection or establish that a finding is correct. There is no automated GitHub write path.

## What was tested

| Local check | Result |
|---|---|
| Backend | 44 passed on SQLite and again on PostgreSQL, 94% SQLite line coverage |
| React | 6 passed, 83.82% line coverage |
| Playwright | Desktop and mobile Chrome workflows passed |
| Builds | TypeScript, Vite, Compose and hosted image built locally |
| Audits | No known issues returned for pinned Python runtime and npm dependencies. Two low Bandit warnings reviewed |
| Mock evaluation | v1 found 1 of 8 labeled issues, v2 found 3 of 8 across 10 fixtures |

The mock uses fixed rule subsets. Its F1 scores of 0.2222 and 0.5455 test the [evaluation pipeline](docs/evaluation.md) only. No live model quality is implied.

Run python -m pytest --cov=app and python -m app.evaluation from backend with the virtual environment active. From frontend run npm test, npm run lint, npm run build and npm run e2e. Stop any native API using port 18347 before the browser tests. See [testing notes](docs/testing.md) for audit commands and measurements.

## Limits and next steps

This is an experimental portfolio project. The local implementation supports Python, public PR reads and one scan at a time. PR tests use mocked responses. Live GitHub ingestion, a live model, Semgrep and GitHub Actions remain unverified. No public instance is deployed. The [hosting guide](docs/deployment.md) covers the restricted demo image.

The next engineering step is to isolate scanners from the API process and evaluate a larger independently labeled set of changes. For the design trade-offs and regression cases see [architecture notes](docs/architecture.md).

## Project details

Portfolio owner · [Vigorous27](https://github.com/Vigorous27)  
Development · Codex generated the initial implementation, tests and documentation.  
License · [All rights reserved pending license selection](LICENSE)
