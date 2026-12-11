import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from itertools import groupby
from pathlib import Path
from textwrap import dedent
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

levels = ["Critical", "High", "Medium", "Low", "Informational"]


class Issue(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, str_max_length=500, str_min_length=1
    )
    file: str
    line: int = Field(gt=0)
    rule: str
    title: str
    category: str
    severity: Literal["Critical", "High", "Medium", "Low", "Informational"]
    confidence: Literal["High", "Medium", "Low"]
    description: str
    impact: str
    remediation: str


secret = re.compile(r"(?i)(password|api[_-]?key|secret|token)\s*[:=]\s*['\"][^'\"]+")


def redact(s):
    if secret.search(s) or re.search(
        r"(?i)gh[pousr]_|sk-|PRIVATE KEY|bearer |[a-z0-9_+/=-]{32,}", s
    ):
        return "[redacted]"
    return s[:400]


# Keep rule metadata together so that matches remain explainable.
rules = {
    "C01": (
        "Embedded credential",
        "Secrets",
        "High",
        "A string is assigned to a sensitive name.",
        "A credential could enter source history.",
        "Use a secret store and rotate any real value.",
    ),
    "C02": (
        "Dynamic evaluation",
        "Execution",
        "High",
        "Python evaluates a dynamic expression.",
        "Unexpected instructions could run.",
        "Parse an explicit format and validate its fields.",
    ),
    "C03": (
        "Shell invocation",
        "Execution",
        "High",
        "The call requests shell processing.",
        "Input may change command semantics.",
        "Pass an allowlisted argument list without a shell.",
    ),
    "C04": (
        "Formatted SQL",
        "Database",
        "High",
        "The query is constructed inline.",
        "Input may change query structure.",
        "Bind values through the database driver.",
    ),
    "C05": (
        "Object deserialization",
        "Serialization",
        "High",
        "An object loader reads serialized data.",
        "Untrusted objects may trigger side effects.",
        "Validate a simple data format against a schema.",
    ),
    "C06": (
        "Legacy digest",
        "Cryptography",
        "Medium",
        "A legacy hash function is used.",
        "Collision resistance may be insufficient.",
        "Check the purpose and use SHA-256 for integrity.",
    ),
    "C07": (
        "Broad exception handler",
        "Reliability",
        "Low",
        "The handler catches unrelated errors.",
        "Failures may go undetected.",
        "Catch expected exceptions explicitly.",
    ),
    "C08": (
        "Debug mode enabled",
        "Configuration",
        "Medium",
        "Debugging is explicitly enabled.",
        "Diagnostics could expose internal data.",
        "Disable debug output outside development.",
    ),
    "C09": (
        "Unchecked integer conversion",
        "Validation",
        "Medium",
        "Input is converted directly to an integer.",
        "Malformed input can interrupt processing.",
        "Handle conversion errors and enforce bounds.",
    ),
}


def detect(source):
    try:
        tree = ast.parse(dedent(source))
    except (ValueError, SyntaxError, RecursionError):
        return
    for n in ast.walk(tree):
        if isinstance(n, ast.ExceptHandler) and (
            not n.type or getattr(n.type, "id", "") == "Exception"
        ):
            yield n.lineno, "C07"
        if (
            isinstance(n, ast.Assign)
            and any(getattr(t, "id", "").lower() == "debug" for t in n.targets)
            and getattr(n.value, "value", None) is True
        ):
            yield n.lineno, "C08"
        if not isinstance(n, ast.Call):
            continue
        name = getattr(n.func, "attr", getattr(n.func, "id", ""))
        if name in ("eval", "exec"):
            yield n.lineno, "C02"
        if name == "system" or any(
            k.arg == "shell" and getattr(k.value, "value", None) is True
            for k in n.keywords
        ):
            yield n.lineno, "C03"
        if (
            name == "execute"
            and n.args
            and isinstance(n.args[0], (ast.JoinedStr, ast.BinOp))
        ):
            yield n.lineno, "C04"
        if (
            name in ("load", "loads")
            and getattr(getattr(n.func, "value", None), "id", "") == "pickle"
        ):
            yield n.lineno, "C05"
        if name in ("md5", "sha1"):
            yield n.lineno, "C06"
        if (
            name == "int"
            and n.args
            and getattr(getattr(n.args[0], "func", None), "id", "") == "input"
        ):
            yield n.lineno, "C09"


