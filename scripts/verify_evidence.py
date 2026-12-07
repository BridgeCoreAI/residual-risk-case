"""Validate evidence manifests from this CI checkout. Not external provenance."""
import glob
import json
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.evidence_provenance import verify_artifact


def main():
    root = Path(__file__).resolve().parent.parent
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    files = [p for p in (root / "evidence").glob("evidence-*.json")
             if not p.name.endswith(".manifest.json")]
    if not files:
        raise SystemExit("FAIL: no generated evidence")
    verified = 0
    for path in files:
        record = json.loads(path.read_text())
        if record.get("conditions", {}).get("commit") != commit:
            print(path.name + ": HISTORICAL_UNVERIFIED (not current checkout)")
            continue
        result = verify_artifact(
            path, path.with_suffix(".manifest.json"),
            expected_commit=commit, control_source=root / "src" / "purpose_gate.py"
        )
        print(path.name + ": " + result["status"])
        verified += 1
    if verified < 1:
        raise SystemExit("FAIL: no artifact verifies for current checkout")


if __name__ == "__main__":
    main()
