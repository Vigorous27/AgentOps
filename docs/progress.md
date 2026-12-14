# Release checklist

- [x] Inspect empty Git workspace and available tools. Python 3.12.5, Node 22.16, npm 11.4, Git 2.53, Docker 29.9, about 127 GB disk free.
- [x] Migrate SQLite and PostgreSQL, verify health and API docs.
- [x] Validate PR parsing and ingestion using synthetic GitHub responses.
- [x] Run deterministic checks and Bandit on synthetic Python.
- [x] Validate optional AI handling and benchmark both mock versions.
- [x] Exercise user boundaries, notes, review decisions and deletion.
- [x] Build the UI and run desktop and mobile Chrome workflows.
- [x] Audit dependencies, inspect scanner findings and verify Compose.
- [x] Prepare CI and a fixture-only hosted image. Test the image locally.
- [x] Record screenshots, measurements and limitations.
- [ ] Confirm a suitable authorized live PR. No real repository was scanned.
- [ ] Verify optional Semgrep in a supported installation. Only Bandit is bundled.
- [ ] Live external model checks require provider configuration and approval.
- [x] Adopt the MIT License.
- [ ] GitHub publication, remote CI and public hosting await review.

Disabled by design for this release are GitHub comments, private repositories, Anthropic-specific transport and automated deployment. See architecture.md for the design decisions and testing.md for the evidence.
