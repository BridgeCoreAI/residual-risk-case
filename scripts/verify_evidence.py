"""Validate evidence manifests from this CI checkout. Not external provenance."""
import glob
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
    for path in files:
        result = verify_artifact(
            path, path.with_suffix(".manifest.json"),
            expected_commit=commit, control_source=root / "src" / "purpose_gate.py"
        )
        print(path.name + ": " + result["status"])


if __name__ == "__main__":
    main()
