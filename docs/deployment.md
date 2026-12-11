# Deployment notes

## Local

Compose runs unprivileged Nginx on localhost port 18727. Only Nginx is published. It serves the compiled React files and forwards API requests. The backend waits for PostgreSQL and runs Alembic before accepting traffic. Database files live in the reviews volume. The default is demo-only. Keep HTTPS_ONLY=0 exclusively on loopback HTTP. Use the exact hostname localhost in your browser.

Check with docker compose ps and docker compose logs --tail 40 backend. A 403 on writes often means APP_ORIGIN differs from the browser origin. A 503 from /ready warrants checking migrations and connectivity. A database password changed after volume initialization must also be rotated inside PostgreSQL. Preserve the volume.

## Optional short demonstration on Render

No public service has been created. The root Dockerfile.demo bundles the UI with FastAPI so only one web instance and one managed database are needed. It forces demo mode, Secure cookies and external AI off. The image and its application were tested locally. Actual public HTTPS and provider routing remain unverified.

The [Render free service restrictions](https://render.com/docs/free) and [pricing page](https://render.com/pricing) were checked on December 11, 2026. A short trial can cost USD 0 within included usage. The workspace shares 750 free instance hours per month, web services can sleep, and the free 1 GB PostgreSQL database expires after 30 days. Build and bandwidth limits apply. This is unsuitable for unattended long-term hosting. Recheck availability, billing and spending limits before provisioning. No ongoing paid plan was selected.

After source review and authorization, connect the approved repository to a Docker web service using Dockerfile.demo at the root. Choose a free managed PostgreSQL database in the same region only if still available and ensure outside database access is disabled. Set DATABASE_URL to the internal postgresql:// connection string in the provider secret store. Set APP_ORIGIN to the exact assigned HTTPS origin without a trailing slash. Never put secrets in Git. Configure /ready as the health check. Keep one instance and disable automatic deploys until reviewed.

Before sharing, check HTTPS, /health, /ready, desktop and mobile rendering, browser console errors, saving a note across refresh, cross-session separation and denial of arbitrary scans. Confirm the free database expiry date and remove trial resources when finished.

## Rollback

Take and verify a database backup before migrations. Deploy a previous reviewed image only if it supports the current schema. Otherwise restore the matching backup into a separate instance and switch the connection after testing. Downgrading the initial migration drops the tables.
