"""Strict, dependency-free data contracts for the first HTA-1 implementation slice.

These models validate structure and local invariants. They do not authenticate
identities, verify signatures, or establish that a scientific claim is true.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

_NODE_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._:-]{2,127}$")
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_VERSION = re.compile(r"^[0-9]+\.[0-9]+(?:\.[0-9]+)?$")


class NodeOperationalState(str, Enum):
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    READY = "READY"
    DEGRADED = "DEGRADED"
    DRAINING = "DRAINING"
    STOPPING = "STOPPING"
    FAILED = "FAILED"


class NodeTrustState(str, Enum):
    QUARANTINED = "QUARANTINED"
    VERIFIED = "VERIFIED"
    TRUSTED_LIMITED = "TRUSTED_LIMITED"
    TRUSTED = "TRUSTED"
    REVOKED = "REVOKED"


class PolicyOutcome(str, Enum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    DEFER = "DEFER"


@dataclass(frozen=True)
class ResourceBudget:
    cpu_seconds: int
    memory_bytes: int
    wall_seconds: int
    storage_bytes: int
    network_bytes: int = 0
    max_concurrency: int = 1
    max_child_tasks: int = 0

    def __post_init__(self) -> None:
        for name, value in self.to_dict().items():
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.cpu_seconds == 0 or self.memory_bytes == 0 or self.wall_seconds == 0:
            raise ValueError("cpu_seconds, memory_bytes and wall_seconds must be positive")
        if self.max_concurrency < 1:
            raise ValueError("max_concurrency must be at least 1")

    def to_dict(self) -> dict[str, int]:
        return {
            "cpu_seconds": self.cpu_seconds,
            "memory_bytes": self.memory_bytes,
            "wall_seconds": self.wall_seconds,
            "storage_bytes": self.storage_bytes,
            "network_bytes": self.network_bytes,
            "max_concurrency": self.max_concurrency,
            "max_child_tasks": self.max_child_tasks,
        }

    def fits_within(self, ceiling: "ResourceBudget") -> bool:
        return all(value <= ceiling.to_dict()[key] for key, value in self.to_dict().items())


@dataclass(frozen=True)
class NodeManifest:
    node_id: str
    node_type: str
    software_version: str
    protocol_version: str
    public_key_fingerprint: str
    capabilities: tuple[str, ...]
    resource_ceiling: ResourceBudget
    policy_version: str
    operational_state: NodeOperationalState = NodeOperationalState.STOPPED
    trust_state: NodeTrustState = NodeTrustState.QUARANTINED
    schema_version: str = "1.0"

    def __post_init__(self) -> None:
        if not _NODE_ID.fullmatch(self.node_id):
            raise ValueError("node_id must be 3-128 safe identifier characters")
        for name in ("node_type", "software_version", "protocol_version", "policy_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.public_key_fingerprint, str) or not _DIGEST.fullmatch(self.public_key_fingerprint):
            raise ValueError("public_key_fingerprint must be a lowercase SHA-256 fingerprint")
        if not isinstance(self.capabilities, tuple) or any(not isinstance(item, str) or not item.strip() for item in self.capabilities):
            raise ValueError("capabilities must be a tuple of non-empty strings")
        if len(set(self.capabilities)) != len(self.capabilities):
            raise ValueError("capabilities must not contain duplicates")
        if self.operational_state != NodeOperationalState.STOPPED or self.trust_state != NodeTrustState.QUARANTINED:
        if not isinstance(self.resource_ceiling, ResourceBudget):
            raise ValueError("resource_ceiling must be a ResourceBudget")
        if not isinstance(self.operational_state, NodeOperationalState) or not isinstance(self.trust_state, NodeTrustState):
            raise ValueError("node states must use their declared enum types")
        if not _VERSION.fullmatch(self.schema_version):
            raise ValueError("unsupported schema_version format")


@dataclass(frozen=True)
class ApprovalRecord:
    approval_id: str
    request_id: str
    approved_by: str
    action: str
    resource: str
    expires_at: int

    def __post_init__(self) -> None:
        for name in ("approval_id", "request_id", "approved_by", "action", "resource"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if isinstance(self.expires_at, bool) or not isinstance(self.expires_at, int) or self.expires_at <= 0:
            raise ValueError("expires_at must be a positive Unix timestamp")


@dataclass(frozen=True)
class OperationRequest:
    request_id: str
    principal: str
    action: str
    resource: str
    requested_scope: str
    policy_version: str
    budget: ResourceBudget
    expires_at: int
    idempotency_key: str
    approval: ApprovalRecord | None = None

    def __post_init__(self) -> None:
        for name in ("request_id", "principal", "action", "resource", "requested_scope", "policy_version", "idempotency_key"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if isinstance(self.expires_at, bool) or not isinstance(self.expires_at, int) or self.expires_at <= 0:
            raise ValueError("expires_at must be a positive Unix timestamp")
        if self.approval is not None and self.approval.request_id != self.request_id:
            raise ValueError("approval request_id does not match operation request")


@dataclass(frozen=True)
class PolicyDecision:
    outcome: PolicyOutcome
    reason: str
    policy_version: str
    request_id: str
    audit_required: bool = True


@dataclass(frozen=True)
class ResearchArtifact:
    artifact_type: str
    media_type: str
    creator_node_id: str
    software_version: str
    content: bytes = field(repr=False)
    source_digests: tuple[str, ...] = ()
    schema_version: str = "1.0"

    def __post_init__(self) -> None:
        for name in ("artifact_type", "media_type", "creator_node_id", "software_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.content, bytes):
            raise ValueError("content must be bytes")
        if any(not _DIGEST.fullmatch(item) for item in self.source_digests):
            raise ValueError("source_digests must contain lowercase SHA-256 digests")
        if not _VERSION.fullmatch(self.schema_version):
            raise ValueError("unsupported schema_version format")

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.content).hexdigest()

    def canonical_metadata(self) -> bytes:
        metadata: Mapping[str, Any] = {
            "artifact_type": self.artifact_type,
            "media_type": self.media_type,
            "creator_node_id": self.creator_node_id,
            "software_version": self.software_version,
            "source_digests": list(self.source_digests),
            "schema_version": self.schema_version,
            "content_sha256": self.sha256,
        }
        return json.dumps(metadata, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
