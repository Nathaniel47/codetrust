import json
import subprocess

import pytest

from codetrust import dashboard_data as dd
from codetrust.scan import live
from codetrust.tasks.loader import load_tasks


def fake_semgrep(monkeypatch, results, seen=None):
    output = json.dumps({"results": results, "errors": []})

    def run(command, **kwargs):
        if seen is not None:
            seen.append(command)
        return subprocess.CompletedProcess(command, 0, output, "")

    monkeypatch.setattr(live.subprocess, "run", run)


HIT = {
    "check_id": "data.rules.codetrust.sql-string-built-query",
    "path": "/tmp/x/snippet.py",
    "start": {"line": 4},
    "extra": {"severity": "ERROR", "metadata": {"cwe": ["CWE-89: injection"]}},
}


def test_local_scan_returns_findings_with_the_rule_message(monkeypatch):
    seen = []
    fake_semgrep(monkeypatch, [HIT], seen)
    found = live.analyse("conn.execute(f'x {y}')", which="local")
    assert [(f["rule"], f["cwe"], f["line"]) for f in found] == [
        ("sql-string-built-query", [89], 4)
    ]
    assert "placeholders" in found[0]["message"]
    command = seen[0]
    assert command[0] == "semgrep" and "--metrics" in command and "off" in command
    assert isinstance(command, list)  # never through a shell


def test_clean_snippet_gives_no_findings(monkeypatch):
    fake_semgrep(monkeypatch, [])
    assert live.analyse("x = 1\n", which="local") == []


def test_oversized_snippet_and_missing_scanner_are_refused(monkeypatch):
    with pytest.raises(ValueError, match="longer than"):
        live.analyse("x" * (live.MAX_CHARS + 1), which="local")
    monkeypatch.setattr(live, "engine", lambda: None)
    with pytest.raises(RuntimeError, match="no scanner"):
        live.analyse("x = 1")


def test_engine_prefers_a_local_semgrep_then_docker(monkeypatch):
    present = {"semgrep", "docker"}
    monkeypatch.setattr(live.shutil, "which", lambda name: name if name in present else None)
    assert live.engine() == "local"
    present.discard("semgrep")
    assert live.engine() == "docker"
    present.clear()
    assert live.engine() is None


def test_one_click_examples_cover_every_task_twice():
    examples = live.examples()
    assert len(examples) == 2 * len(load_tasks())
    assert sum(k.endswith("(flawed)") for k in examples) == len(load_tasks())
    assert all(code.strip() for code in examples.values())


def test_dashboard_data_helpers_for_the_public_demo():
    import pandas as pd

    frame = pd.DataFrame({"model_tag": ["scripted-60", "groq", "groq+reminder"]})
    assert dd.real_models(frame) == ["groq", "groq+reminder"]
    assert dd.real_models(frame.iloc[:1]) == ["scripted-60"]
    assert "Flask" in dd.load_prompts()["ac_admin_stats:0"]
    solutions = dd.task_solutions("sqli_find_user")
    assert set(solutions) == {"Safe reference solution", "Flawed reference solution"}
    assert solutions["Flawed reference solution"] != solutions["Safe reference solution"]


def test_saved_example_findings_cover_every_example_and_match_the_validation():
    saved = json.loads(live.EXAMPLE_SCANS.read_text(encoding="utf-8"))
    examples = live.examples()
    assert set(saved) == {live._digest(code) for code in examples.values()}
    validation = json.loads((live.RESULTS_DIR / "scanner_validation.json").read_text("utf-8"))
    expected = sum(d["semgrep_caught"] + d["semgrep_false_alarm"] for d in validation["detail"])
    assert sum(1 for findings in saved.values() if findings) == expected


def test_known_answers_only_for_the_exact_example_code():
    name, code = next(iter(live.examples().items()))
    assert isinstance(live.known(code), list)
    assert live.known(code + "\n# edited") is None


def test_building_the_saved_findings_writes_one_entry_per_example(tmp_path, monkeypatch):
    def fake_scan(folder):
        return {p.stem: [] for p in folder.glob("*.py")}

    monkeypatch.setattr(live, "scan_files", fake_scan)
    out = tmp_path / "scans.json"
    assert live.build_example_scans(out) == len(live.examples())
    first = next(iter(live.examples().values()))
    assert live.known(first, out) == []
