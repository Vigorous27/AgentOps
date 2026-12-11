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
