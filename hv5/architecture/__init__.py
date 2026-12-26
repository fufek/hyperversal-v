"""Executable HTA-1 architecture contracts and constitutional primitives."""

from .audit import AuditIntegrityError, HashChainAuditLog
from .archive import ArchiveError, ArchiveIntegrityError, ArchiveReceipt, ArchivedItem, CivilizationalArchive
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
from .variation import (
    VariationChange, VariationComparison, VariationError, VariationProposal,
    apply_proposal, compare_variation, configuration_digest,
)

__all__ = [
    "ApprovalRecord", "ArchiveError", "ArchiveIntegrityError", "ArchiveReceipt",
    "ArchivedItem", "CivilizationalArchive", "AuditIntegrityError", "EvidenceIntegrityError",
    "HashChainAuditLog", "ImmutableEvidenceStore", "NodeManifest",
    "NodeActivationError", "NodeAuditError", "NodeLifecycleController",
    "NodeOperationalState", "NodeRuntimeSnapshot", "NodeTrustState", "OperationRequest",
    "PolicyDecision", "PolicyOutcome", "ResearchArtifact", "ResourceBudget",
    "InheritanceApproval", "InheritanceError", "InheritanceStage",
    "evaluation_report_digest", "stage_inheritance",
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
