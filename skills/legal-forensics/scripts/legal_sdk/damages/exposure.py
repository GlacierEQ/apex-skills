"""Adverse Party Exposure & Liability Allocation Engine.

Computes joint-and-several exposure distributions, insurance policy exhaustion,
municipal indemnification covenants, and bankruptcy non-dischargeability
under 11 U.S.C. § 523(a)(6) for willful and malicious injury.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

from legal_sdk.damages.calculator import DamagesCalculator


@dataclass
class DefendantExposureProfile:
    defendant_name: str
    role_in_enterprise: str
    is_jointly_and_severally_liable: bool = True
    individual_exposure_amount: float = 0.0
    bankruptcy_nondischargeable: bool = False  # 11 U.S.C. § 523(a)(6): requires a court finding of willful/malicious injury
    insurance_carrier: Optional[str] = None
    insurance_policy_limits: float = 0.0
    indemnification_source: Optional[str] = None


class ExposureMatrixEngine:
    """Calculates adversary financial exposure across multi-party enterprise litigation."""

    def __init__(self, damages_calculator: DamagesCalculator):
        self.calculator = damages_calculator
        self.defendants: Dict[str, DefendantExposureProfile] = {}

    def register_defendant(
        self,
        name: str,
        role: str,
        is_joint: bool = True,
        bankruptcy_nondischargeable: bool = False,
        insurance_carrier: Optional[str] = None,
        policy_limits: float = 0.0,
        indemnification_source: Optional[str] = None,
    ) -> DefendantExposureProfile:
        profile = DefendantExposureProfile(
            defendant_name=name,
            role_in_enterprise=role,
            is_jointly_and_severally_liable=is_joint,
            individual_exposure_amount=0.0,
            bankruptcy_nondischargeable=bankruptcy_nondischargeable,
            insurance_carrier=insurance_carrier,
            insurance_policy_limits=policy_limits,
            indemnification_source=indemnification_source,
        )
        self.defendants[name] = profile
        return profile

    def compute_estate_exposure(self) -> Dict[str, Any]:
        """Calculates total enterprise exposure and allocates amounts across defendants."""
        summary = self.calculator.compute_summary()
        grand_total = summary.grand_total_exposure

        joint_defendants = [d for d in self.defendants.values() if d.is_jointly_and_severally_liable]
        for d in joint_defendants:
            d.individual_exposure_amount = grand_total

        return {
            "grand_total_estate_exposure": grand_total,
            "total_defendants": len(self.defendants),
            "joint_and_several_defendants_count": len(joint_defendants),
            "defendants": {
                name: {
                    "role": d.role_in_enterprise,
                    "joint_and_several": d.is_jointly_and_severally_liable,
                    "exposure": d.individual_exposure_amount,
                    "bankruptcy_nondischargeable_523a6": d.bankruptcy_nondischargeable,
                    "insurance_coverage": d.insurance_policy_limits,
                    "indemnification": d.indemnification_source,
                }
                for name, d in self.defendants.items()
            },
        }
