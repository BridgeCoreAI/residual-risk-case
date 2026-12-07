"""Research-only binding of generated evidence to its local artifact manifest.

The manifest does not authenticate the issuer or protect against somebody
editing both source and manifest. Its role is to detect accidental or partial
tampering and bind an artifact to the checked-out source and scenario.
"""
import hashlib
import json
from pathlib import Path

from .decision_attestation import fingerprint
from .simulate import run_all, summary


class EvidenceArtifactError(ValueError):
    pass


def verify_artifact(evidence_path, manifest_path, *, expected_commit, control_source):
    file_path, manifest_file = Path(evidence_path), Path(manifest_path)
    raw = file_path.read_bytes()
    record = json.loads(raw)
    manifest = json.loads(manifest_file.read_text())
    source_hash = hashlib.sha256(Path(control_source).read_bytes()).hexdigest()
    if file_path.name != manifest.get("file"):
        raise EvidenceArtifactError("manifest filename differs")
    if hashlib.sha256(raw).hexdigest() != manifest.get("sha256"):
        raise EvidenceArtifactError("artifact raw digest mismatch")
    if fingerprint(record) != manifest.get("canonical_sha256"):
        raise EvidenceArtifactError("artifact canonical digest mismatch")
    if source_hash != manifest.get("control_sha256"):
        raise EvidenceArtifactError("control source digest mismatch")
    if record.get("conditions", {}).get("source_sha256") != source_hash:
        raise EvidenceArtifactError("evidence not tied to current control file")
    if not isinstance(expected_commit, str) or record["conditions"].get("commit") != expected_commit:
        raise EvidenceArtifactError("evidence commit not the expected checkout")
    if manifest.get("commit") != expected_commit:
        raise EvidenceArtifactError("manifest commit not the expected checkout")
    if record.get("scenario_id") != "GEO-001":
        raise EvidenceArtifactError("unexpected scenario")
    if record.get("simulation", {}).get("results") != summary(run_all()):
        raise EvidenceArtifactError("recorded simulation does not match local rerun")
    for dimension in ("design", "implementation", "operation", "recovery"):
        if record.get("results", {}).get(dimension) != "pass":
            raise EvidenceArtifactError("failed or incomplete evidence dimension")
    return {"status": "LOCAL_ARTIFACT_CONSISTENT_ONLY", "commit": expected_commit,
            "control_sha256": source_hash, "artifact_sha256": manifest["sha256"]}
