"""Fidelity subpackage for enforcing legal operator invariants, assertion doctrine, and capability non-diminution."""
from legal_sdk.fidelity.assertion_doctrine import (
    AssertionAuditFinding,
    AssertionReport,
    LegalAssertionEngine,
)
from legal_sdk.fidelity.invariants import (
    LEGAL_OPERATOR_INVARIANTS,
    FidelityInvariantChecker,
)
from legal_sdk.fidelity.non_diminution import (
    REQUIRED_ADVANCE_POLICIES,
    CapabilityNonDiminutionEngine,
)
from legal_sdk.fidelity.pipeline import (
    PIPELINE_STAGES,
    AccusationToProofPipeline,
)

__all__ = [
    "LEGAL_OPERATOR_INVARIANTS",
    "PIPELINE_STAGES",
    "REQUIRED_ADVANCE_POLICIES",
    "AccusationToProofPipeline",
    "AssertionAuditFinding",
    "AssertionReport",
    "CapabilityNonDiminutionEngine",
    "FidelityInvariantChecker",
    "LegalAssertionEngine",
]
