from streamlit.testing.v1 import AppTest

from codetrust import dashboard_data as dd
from codetrust.paths import ROOT
from codetrust.scan import live
from tests.test_dashboard_data import scores_frame


def test_dashboard_runs_without_errors_on_scored_data(tmp_path, monkeypatch):
    path = tmp_path / "scores.csv"
    scores_frame().to_csv(path, index=False)
    monkeypatch.setattr(dd, "SCORES", path)
    app = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=120).run()
    assert not app.exception
    assert app.title[0].value == "CodeTrust"
    assert len(app.tabs) == 6


def test_try_it_tab_shows_findings_for_a_snippet(tmp_path, monkeypatch):
    path = tmp_path / "scores.csv"
    scores_frame().to_csv(path, index=False)
    monkeypatch.setattr(dd, "SCORES", path)
    finding = {"rule": "demo-rule", "cwe": [89], "severity": "error", "line": 3, "message": "why"}
    monkeypatch.setattr(live, "engine", lambda: "local")
    monkeypatch.setattr(live, "analyse", lambda code: [finding])
    app = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=120).run()
    assert not app.exception
    assert any("1 finding" in e.value for e in app.error)
    assert "def " in app.text_area[0].value  # the one-click example is already loaded
    before = app.session_state["snippet"]
    app.selectbox(key="example").select_index(1).run()
    assert not app.exception
    assert app.session_state["snippet"].strip() and app.session_state["snippet"] != before


def test_try_it_tab_explains_when_no_scanner_is_installed(tmp_path, monkeypatch):
    path = tmp_path / "scores.csv"
    scores_frame().to_csv(path, index=False)
    monkeypatch.setattr(dd, "SCORES", path)
    monkeypatch.setattr(live, "engine", lambda: None)
    app = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=120).run()
    assert not app.exception
    assert not any("not installed" in i.value for i in app.info)  # examples still work
    app.text_area(key="snippet").set_value("x = 1  # pasted").run()
    assert any("not installed" in i.value for i in app.info)


def test_dashboard_explains_what_to_do_when_there_are_no_results(tmp_path, monkeypatch):
    monkeypatch.setattr(dd, "SCORES", tmp_path / "missing.csv")
    app = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=60).run()
    assert not app.exception
    assert "No results yet" in app.warning[0].value


def test_pasted_code_is_scanned_live_but_examples_are_answered_from_saved_findings(
    tmp_path, monkeypatch
):
    path = tmp_path / "scores.csv"
    scores_frame().to_csv(path, index=False)
    monkeypatch.setattr(dd, "SCORES", path)
    calls = []
    finding = {"rule": "r", "cwe": [78], "severity": "error", "line": 1, "message": "m"}
    monkeypatch.setattr(live, "engine", lambda: "local")
    monkeypatch.setattr(live, "analyse", lambda code: calls.append(code) or [finding])
    app = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=120).run()
    assert calls == []  # the starting example needed no scan
    app.text_area(key="snippet").set_value("import os\nos.system(cmd)  # pasted").run()
    assert calls == ["import os\nos.system(cmd)  # pasted"]
    assert any("1 finding" in e.value for e in app.error)
