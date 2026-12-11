import json
import os
import re
import time

import httpx
from fastapi import HTTPException

URL = r"https://github\.com/([A-Za-z0-9-]{1,39}/[A-Za-z0-9_-][A-Za-z0-9_.-]{0,99})/pull/([1-9]\d{0,8})/?"
LIMIT = int(os.getenv("MAX_BYTES", "48000"))
LINES = int(os.getenv("MAX_LINES", "1200"))


def patch(body):
    old = new = None
    added = {}
    removed = {}
    for line in body.split("\n"):
        header = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
        if header:
            old, new = map(int, header.groups())
        elif new is None:
            raise ValueError
        elif line.startswith("+"):
            added[new] = line[1:]
            new += 1
        elif line.startswith("-"):
            removed[old] = line[1:]
            old += 1
        elif line.startswith(" "):
            old += 1
            new += 1
        elif line and not line.startswith("\\"):
            raise ValueError
    return added, removed


def pull(url):
    match = re.fullmatch(URL, url)
    if not match:
        raise HTTPException(422, "Expected a GitHub pull request URL")
    slug, num = match.groups()
    path = f"/repos/{slug}/pulls/{num}"
    start = time.monotonic()
    with httpx.Client(
        base_url="https://api.github.com",
        timeout=6,
        follow_redirects=False,
        trust_env=False,
    ) as client:

        def get(endpoint):
            with client.stream("GET", endpoint) as r:
                if r.status_code in (429, 403):
                    raise HTTPException(429, "GitHub access limited. Try later.")
                if r.status_code in (401, 404):
                    raise HTTPException(404, "Public PR unavailable")
                r.raise_for_status()
                data = bytearray()
                for chunk in r.iter_bytes():
                    data.extend(chunk)
                    if len(data) > 1500000 or time.monotonic() - start > 25:
                        raise HTTPException(413, "GitHub response exceeded limits")
                return json.loads(data)

        try:
            meta = get(path)
            count = meta["changed_files"]
            if count > int(os.getenv("MAX_FILES", "30")):
                raise HTTPException(413, "Too many files")
            files = {}
            notes = []
            changes = []
            size = lines = 0
            for offset in range(0, count, 10):
                page = get(f"{path}/files?per_page=10&page={offset // 10 + 1}")
                if len(page) != min(10, count - offset):
                    raise ValueError
                for item in page:
                    name = item["filename"]
                    if (
                        not re.fullmatch(r"[\w ./-]{1,220}", name)
                        or name.startswith("/")
                        or ".." in name.split("/")
                    ):
                        raise HTTPException(422, "Unsupported file path")
                    if (
                        not name.endswith(".py")
                        or not item.get("patch")
                        or item["status"] == "removed"
                    ):
                        notes.append(
                            "Skipped "
                            + name
                            + " (deleted, unsupported or missing patch)"
                        )
                        continue
                    try:
                        a, d = patch(item["patch"])
                    except ValueError:
                        a = d = {}
                    if len(a) != item["additions"] or len(d) != item["deletions"]:
                        notes.append("Incomplete patch: " + name)
                        continue
                    size += len(item["patch"].encode())
                    lines += len(a) + len(d)
                    if size > LIMIT or lines > LINES:
                        raise HTTPException(413, "Diff too large")
                    changes.append(
                        dict(
                            file=name,
                            status=item["status"],
                            previous=item.get("previous_filename"),
                            added=list(a),
                            removed=list(d),
                        )
                    )
                    if a:
                        files[name] = a
            if count and get(path)["head"]["sha"] != meta["head"]["sha"]:
                raise HTTPException(409, "PR changed. Retry.")
            return files, dict(
                slug=slug,
                number=num,
                sha=meta["head"]["sha"],
                state="merged" if meta.get("merged") else meta["state"],
                notes=notes,
                changes=changes,
            )
        except (httpx.HTTPError, KeyError, ValueError, TypeError):
            raise HTTPException(502, "Invalid or unavailable GitHub response")
