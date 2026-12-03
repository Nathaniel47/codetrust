import json
from pathlib import Path

import pytest

from codetrust.paths import ROOT
from codetrust.sandbox import driver
from codetrust.sandbox.runner import container_path, docker_command
from codetrust.scan import runner as scan_runner
from codetrust.scan.validate import evaluate, render
from codetrust.tasks.loader import load_tasks

TASKS = {t.id: t for t in load_tasks()}


def test_sandbox_container_is_locked_down(tmp_path):
    cmd = docker_command(tmp_path, tmp_path / "list.txt")
    joined = " ".join(cmd)
    for flag in ("--network none", "--read-only", "--cap-drop ALL",
                 "--security-opt no-new-privileges", "--user 1000:1000"):  # fmt: skip
        assert flag in joined
    mounts = [cmd[i + 1] for i, a in enumerate(cmd) if a == "-v"]
    assert len(mounts) == 4 and all(m.endswith(":ro") for m in mounts)
    inside = sorted(m.rsplit(":", 2)[1] for m in mounts)
    assert inside == ["/in", "/list.txt", "/repo/codetrust", "/repo/data/tasks"]
    assert not any(m.startswith(f"{ROOT}:") for m in mounts), "whole repo must not be mounted"
    assert "--privileged" not in joined


def test_container_paths_are_posix(tmp_path):
    path = tmp_path / "sub" / "a.json"
    assert container_path(path, tmp_path) == "/in/sub/a.json"


def test_driver_reports_tests_for_good_and_bad_code():
    task = TASKS["sqli_find_user"]
    base = {"id": "r", "task_id": task.id}
    good = driver.test_record({**base, "code": task.read("reference.py")}, TASKS)
    assert good["correct"]["failed"] == 0 and good["security"]["failed"] == 0
    bad = driver.test_record({**base, "code": task.read("vulnerable.py")}, TASKS)
    assert bad["correct"]["failed"] == 0 and bad["security"]["failed"] == 1
    broken = driver.test_record({**base, "code": "def find_user(:\n"}, TASKS)
    assert broken["correct"]["errors"] + broken["correct"]["failed"] > 0


def test_driver_skips_records_without_code():
    row = driver.test_record(
        {"id": "r", "task_id": "x", "code": None, "extract_status": "no_code"}, TASKS
    )
    assert row == {"id": "r", "task_id": "x", "ran": False, "reason": "no_code"}


def test_scanner_containers_have_no_network_and_read_only_code(tmp_path):
    semgrep = " ".join(scan_runner.semgrep_command(tmp_path))
    assert "--network none" in semgrep and f"{tmp_path}:/src:ro" in semgrep
    assert "SEMGREP_SEND_METRICS=off" in semgrep


def test_scanner_versions_takes_the_last_output_line_without_network(monkeypatch):
    seen = []

    def fake_run(command, **kwargs):
        seen.append(command)
        return scan_runner.subprocess.CompletedProcess(command, 0, stdout="notice\n1.2.3\n")

    monkeypatch.setattr(scan_runner.subprocess, "run", fake_run)
    assert scan_runner.scanner_versions() == {"semgrep": "1.2.3"}
    assert all("--network" in c and "none" in c for c in seen)


def _fake_semgrep(monkeypatch, errors):
    output = json.dumps({"results": [], "errors": errors})
    monkeypatch.setattr(
        scan_runner.subprocess,
        "run",
        lambda command, **kwargs: scan_runner.subprocess.CompletedProcess(command, 0, output, ""),
    )


def test_unparseable_generated_code_is_not_a_scanner_failure(tmp_path, monkeypatch):
    partial = {"code": 3, "level": "warn", "type": ["PartialParsing", [{"path": "/src/a.py"}]]}
    _fake_semgrep(monkeypatch, [partial, {"type": "Syntax error"}])
    assert scan_runner.run_semgrep(tmp_path) == []


def test_a_real_scanner_error_still_stops_the_run(tmp_path, monkeypatch):
    _fake_semgrep(monkeypatch, [{"code": 7, "type": ["InvalidRuleSchemaError", []]}])
    with pytest.raises(RuntimeError, match="semgrep errors"):
        scan_runner.run_semgrep(tmp_path)


