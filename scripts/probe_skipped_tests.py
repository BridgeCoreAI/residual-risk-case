"""Claude SM-H1 end-to-end regression: skip required operation tests.

Copies only research code to an isolated temp directory. Never edits the
checked-out source. Runner must exit nonzero and refuse residual reduction.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    with tempfile.TemporaryDirectory(prefix="geo001-skipped-evidence-") as directory:
        work = Path(directory)
        for folder in ("src", "tests", "scripts", "risk_register"):
            shutil.copytree(ROOT / folder, work / folder,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (work / "conftest.py").write_text(
            "import pytest\n"
            "def pytest_collection_modifyitems(items):\n"
            "    for item in items:\n"
            "        if item.name.startswith('test_operation_'):\n"
            "            item.add_marker(pytest.mark.skip(reason='SM-H1 regression'))\n"
        )
        result = subprocess.run(
            [sys.executable, "scripts/run_evidence.py", "--out", "probe_evidence"],
            cwd=work, text=True, capture_output=True
        )
        records = [p for p in (work / "probe_evidence").glob("evidence-*.json")
                   if not p.name.endswith(".manifest.json")]
        if len(records) != 1:
            raise AssertionError("exactly one failed evidence record expected; exit=" + str(result.returncode) + " stdout=" + result.stdout[-2500:] + " stderr=" + result.stderr[-2500:])
        evidence = json.loads(records[0].read_text())
        assert result.returncode != 0, "skipped required operation tests were accepted"
        assert evidence["results"]["operation"] == "fail"
        assert evidence["outcome"]["residual_if_tested"]["score"] == 20
        assert any(
            t["test"].startswith("test_operation_") and t["result"] == "fail"
            for t in evidence["tests"]
        )
        print("SM-H1 verified: skipped required tests blocked; operation=fail; residual=20")


if __name__ == "__main__":
    main()
