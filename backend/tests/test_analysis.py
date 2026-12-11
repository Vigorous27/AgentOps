import subprocess

from app.analysis import aggregate, builtin, static

files = {"main.py": {1: "password = 'synthetic'", 2: "eval(value)"}}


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