def builtin(files):
    for f, rows in files.items():
        matches = set()
        for line, s in rows.items():
            if secret.search(s):
                matches.add((line, "C01"))
            matches.update((line, r) for _, r in detect(s))
        if list(rows) == list(range(1, len(rows) + 1)):
            matches.update(detect("\n".join(rows.values())))
        for line, r in sorted(matches):
            title, cat, level, desc, impact, fix = rules[r]
            yield Issue(
                file=f,
                line=line,
                rule=r,
                title=title,
                category=cat,
                severity=level,
                confidence="Medium",
                description=desc,
                impact=impact,
                remediation=fix,
            )


def static(files, tool, notes):
    if not files:
        return []
    sem = tool == "Semgrep"
    with tempfile.TemporaryDirectory() as tmp:
        paths = {}
        for file, rows in files.items():
            # A gap means the original source contained lines we have not seen.
            for _, group in groupby(
                enumerate(rows), key=lambda pair: pair[1] - pair[0]
            ):
                if len(paths) >= 100:
                    notes.append(
                        tool + " skipped because the diff has over 100 fragments"
                    )
                    return []
                lines = [line for _, line in group]
                name = f"sample{len(paths)}.py"
                paths[name] = (file, lines)
                Path(tmp, name).write_text(
                    dedent("\n".join(rows[line] for line in lines)), encoding="utf8"
                )
        env = {
            k: os.environ[k]
            for k in ("SYSTEMROOT", "WINDIR", "PATH")
            if k in os.environ
        }
        env.update(HOME=tmp, TMPDIR=tmp, TEMP=tmp, TMP=tmp, SEMGREP_SEND_METRICS="off")
        if sem:
            exe = shutil.which("semgrep")
            if not exe:
                notes.append("Semgrep unavailable")
                return []
            cmd = [
                exe,
                "scan",
                "--config",
                str(Path(__file__).with_name("rules.yml").resolve()),
                "--metrics=off",
                "--disable-version-check",
                "--jobs=1",
                "--json",
            ]
        else:
            cmd = [
                sys.executable,
                "-I",
                "-m",
                "bandit",
                "-q",
                "-f",
                "json",
                "--ignore-nosec",
            ]
        if sys.platform == "linux" and shutil.which("prlimit"):
            cmd = ["prlimit", "--cpu=12", "--fsize=8000000", "--nofile=256", "--", *cmd]
        out = []
        try:
            with tempfile.TemporaryFile() as stream:
                p = subprocess.run(
                    [*cmd, *paths],
                    cwd=tmp,
                    env=env,
                    stdout=stream,
                    stderr=subprocess.DEVNULL,
                    timeout=20,
                )
                if p.returncode not in (0, 1):
                    raise ValueError
                stream.seek(0)
                result = json.loads(stream.read(8000000))
            if len(result["results"]) > 100:
                notes.append(tool + " limited to 100 matches")
            if result.get("errors"):
                notes.append(tool + " reported incomplete analysis")
            for x in result["results"][:100]:
                f, lines = paths[Path(x["path" if sem else "filename"]).name]
                line = x["start"]["line"] if sem else x["line_number"]
                if not 1 <= line <= len(lines):
                    continue
                if sem:
                    r, title, level, conf = (
                        x["check_id"],
                        x["extra"]["message"],
                        "Medium",
                        "Medium",
                    )
                else:
                    r, title, level, conf = (
                        x["test_id"],
                        x["issue_text"],
                        x["issue_severity"].title(),
                        x["issue_confidence"].title(),
                    )
                out.append(
                    Issue(
                        file=f,
                        line=lines[line - 1],
                        rule=r,
                        title=redact(title),
                        severity=level,
                        confidence=conf,
                        category="Static analysis",
                        description=f"Potential issue matched by {tool} rule {r}.",
                        impact="Impact depends on data origin and runtime permissions.",
                        remediation=f"Check the trust boundary and review {tool} guidance for {r} before release.",
                    )
                )
        except (
            OSError,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            subprocess.TimeoutExpired,
        ):
            notes.append(tool + " failed or timed out")
        return out


def aggregate(groups, files):
    result = {}
    for source, items in groups.items():
        for item in items:
            d = item.model_dump()
            evidence = files[item.file][item.line]
            fingerprint = hashlib.sha256(
                json.dumps(
                    [item.file, item.line, item.rule, item.category, item.title]
                ).encode()
            ).hexdigest()
            if fingerprint not in result:
                result[fingerprint] = {
                    k: redact(v) if isinstance(v, str) and k != "file" else v
                    for k, v in d.items()
                } | dict(evidence=redact(evidence), sources=[])
            if source not in result[fingerprint]["sources"]:
                result[fingerprint]["sources"].append(source)
    return sorted(result.items(), key=lambda pair: levels.index(pair[1]["severity"]))
