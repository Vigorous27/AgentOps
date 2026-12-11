# Security review

## Trust boundaries

Browser requests, repository names, code, AI responses and reviewer notes are untrusted. PostgreSQL, the host configuration and installed analysis binaries are trusted. The local account mode is for one trusted operator on a private machine. Never expose it publicly.

- Argon2id protects passwords. Each account has one active two-hour opaque token. Only its digest is stored. Cookies are HttpOnly and SameSite Strict. Use Secure over HTTPS. A custom write header and an exact browser origin check prevent ordinary cross-site form submissions. Cross-origin access is denied by default.
- Review queries include the owner. Decisions look up the finding inside that review. A missing or inaccessible review yields the same 404. A user can delete their reviews, findings and events. Expired demo workspaces are removed in batches of up to five at subsequent demo starts. Registered data has no automatic expiry. Backups may persist.
- The API limits requests to 100,000 bytes. By default there are at most 30 files, 48,000 analyzed bytes, 1,200 changed lines, 150 stored findings and 50 reviews per account. The single process counts auth, other POST and remaining requests separately at 12, 15 and 180 per client per minute. A reverse proxy may share a bucket across visitors. There is no distributed rate limiter.
- GitHub calls go only to a fixed API host. Redirects are rejected. No GitHub token is needed or supported. No repository checkout, dependency install, test run, hook, patch application or publishing occurs. A rename is metadata only. Unsupported, missing and incomplete patches are called out. No result proves absence of bugs.
- Bandit and the optional Semgrep adapter get generated filenames in a temporary directory. A list of arguments replaces shell parsing. A small environment allowlist omits app secrets. Timeout is 20 seconds per process. Linux prlimit restricts CPU, file output and open files when available. Compose caps API memory and processes. There is no dedicated network sandbox, process-tree guarantee or protection against every parser failure. Hostile code could stress parsers. A scanner subprocess runs as the API user. Semgrep metrics and version checks are disabled. Only use trusted local samples and authorized PRs. Hosted mode forbids arbitrary inputs, external tools and paid AI.
- External AI requires ALLOW_AI=1 and consent for each review. A configured HTTPS endpoint receives paths and redacted snippets, which can include proprietary code. A short credential-pattern filter cannot catch every sensitive value. Avoid secrets and private data entirely. The model gets separate system and data messages, no tools and no action authority. The service checks JSON shape, types, severity and location. It cannot prove factual accuracy or prevent all indirect prompt injection. React renders text and highlighted tokens without injecting HTML.
- The database keeps short excerpts and metadata, including file paths and notes. No full sample field is stored. A single-line snippet could still include most of a file. No raw upstream error is sent to the browser. Keep secrets out of URLs, evidence and notes. Private access logs and debug output still require operational controls.

## Review findings

An early diff adapter joined nonadjacent additions. A test reproduced this and the adapter now splits at gaps. A second test caught missing timezone information from SQLite. The API restores UTC on serialization. Cleanup testing also exposed SQLite ID reuse. The next user now gets an ID before expired rows are removed.

Bandit flagged the subprocess import and invocation (B404, B603, both low). These are deliberate process boundaries with fixed tools and generated paths. Keep PATH trusted. No blanket suppression is configured. Detect-secrets initially flagged synthetic strings, a generated migration ID and an unused Alembic example. The example was removed and exact benign lines are marked. Registry scans cover installed npm dependencies and the pinned Python runtime. System packages, optional Semgrep and Python development tools require separate review.

## Before widening access

Move scanners into a disposable worker with blocked egress, enforce hard memory and runtime limits there, add proxy-aware rate limits and central monitoring, and design per-user GitHub App permissions before considering writes. Recheck token rotation, stale commits and idempotency before enabling any publication path.
