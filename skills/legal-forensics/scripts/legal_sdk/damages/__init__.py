"""Damages subpackage for trebling, interest, and adverse exposure modeling."""
from legal_sdk.damages.calculator import DamagesCalculator
from legal_sdk.damages.exposure import DefendantExposureProfile, ExposureMatrixEngine

__all__ = [
    "DamagesCalculator",
    "DefendantExposureProfile",
    "ExposureMatrixEngine",
]
