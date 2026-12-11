import subprocess

from app.analysis import aggregate, builtin, static

files = {
    "main.py": {
        1: "password = 'synthetic'",  # pragma: allowlist secret
        2: "eval(value)",
    }
}


def test_bandit():
    notes = []
    issues = static(files, "Bandit", notes)
    assert not notes and any(i.rule == "B307" and i.line == 2 for i in issues)


def test_merge():
    items = list(builtin(files))
    result = aggregate({"Rules": items, "Mock": items}, files)
    assert len(result) == 2 and result[0][1]["sources"] == ["Rules", "Mock"]
    assert "synthetic" not in str(result)


def test_timeout(monkeypatch):
    def fail(*a, **kw):
        raise subprocess.TimeoutExpired("tool", 1)

    monkeypatch.setattr(subprocess, "run", fail)
    notes = []
    assert static(files, "Bandit", notes) == [] and notes


def test_disjoint_lines_are_separate(monkeypatch):
    from pathlib import Path

    def inspect_files(args, **kwargs):
        sources = sorted(
            p.read_text(encoding="utf8") for p in Path(kwargs["cwd"]).glob("*.py")
        )
        assert sources == ["a", "b\nc"]
        kwargs["stdout"].write(b'{"results":[]}')
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(subprocess, "run", inspect_files)
    assert static({"sample.py": {1: "a", 7: "b", 8: "c"}}, "Bandit", []) == []
