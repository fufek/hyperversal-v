"""Executable HTA-1 architecture contracts and constitutional primitives."""

from .communication import (
    CommunicationError, MeshNetworkSimulator, MessageDelivery, MessageEnvelope,
    PendingMessage, envelope_signing_bytes,
)
from .audit import AuditIntegrityError, HashChainAuditLog
from .durable_queue import DurableMessageQueue, DurableQueueError, QueueRecoveryReport
from .delivery import (DeliveryAcknowledgement, DeliveryProtocolError, DurableMessageReceiver, ReceiveResult, acknowledgement_signing_bytes)
from .contracts import (
    ApprovalRecord, NodeManifest, NodeOperationalState, NodeTrustState,
    OperationRequest, PolicyDecision, PolicyOutcome, ResearchArtifact, ResourceBudget,
)
from .evidence import EvidenceIntegrityError, ImmutableEvidenceStore
from .inheritance import (
    InheritanceApproval, InheritanceError, InheritanceStage,
    evaluation_report_digest, stage_inheritance,
)
from .evaluator import (
    EvaluationCheck, EvaluationCriterion, EvaluationError, EvaluationPolicy,
    EvaluationReport, evaluate_candidate,
)
from .node_runtime import NodeActivationError, NodeAuditError, NodeLifecycleController, NodeRuntimeSnapshot
from .memory_integrity import (
    ArchiveCheckpoint, ArchiveTransitionReport, IntegrityFinding,
    MemoryIntegrityError, ReplicaComparison, checkpoint_digest,
    checkpoint_from_archive, compare_replica_inventories,
    inspect_archive_transition,
)
from .portable_memory import (
    PortableArchiveError, PortableArchiveReport, build_portable_archive,
    load_portable_archive, verify_portable_archive,
)
from .variation import (
    VariationChange, VariationComparison, VariationError, VariationProposal,
    apply_proposal, compare_variation, configuration_digest,
)

__all__ = [
    "CommunicationError", "MeshNetworkSimulator", "MessageDelivery",
    "DurableMessageQueue", "DurableQueueError", "QueueRecoveryReport",
    "DeliveryAcknowledgement", "DeliveryProtocolError", "DurableMessageReceiver",
    "ReceiveResult", "acknowledgement_signing_bytes",
    "MessageEnvelope", "PendingMessage", "envelope_signing_bytes",
    "ApprovalRecord", "AuditIntegrityError", "EvidenceIntegrityError",
    "HashChainAuditLog", "ImmutableEvidenceStore", "NodeManifest",
    "NodeActivationError", "NodeAuditError", "NodeLifecycleController",
    "NodeOperationalState", "NodeRuntimeSnapshot", "NodeTrustState", "OperationRequest",
    "PolicyDecision", "PolicyOutcome", "ResearchArtifact", "ResourceBudget",
    "InheritanceApproval", "InheritanceError", "InheritanceStage",
    "evaluation_report_digest", "stage_inheritance",
    "ArchiveCheckpoint", "ArchiveTransitionReport", "IntegrityFinding",
    "MemoryIntegrityError", "ReplicaComparison", "checkpoint_digest",
    "checkpoint_from_archive", "compare_replica_inventories",
    "inspect_archive_transition",
    "PortableArchiveError", "PortableArchiveReport", "build_portable_archive",
    "load_portable_archive", "verify_portable_archive",
    "DistributedEvaluation", "DistributedEvidenceError", "NodeEvidenceResult",
    "PeerEvaluationEnvelope", "compare_peer_evaluations", "envelope_signing_bytes",
    "EvaluationCheck", "EvaluationCriterion", "EvaluationError", "EvaluationPolicy",
    "EvaluationReport", "evaluate_candidate",
    "VariationChange", "VariationComparison", "VariationError", "VariationProposal",
    "apply_proposal", "compare_variation", "configuration_digest",
]

from .distributed_evidence import (
    DistributedEvaluation, DistributedEvidenceError, NodeEvidenceResult,
    PeerEvaluationEnvelope, compare_peer_evaluations, envelope_signing_bytes,
)
