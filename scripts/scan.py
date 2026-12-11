"""Show candidate locations without printing candidate values."""

import json
import subprocess

report = json.loads(subprocess.check_output(["detect-secrets", "scan"]))
for path, results in report["results"].items():
    for result in results:
        print(path, result["line_number"], result["type"])
if report["results"]:
    raise SystemExit("Review the reported candidates")
print("No candidates in tracked files")

tracked = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
private = [
    path
    for path in tracked
    if path
    and (
        (path.split("/")[-1].startswith(".env") and path != ".env.example")
        or path.endswith((".db", ".sqlite", ".pem", ".key", ".log"))
        or path.startswith(("reports/", "backend/.venv/", "frontend/node_modules/"))
    )
]
if private:
    raise SystemExit(f"Unexpected private paths in Git: {private}")
print(f"Checked {len(tracked) - 1} tracked paths")
