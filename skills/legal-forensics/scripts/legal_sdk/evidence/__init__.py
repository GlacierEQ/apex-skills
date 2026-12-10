"""Evidence subpackage for FRE 902 authentication, chain of custody, and spoliation auditing."""
from legal_sdk.evidence.chain_of_custody import ChainOfCustodyLedger
from legal_sdk.evidence.fre902 import FRE902Engine
from legal_sdk.evidence.spoliation import SpoliationDetector, SpoliationFinding

__all__ = [
    "ChainOfCustodyLedger",
    "FRE902Engine",
    "SpoliationDetector",
    "SpoliationFinding",
]