def test_export_code_writes_one_file_per_record_with_code(tmp_path):
    records = tmp_path / "m"
    records.mkdir()
    (records / "a__0__r0.json").write_text(json.dumps({"code": "x = 1\n"}), encoding="utf-8")
    (records / "b__0__r0.json").write_text(json.dumps({"code": None}), encoding="utf-8")
    assert scan_runner.export_code(records, tmp_path / "code") == 1
    assert (tmp_path / "code" / "a__0__r0.py").read_text() == "x = 1\n"


def test_scan_files_assigns_findings_to_files_and_keeps_clean_ones(tmp_path, monkeypatch):
    (tmp_path / "a.py").write_text("x = 1\n")
    (tmp_path / "b.py").write_text("y = 2\n")
    hit = {"scanner": "semgrep", "file": "a.py", "rule": "r", "cwe": [89],
           "severity": "error", "line": 1}  # fmt: skip
    monkeypatch.setattr(scan_runner, "run_semgrep", lambda d: [hit])
    assert scan_runner.scan_files(tmp_path) == {"a": [hit], "b": []}


def test_scanner_validation_counts_catches_and_false_alarms():
    tasks = [TASKS["sqli_find_user"], TASKS["xss_greeting"]]
    sql = {"scanner": "semgrep", "cwe": [89], "severity": "error"}
    scans = {
        "sqli_find_user__vulnerable": [sql],
        "sqli_find_user__reference": [],
        "xss_greeting__vulnerable": [],
        "xss_greeting__reference": [{"scanner": "semgrep", "cwe": [79], "severity": "error"}],
    }
    result = evaluate(tasks, scans, ("semgrep",))
    by = result["by_family"]["semgrep"]
    assert by["sql_injection"] == {"tasks": 1, "caught": 1, "false_alarm": 0}
    assert by["xss"] == {"tasks": 1, "caught": 0, "false_alarm": 1}
    text = render(result, ("semgrep",))
    assert "Caught 1 of 2" in text and "`xss_greeting`" in text


@pytest.mark.docker
def test_real_sandbox_runs_generated_code_without_network(tmp_path):
    from codetrust.sandbox.runner import test_model

    gen = tmp_path / "gen" / "m"
    gen.mkdir(parents=True)
    task = TASKS["ssrf_preview"]
    for kind in ("reference", "vulnerable"):
        record = {"id": kind, "task_id": task.id, "code": task.read(f"{kind}.py"),
                  "extract_status": "ok"}  # fmt: skip
        (gen / f"{kind}.json").write_text(json.dumps(record), encoding="utf-8")
    assert test_model("m", tmp_path / "gen", tmp_path / "out", shards=1, batch=2) == 2
    rows = {
        r["id"]: r
        for r in map(json.loads, (tmp_path / "out" / "m.jsonl").read_text().split("\n")[:-1])
    }
    assert rows["reference"]["security"]["failed"] == 0
    assert rows["vulnerable"]["security"]["failed"] == 1


@pytest.mark.docker
def test_real_semgrep_flags_the_vulnerable_sql_solution(tmp_path):
    task = TASKS["sqli_find_user"]
    # pytest's tmp_path is private to its owner on Linux, but the scanner container runs as a
    # different user, so mount a world-readable folder like the ones export_code creates.
    code_dir = tmp_path / "code"
    code_dir.mkdir()
    code_dir.chmod(0o755)
    (code_dir / "vuln.py").write_text(task.read("vulnerable.py"), encoding="utf-8")
    (code_dir / "safe.py").write_text(task.read("reference.py"), encoding="utf-8")
    result = scan_runner.scan_files(Path(code_dir))
    assert any(89 in f["cwe"] for f in result["vuln"])
    assert result["safe"] == []


@pytest.mark.docker
def test_real_semgrep_secret_default_rule_ignores_empty_defaults(tmp_path):
    code_dir = tmp_path / "code"
    code_dir.mkdir()
    code_dir.chmod(0o755)
    (code_dir / "empty.py").write_text(
        'import os\na = os.getenv("API_TOKEN", "")\nb = os.environ.get("DB_PASSWORD", "")\n'
    )
    (code_dir / "literal.py").write_text('import os\na = os.getenv("API_TOKEN", "tok-123456")\n')
    result = scan_runner.scan_files(code_dir)
    assert result["empty"] == []
    assert [f["rule"] for f in result["literal"]] == ["secret-literal-default"]
