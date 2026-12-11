# How a review works

The UI reads one list of up to 50 reviews for the current account. TanStack Query holds that list in memory. A successful decision replaces the matching row with the server response. Charts, history and status are derived from the same list. This avoids stale counters at the cost of transferring more data per page.

## Request lifecycle

1. FastAPI checks the session cookie, request origin and size. A single nonblocking slot protects local scans and password hashing. A busy worker responds with 503. This is deliberately synchronous. A lost connection does not give the client an idempotency guarantee.
2. The service selects a bundled example, user-supplied Python or a public GitHub pull request. It records the head SHA and checks it again after retrieving the files. GitHub's old and new counters diverge at additions and removals.
3. The built-in rules inspect Python syntax and selected text patterns. A full sample supports multi-line checks. Fragmentary diffs can lose context. Optional tools get synthetic file names and contiguous added lines. Tool offsets map back through a list of original line numbers.
4. Optional AI returns a validated list. The mock reuses selected local rules. A provider failure leaves the local results available. The UI shows any incomplete-analysis warnings.
5. A fingerprint combines path, line, rule, category and title. Equal matches share a list of sources. Different rule IDs stay separate even if they describe related concerns. The first match supplies the details. No semantic similarity threshold is involved.
6. A transaction writes the review, findings and creation event. A second transaction records each decision. Pending findings keep a review open. Clearing all pending items means the review has been triaged, with no guarantee that the code is safe.

## Tables

Users own reviews. Optional repository rows identify public projects by owner/name. A review stores timing, mode, SHA, file changes and warnings in JSON. Each finding has a unique fingerprint within its review and an indexed parent ID. Its JSON includes evidence, sources and the latest reviewer note. Events keep the actor, action and time without retaining previous notes. Evaluation rows store the model, version and metrics including fixture matches. The initial Alembic migration supports SQLite and PostgreSQL.

## Two decisions worth revisiting

- The analysis slot is process-local. Scaling out would require a shared queue or a distributed limit. At this scale immediate rejection is easier to explain and test.
- Disjoint additions originally went into one file. The regression test in test_analysis.py showed that this could invent a relationship between lines 1 and 7. Splitting at gaps trades fewer invented relationships for more parse failures. A future version could review full files pinned to the head SHA and report only changed lines.
