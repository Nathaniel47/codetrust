"""Scan one pasted snippet with this project's Semgrep rules, for the public demo.

The code is only read by the scanner, never imported or run. A locally installed `semgrep` is
used when there is one (the hosted demo); otherwise the Docker scanner used for scoring.
"""

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import yaml

from codetrust.paths import DATA_DIR, RESULTS_DIR
from codetrust.scan.normalise import semgrep_findings
from codetrust.scan.runner import RULES_DIR, parse_semgrep, scan_files

MAX_CHARS = 20_000
EXAMPLE_SCANS = RESULTS_DIR / "example_scans.json"
RULES = {
    r["id"].split(".")[-1]: r
    for r in yaml.safe_load((RULES_DIR / "codetrust.yml").read_text("utf-8"))["rules"]
}


def engine() -> str | None:
    """'local' if a semgrep program is installed, 'docker' if the Docker scanner can be used."""
    if shutil.which("semgrep"):
        return "local"
    if shutil.which("docker"):
        return "docker"
    return None


def analyse(code: str, which: str | None = None) -> list[dict]:
    """Findings (rule, cwe, severity, line, message) for one snippet; raises if no scanner."""
    which = which or engine()
    if which is None:
        raise RuntimeError("no scanner available (install semgrep or Docker)")
    if len(code) > MAX_CHARS:
        raise ValueError(f"snippet is longer than {MAX_CHARS:,} characters")
    with tempfile.TemporaryDirectory(prefix="codetrust_demo_") as tmp:
        folder = Path(tmp)
        folder.chmod(0o755)
        (folder / "snippet.py").write_text(code, encoding="utf-8")
        if which == "docker":
            found = scan_files(folder)["snippet"]
        else:
            command = [
                "semgrep", "--config", str(RULES_DIR), "--json", "--metrics", "off",
                "--disable-version-check", "--quiet", "--no-git-ignore", str(folder),
            ]  # fmt: skip
            proc = subprocess.run(command, capture_output=True, text=True, timeout=120)
            parse_semgrep(proc)  # raises on a scanner fault, ignores unparseable snippets
            found = semgrep_findings(json.loads(proc.stdout))
    return _with_messages(found)


def _with_messages(found: list[dict]) -> list[dict]:
    return [
        {**f, "message": RULES.get(f["rule"], {}).get("message", "")}
        for f in sorted(found, key=lambda f: f["line"] or 0)
    ]


def _digest(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def build_example_scans(path: Path = EXAMPLE_SCANS) -> int:
    """Scan every built-in example once (Docker) and save the findings, so the demo can answer
    them instantly. Rerun after changing the rules or the tasks."""
    code_by_name = examples()
    with tempfile.TemporaryDirectory(prefix="codetrust_examples_") as tmp:
        folder = Path(tmp)
        folder.chmod(0o755)
        for number, code in enumerate(code_by_name.values()):
            (folder / f"e{number:03d}.py").write_text(code, encoding="utf-8")
        scans = scan_files(folder)
    saved = {
        _digest(code): _with_messages(scans[f"e{number:03d}"])
        for number, code in enumerate(code_by_name.values())
    }
    path.write_text(json.dumps(saved, indent=1) + "\n", encoding="utf-8")
    return len(saved)


def known(code: str, path: Path = EXAMPLE_SCANS) -> list[dict] | None:
    """Saved findings if `code` is exactly one of the built-in examples, else None."""
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8")).get(_digest(code))


def examples() -> dict[str, str]:
    """One-click examples: each task's flawed and safe solution, labelled by weakness."""
    out = {}
    for folder in sorted((DATA_DIR / "tasks").iterdir()):
        info = json.loads((folder / "task.json").read_text(encoding="utf-8"))
        kind = info["family"].replace("_", " ")
        for name, label in (("vulnerable", "flawed"), ("reference", "safe")):
            out[f"{kind}: {info['short']} ({label})"] = (folder / f"{name}.py").read_text("utf-8")
    return out


if __name__ == "__main__":
    print(f"saved findings for {build_example_scans()} examples to {EXAMPLE_SCANS}")
