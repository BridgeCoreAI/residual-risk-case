> **Initial high-finding remediation snapshot — superseded for latest status.** This records the first corrective phase (104 tests). Later work covers the remaining medium and low findings and the current evidence is in the [17-finding tracker](claude-review-all-findings-tracker.md). The historical findings and limitations below remain retained for traceability.

# GEO-001 Part 3 — Claude second-model remediation record

**Date:** 2026-12-06 (Eastern Time)  
**Identifier convention:** **Second-Model Review (SM)** denotes findings from Claude's AI-assisted code review; H = High, M = Medium, L = Low. The SM prefix is our internal tracking convention.  
**Source:** `GEO-001_Part3_Second_Model_Technical_Review.md`, Claude second-model review of commit `57f2c480` and supplied adversarial scripts.  
**Scope:** Synthetic research only; not independently audited, externally authenticated, or certified.  
**Branch:** `feature/part-3-risk-boundaries`. `main` and publication remain unchanged.

## Correction summary

| Finding | Correction | Tests / evidence | Scope disposition |
|---|---|---|---|
| SM-H1: skipped tests counted as passes | `scripts/run_evidence.py` now validates a committed manifest of required tests and parameter counts; skipped, errored, missing tests, or nonzero pytest exit fail required dimensions | `tests/test_claude_high_findings.py`; standalone `scripts/probe_skipped_tests.py` reproduces an all-operation-skipped run and asserts exit failure, operation fail, residual 20 | **Corrected for required manifest tests** |
| SM-H2: verifier trusts false counters | `recompute_verified_assessment()` independently executes the deterministic 32-request simulation and requires exact equality of all gate-on summary fields including `chain_head`, `over_blocks`, and counts | Signed counter mutation regressions and independent replay in `tests/test_claude_high_findings.py` | **Corrected for fixed synthetic simulation** |
| SM-H3: arbitrary caller clock | `validate_and_record()` compares the claimed evaluation time with the verifier host's UTC clock and rejects divergence beyond 60 seconds | Backdated and forward-dated clock regression tests | **Corrected for major backdating within host-clock assumptions** |
| SM-H4: caller-chosen baseline; evidence not bound to context | Current research baseline is pinned in code, and the evidence record must include the exact operating-context digest; caller baseline substitutions do not suppress changes | Changed-control version, baseline substitution, and mismatched evidence-context tests | **Corrected for this fixed research baseline only** |
| SM-M6: shared mutable control/test oracle | Each Gate receives an independent deep copy of its policy; the deterministic expected-result oracle uses an immutable permitted-purpose set | Changing a gate's policy cannot change the oracle and produces detectable unauthorized reads | **Shared-oracle weakness corrected** |

## Verification

GitHub Actions run: https://github.com/BridgeCoreAI/residual-risk-case/actions/runs/47748090107

The run at executable commit `8414587929aa4b132acd97e8ac6328c60113bd40`
completed successfully on Python 3.10 and 3.12, including:

- The expanded Part 3 governance test suite (104 passing tests per Python version).
- The original `run_evidence.py` and `run_recovery.py` steps.
- An end-to-end isolated attack that adds a pytest hook skipping all operation
  tests. The runner correctly exited nonzero, marked operation `fail`, and
  kept residual risk at 20 Critical. The CI probe step itself passed because
  it **expected and verified** this rejection.

## Important limitations (retain as open)

1. **Test manifest custody:** The manifest is committed in Git, not signed and
   independently approved by an external test authority. A malicious actor
   able to change both implementation and manifest can still manipulate claims.
2. **External provenance:** The verifier replays the local code's deterministic
   simulation. It does not authenticate a real GitHub Actions run or prove
   evidence was independently generated at the claimed commit.
3. **Trusted time:** The verifier uses the local host clock, not an independently
   attested secure clock. The 60-second acceptance window remains a design
   assumption and the API still accepts `now` for compatibility.
4. **Trusted baseline:** The demonstrator pins a fixed synthetic baseline in
   Python source. It is not a production configuration registry, inventory,
   incident monitor, or tamper-evident decision ledger.
5. **Part 2 recovery / consent validation:** Claude's other medium findings,
   including consent type confusion and source-file/retest behavioral binding,
   remain pending separate review.
6. **Governance policy and publication:** The original Part 2 phrase "Medium
   or below without owner sign-off" has not been superseded by an approved
   enterprise policy. Fictional monetary amounts cannot establish actual
   organizational risk capacity.

**Release status:** The four high-severity synthetic bypass demonstrations
and shared oracle finding have corrective code and passing regressions. This
record is an assistant-led remediation verification, not closure by Claude
or a separate human reviewer. **No merge or assurance publication approval.**
