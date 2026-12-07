"""Run the control tests, write a dated evidence record, and compute residual risk from it.

Usage: python scripts/run_evidence.py [--tester NAME] [--out evidence]
The evidence record answers: what was tested, when, by whom, under what conditions.
"""
import argparse, json, os, platform, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.rating import rate, residual, REDUCTION_RULE  # noqa: E402
from src.simulate import run_all, summary as sim_summary  # noqa: E402
from src.decision_attestation import fingerprint  # noqa: E402
from src.assurance_validation import DEMO_BASELINE_CONTEXT  # noqa: E402
import hashlib  # noqa: E402


def git(*a):
    try:
        return subprocess.check_output(["git", *a], cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "unavailable"



def verify_required_tests(cases, manifest, pytest_exit):
    """Only explicitly listed, fully executed tests can support a pass."""
    required = manifest["required"]
    detail = []
    seen = {dim: {} for dim in required}
    for case in cases:
        name = case.get("name", "")
        base = name.split("[", 1)[0]
        for dim, tests in required.items():
            if base not in tests:
                continue
            markers = {child.tag for child in case}
            ok = not markers.intersection({"failure", "error", "skipped"})
            seen[dim].setdefault(base, []).append(ok)
            detail.append({"test": name, "result": "pass" if ok else "fail"})
    summary = {}
    for dim, tests in required.items():
        complete = all(
            len(seen[dim].get(name, [])) == count
            and all(seen[dim].get(name, []))
            for name, count in tests.items()
        )
        summary[dim] = "pass" if pytest_exit == 0 and complete else "fail"
    return summary, detail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tester", default=os.environ.get("GITHUB_ACTOR", "local-run"))
    ap.add_argument("--out", default="evidence")
    args = ap.parse_args()

    scenario = json.loads((ROOT / "risk_register" / "geo-001.json").read_text())
    report = ROOT / ".pytest_report.json"
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml", str(ROOT / ".junit.xml")],
                          cwd=ROOT, text=True, capture_output=True)
    if proc.returncode != 0:
        print(proc.stdout[-12000:], file=sys.stderr)
        print(proc.stderr[-4000:], file=sys.stderr)
    import xml.etree.ElementTree as ET
    cases = list(ET.parse(ROOT / ".junit.xml").getroot().iter("testcase"))
    manifest = json.loads((ROOT / "risk_register" / "geo-001-required-tests.json").read_text())
    summary, detail = verify_required_tests(cases, manifest, proc.returncode)

    now = datetime.now(timezone.utc)
    evidence = {
        "scenario_id": scenario["id"],
        "control": scenario["control"]["name"],
        "tested_at": now.isoformat(),
        "tested_by": args.tester,
        "operating_context_hash": fingerprint(DEMO_BASELINE_CONTEXT),
        "conditions": {
            "commit": git("rev-parse", "HEAD"),
            "source_sha256": hashlib.sha256((ROOT / "src" / "purpose_gate.py").read_bytes()).hexdigest(),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "environment": "CI" if os.environ.get("GITHUB_ACTIONS") else "local",
            "data": "synthetic records only; fixed clock 2026-11-13T12:00Z for time-based tests",
        },
        "results": summary,
        "test_count": len(detail),
        "tests": detail,
    }
    inherent = rate(scenario["inherent"]["likelihood"], scenario["inherent"]["impact"])
    outcome = {
        "inherent": inherent,
        "residual_if_tested": residual(inherent, evidence, now),
        "residual_if_untested": residual(inherent, None, now),
        "rule": REDUCTION_RULE,
        "note": "Illustrative ratings. The reduction rule is a recorded judgment, not a derived value. The risk owner decides treat, monitor or accept.",
    }
    evidence["outcome"] = outcome
    evidence["simulation"] = {
        "description": "Fixed stream of 32 synthetic read requests (8 purposes x 4 consent states), run with the gate, a deliberately defective fixture, and no control. Leak = allowed although it should have been refused.",
        "results": sim_summary(run_all()),
    }
    evidence["conditions"]["ci_run"] = os.environ.get("GITHUB_RUN_ID", "not a CI run")
    evidence["conditions"]["ci_attempt"] = os.environ.get("GITHUB_RUN_ATTEMPT", "n/a")

    out = ROOT / args.out
    out.mkdir(exist_ok=True)
    path = out / f"evidence-{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    path.write_text(json.dumps(evidence, indent=2))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = path.with_suffix(".manifest.json")
    manifest.write_text(json.dumps({
        "file": path.name,
        "sha256": digest,
        "canonical_sha256": fingerprint(evidence),
        "control_sha256": evidence["conditions"]["source_sha256"],
        "commit": evidence["conditions"]["commit"],
        "created_at": now.isoformat(),
    }, indent=2))
    for f in (".junit.xml", ".pytest_report.json"):
        (ROOT / f).unlink(missing_ok=True)
    print(json.dumps({"evidence_file": str(path.relative_to(ROOT)), "results": summary,
                      "inherent": f"{inherent['score']} {inherent['band']}",
                      "residual": f"{outcome['residual_if_tested']['score']} {outcome['residual_if_tested']['band']}",
                      "rationale": outcome["residual_if_tested"]["rationale"]}, indent=2))
    sys.exit(0 if all(v == "pass" for v in summary.values()) else 1)


if __name__ == "__main__":
    main()
