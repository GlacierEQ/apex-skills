from __future__ import annotations


class CloudSDKError(Exception):
    pass

class ProviderNotFoundError(CloudSDKError):
    pass

class CloudExecutionError(CloudSDKError):
    pass

class ParityMismatchError(CloudSDKError):
    pass

class EvidenceIngestionError(CloudSDKError):
    pass
