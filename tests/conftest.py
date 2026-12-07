"""Each pytest test uses its own authoritative synthetic receipt ledger.

This avoids an accidental reliance on caller-supplied SQLite paths when
validating GEO-001 risk acceptance. No production ledger/IAM is provided.
"""
import pytest

@pytest.fixture(autouse=True)
def synthetic_authoritative_ledger(tmp_path, monkeypatch):
    monkeypatch.setenv("GEO001_LEDGER_PATH", str(tmp_path / "receipts.sqlite"))
