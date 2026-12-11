# API guide

The backend serves Swagger UI at /docs and OpenAPI JSON at /openapi.json when started directly. The Compose gateway exposes the API, /health and /ready. The frontend uses a same-origin proxy.

Use the prefix /api/v1 below. Include the session cookie and X-AgentOps header with value 1 on writes. Send JSON. A browser Origin must match APP_ORIGIN exactly.

| Method | Path | Purpose |
|---|---|---|
| GET | /config | Fixtures and available modes |
| POST | /auth/demo | Create an isolated workspace with three reviews |
| POST | /auth/register or /auth/login | Local account, name and password |
| GET | /me | Current profile |
| POST | /logout | Revoke session |
| POST | /reviews | One of fixture, code or url. Optional mode Rules, Mock or External and booleans bandit, semgrep and consent |
| GET | /reviews | Search by name using search, limit 1–50, offset ≥ 0 |
| GET or DELETE | /reviews/{id} | Read or delete an owned review |
| PATCH | /reviews/{id}/findings/{fid} | Set status to Approved, Rejected, Dismissed or Pending. Optional note up to 400 characters |
| GET | /evaluation | Latest saved mock results, otherwise a fresh mock run |

Creating a review returns 201. Review JSON contains id, created, name, status, info and findings. An error usually has a detail string. A 401 means sign in again. A 403 means restricted operation or origin. A 404 can mean missing or inaccessible. 409 signals a limit or stale input, 413 a size violation, 422 invalid data, 429 throttling, 502 upstream failure and 503 busy or unavailable storage. GitHub posting is absent.

## PowerShell demo

~~~powershell
$api = 'http://localhost:18727/api/v1'
$h = @{'X-AgentOps'='1'}
Invoke-RestMethod "$api/auth/demo" -Method Post -Headers $h -SessionVariable demo
$r = Invoke-RestMethod "$api/reviews" -Method Post -WebSession $demo -Headers $h -ContentType application/json -Body '{"fixture":"Study room booking","mode":"Mock"}'
Invoke-RestMethod "$api/reviews/$($r.id)/findings/$($r.findings[0].id)" -Method Patch -Headers $h -WebSession $demo -ContentType application/json -Body '{"status":"Approved","note":"Check the lower bound too."}'
~~~
