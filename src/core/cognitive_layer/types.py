"""
Cognitive Layer Types

Defines data structures for the cognitive session layer.
Separates permanent knowledge from temporary activation state.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Literal, Any
from enum import Enum


class NodeType(str, Enum):
    """Types of knowledge nodes"""
    INPUT = "INPUT"
    CONTEXT = "CONTEXT"
    FEATURE = "FEATURE"
    FINDING = "FINDING"
    PATTERN = "PATTERN"
    CONCEPT = "CONCEPT"
    HYPOTHESIS = "HYPOTHESIS"
    DIAGNOSIS = "DIAGNOSIS"
    DISCRIMINATOR = "DISCRIMINATOR"
    CHECK = "CHECK"
    CONTRADICTION = "CONTRADICTION"
    INHIBITOR = "INHIBITOR"
    ATTENTION = "ATTENTION"
    NOVELTY = "NOVELTY"
    META = "META"


class EdgeType(str, Enum):
    """Types of edges between nodes"""
    SUPPORTS = "SUPPORTS"
    INHIBITS = "INHIBITS"
    REQUIRES = "REQUIRES"
    CONTRADICTS = "CONTRADICTS"
    TRIGGERS = "TRIGGERS"
    PART_OF = "PART_OF"
    CAUSES = "CAUSES"
    ASSOCIATED_WITH = "ASSOCIATED_WITH"
    EXCLUDES = "EXCLUDES"
    MODULATES = "MODULATES"
    CHECKS = "CHECKS"
    CONFIRMS = "CONFIRMS"
    WEAKENS = "WEAKENS"


class ActivationEventType(str, Enum):
    """Types of activation events"""
    INITIAL_INPUT = "INITIAL_INPUT"
    PROPAGATION = "PROPAGATION"
    FEEDBACK_YES = "FEEDBACK_YES"
    FEEDBACK_NO = "FEEDBACK_NO"
    FEEDBACK_UNCERTAIN = "FEEDBACK_UNCERTAIN"
    DECAY = "DECAY"
    INHIBITION = "INHIBITION"
    SNAPSHOT = "SNAPSHOT"
    THRESHOLD_CROSSED = "THRESHOLD_CROSSED"
    CONTEXT_ADDED = "CONTEXT_ADDED"
    CONTEXT_REMOVED = "CONTEXT_REMOVED"
    CONTEXT_RULE_MATCHED = "CONTEXT_RULE_MATCHED"
    CONTEXT_WEIGHT_PREVIEW = "CONTEXT_WEIGHT_PREVIEW"
    CONTEXT_SKIPPED_LOW_CONFIDENCE = "CONTEXT_SKIPPED_LOW_CONFIDENCE"
    CONTEXT_CONFLICT = "CONTEXT_CONFLICT"
    CONTRADICTION_DETECTED = "CONTRADICTION_DETECTED"
    CONTRADICTION_RECONFIRMED = "CONTRADICTION_RECONFIRMED"
    CONTRADICTION_RESOLVED = "CONTRADICTION_RESOLVED"
    CONTRADICTION_SUPPRESSED = "CONTRADICTION_SUPPRESSED"
    CONTRADICTION_INVALIDATED = "CONTRADICTION_INVALIDATED"
    CONTRADICTION_EFFECT_PREVIEW = "CONTRADICTION_EFFECT_PREVIEW"
    CHECK_GENERATED = "CHECK_GENERATED"
    CHECK_DEDUPLICATED = "CHECK_DEDUPLICATED"
    CHECK_PRIORITIZED = "CHECK_PRIORITIZED"
    CHECK_ANSWERED = "CHECK_ANSWERED"
    CHECK_RESOLVED = "CHECK_RESOLVED"
    CHECK_UNRESOLVED = "CHECK_UNRESOLVED"
    CHECK_SKIPPED = "CHECK_SKIPPED"
    CHECK_INVALIDATED = "CHECK_INVALIDATED"
    CHECK_EFFECT_PREVIEWED = "CHECK_EFFECT_PREVIEWED"
    PATTERN_EVALUATED = "PATTERN_EVALUATED"
    PATTERN_ACTIVATED = "PATTERN_ACTIVATED"
    PATTERN_PROBABLE = "PATTERN_PROBABLE"
    PATTERN_PARTIAL = "PATTERN_PARTIAL"
    PATTERN_CONFLICTED = "PATTERN_CONFLICTED"
    PATTERN_INSUFFICIENT_DATA = "PATTERN_INSUFFICIENT_DATA"
    PATTERN_DEACTIVATED = "PATTERN_DEACTIVATED"
    PATTERN_CHECK_GENERATED = "PATTERN_CHECK_GENERATED"
    PATTERN_CHECK_DEDUPLICATED = "PATTERN_CHECK_DEDUPLICATED"
    PATTERN_CHECK_PRIORITIZED = "PATTERN_CHECK_PRIORITIZED"
    PATTERN_EFFECT_PREVIEWED = "PATTERN_EFFECT_PREVIEWED"
    PATTERN_CONTRADICTION_DETECTED = "PATTERN_CONTRADICTION_DETECTED"
    CONCEPT_EVALUATED = "CONCEPT_EVALUATED"
    CONCEPT_ACTIVATED = "CONCEPT_ACTIVATED"
    CONCEPT_PROBABLE = "CONCEPT_PROBABLE"
    CONCEPT_PARTIAL = "CONCEPT_PARTIAL"
    CONCEPT_CONFLICTED = "CONCEPT_CONFLICTED"
    CONCEPT_INSUFFICIENT_DATA = "CONCEPT_INSUFFICIENT_DATA"
    CONCEPT_DEACTIVATED = "CONCEPT_DEACTIVATED"
    CONCEPT_CHECK_GENERATED = "CONCEPT_CHECK_GENERATED"
    CONCEPT_CONTRADICTION_DETECTED = "CONCEPT_CONTRADICTION_DETECTED"
    CONCEPT_CONTRADICTION_RESOLVED = "CONCEPT_CONTRADICTION_RESOLVED"
    CONCEPT_CHECK_DEDUPLICATED = "CONCEPT_CHECK_DEDUPLICATED"
    CONCEPT_CHECK_PRIORITIZED = "CONCEPT_CHECK_PRIORITIZED"
    CONCEPT_CHECK_ANSWERED = "CONCEPT_CHECK_ANSWERED"
    CONCEPT_CHECK_UNRESOLVED = "CONCEPT_CHECK_UNRESOLVED"
    CONCEPT_EFFECT_PREVIEWED = "CONCEPT_EFFECT_PREVIEWED"
    CONCEPT_RESOLUTION_EVALUATED = "CONCEPT_RESOLUTION_EVALUATED"
    SESSION_EVIDENCE_UPDATED = "SESSION_EVIDENCE_UPDATED"
    CONCEPT_REEVALUATED = "CONCEPT_REEVALUATED"
    CONCEPT_ACTIVATION_CHANGED = "CONCEPT_ACTIVATION_CHANGED"
    CONCEPT_STATUS_CHANGED = "CONCEPT_STATUS_CHANGED"
    CONCEPT_CONTRADICTIONS_REFRESHED = "CONCEPT_CONTRADICTIONS_REFRESHED"
    CONCEPT_CONTRADICTION_APPEARED = "CONCEPT_CONTRADICTION_APPEARED"
    CONCEPT_CONTRADICTION_CLEARED = "CONCEPT_CONTRADICTION_CLEARED"
    CONCEPT_CHECKS_REFRESHED = "CONCEPT_CHECKS_REFRESHED"
    CONCEPT_CHECK_APPEARED = "CONCEPT_CHECK_APPEARED"
    CONCEPT_CHECK_INVALIDATED = "CONCEPT_CHECK_INVALIDATED"
    CURRENT_FOCUS_REFRESHED = "CURRENT_FOCUS_REFRESHED"
    CURRENT_FOCUS_SWITCHED = "CURRENT_FOCUS_SWITCHED"
    CURRENT_FOCUS_CLEARED = "CURRENT_FOCUS_CLEARED"
    EFFECTIVE_EVIDENCE_BUILT = "EFFECTIVE_EVIDENCE_BUILT"
    EFFECTIVE_EVIDENCE_UPDATED = "EFFECTIVE_EVIDENCE_UPDATED"
    EFFECTIVE_EVIDENCE_CONFLICT = "EFFECTIVE_EVIDENCE_CONFLICT"
    PATTERN_REEVALUATED = "PATTERN_REEVALUATED"
    PATTERN_SCORE_CHANGED = "PATTERN_SCORE_CHANGED"
    PATTERN_STATUS_CHANGED = "PATTERN_STATUS_CHANGED"
    REACTIVE_REASONING_STEP_STARTED = "REACTIVE_REASONING_STEP_STARTED"
    REACTIVE_REASONING_STEP_COMPLETED = "REACTIVE_REASONING_STEP_COMPLETED"
    REACTIVE_REASONING_STEP_FAILED = "REACTIVE_REASONING_STEP_FAILED"
    REASONING_DECISION_EVALUATED = "REASONING_DECISION_EVALUATED"
    REASONING_CONTINUE_QUESTIONING = "REASONING_CONTINUE_QUESTIONING"
    REASONING_READY_FOR_HYPOTHESES = "REASONING_READY_FOR_HYPOTHESES"
    REASONING_INSUFFICIENT_DATA = "REASONING_INSUFFICIENT_DATA"
    HYPOTHESIS_EVALUATED = "HYPOTHESIS_EVALUATED"
    HYPOTHESIS_ACTIVATION_CHANGED = "HYPOTHESIS_ACTIVATION_CHANGED"
    HYPOTHESIS_STATUS_CHANGED = "HYPOTHESIS_STATUS_CHANGED"
    HYPOTHESIS_LEADING_SELECTED = "HYPOTHESIS_LEADING_SELECTED"
    HYPOTHESIS_COMPETITION_DETECTED = "HYPOTHESIS_COMPETITION_DETECTED"
    DIFFERENTIAL_EVALUATED = "DIFFERENTIAL_EVALUATED"
    DIFFERENTIAL_LEADING_IDENTIFIED = "DIFFERENTIAL_LEADING_IDENTIFIED"
    DIFFERENTIAL_COMPETITION_DETECTED = "DIFFERENTIAL_COMPETITION_DETECTED"
    DIFFERENTIAL_NOT_READY = "DIFFERENTIAL_NOT_READY"
    DIAGNOSTIC_SUMMARY_BUILT = "DIAGNOSTIC_SUMMARY_BUILT"
    DIAGNOSTIC_LEADING_AVAILABLE = "DIAGNOSTIC_LEADING_AVAILABLE"
    DIAGNOSTIC_DIFFERENTIAL_AVAILABLE = "DIAGNOSTIC_DIFFERENTIAL_AVAILABLE"
    DIAGNOSTIC_SUMMARY_BLOCKED = "DIAGNOSTIC_SUMMARY_BLOCKED"
    DIAGNOSTIC_DATA_INSUFFICIENT = "DIAGNOSTIC_DATA_INSUFFICIENT"


class SessionState(str, Enum):
    """Lifecycle states of cognitive session"""
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    CONVERGED = "CONVERGED"
    STOPPED = "STOPPED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ContextType(str, Enum):
    """Types of contextual facts"""
    STUDY = "STUDY"
    CLINICAL = "CLINICAL"
    ANATOMICAL = "ANATOMICAL"
    TECHNICAL = "TECHNICAL"
    TEMPORAL = "TEMPORAL"
    PATIENT = "PATIENT"
    LOCAL = "LOCAL"
    BACKGROUND = "BACKGROUND"


class EvidenceScope(str, Enum):
    """Scope of evidence (LOCAL vs BACKGROUND)"""
    LOCAL = "LOCAL"
    BACKGROUND = "BACKGROUND"
    GLOBAL = "GLOBAL"
    UNKNOWN = "UNKNOWN"


class ContradictionType(str, Enum):
    """Types of logical contradictions"""
    MUTUAL_EXCLUSION = "mutual_exclusion"
    VALUE_CONFLICT = "value_conflict"
    TEMPORAL_CONFLICT = "temporal_conflict"
    CONTEXT_CONFLICT = "context_conflict"
    HYPOTHESIS_EVIDENCE_CONFLICT = "hypothesis_evidence_conflict"
    REQUIRED_EVIDENCE_MISSING = "required_evidence_missing"
    FORBIDDEN_EVIDENCE_PRESENT = "forbidden_evidence_present"
    SCOPE_CONFLICT = "scope_conflict"
    SOURCE_CONFLICT = "source_conflict"
    STATE_CONFLICT = "state_conflict"
    NUMERIC_CONFLICT = "numeric_conflict"
    LOGICAL_CONFLICT = "logical_conflict"
    # Phase 3B: Concept-level contradictions
    CONCEPT_CONFLICT = "concept_conflict"
    MISSING_CRITICAL_CONCEPT_EVIDENCE = "missing_critical_concept_evidence"
    CONCEPT_REQUIRED_GROUP_UNSATISFIED = "concept_required_group_unsatisfied"
    CONCEPT_CONFLICTING_GROUP_ACTIVE = "concept_conflicting_group_active"
    CONCEPT_POLARITY_CONFLICT = "concept_polarity_conflict"
    CONCEPT_TEMPORAL_CONFLICT = "concept_temporal_conflict"
    CONCEPT_SOURCE_CONFLICT = "concept_source_conflict"
    CONCEPT_MUTUAL_EXCLUSION = "concept_mutual_exclusion"


class ContradictionSeverity(str, Enum):
    """Severity of contradiction"""
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ContradictionStatus(str, Enum):
    """Status of contradiction"""
    ACTIVE = "active"
    RESOLVED = "resolved"
    SUPPRESSED = "suppressed"
    INVALIDATED = "invalidated"


class EvidenceSource(str, Enum):
    """Source of evidence"""
    USER = "user"
    MODEL = "model"
    GRAPH = "graph"
    IMAGE_ANALYSIS = "image_analysis"
    DICOM_METADATA = "dicom_metadata"
    PRIOR_STUDY = "prior_study"
    MANUAL_CONFIRMATION = "manual_confirmation"


class CheckType(str, Enum):
    """Types of checks/actions to resolve uncertainty"""
    ASK_USER = "ask_user"
    VERIFY_INPUT = "verify_input"
    INSPECT_IMAGE = "inspect_image"
    INSPECT_SERIES = "inspect_series"
    MEASURE = "measure"
    CHECK_METADATA = "check_metadata"
    COMPARE_PRIOR = "compare_prior"
    VERIFY_SCOPE = "verify_scope"
    VERIFY_SOURCE = "verify_source"
    CONFIRM_PRESENCE = "confirm_presence"
    CONFIRM_ABSENCE = "confirm_absence"
    RESOLVE_CONTRADICTION = "resolve_contradiction"
    DISCRIMINATE_HYPOTHESES = "discriminate_hypotheses"
    DISCRIMINATE_PATTERNS = "discriminate_patterns"
    DISCRIMINATE_CONCEPTS = "discriminate_concepts"
    REVIEW_REQUIRED_EVIDENCE = "review_required_evidence"


class CheckStatus(str, Enum):
    """Status of a check"""
    PROPOSED = "proposed"
    PENDING = "pending"
    ANSWERED = "answered"
    RESOLVED = "resolved"
    UNRESOLVED = "unresolved"
    SKIPPED = "skipped"
    INVALIDATED = "invalidated"


class CheckSource(str, Enum):
    """Recommended source for getting check answer"""
    USER = "user"
    IMAGE = "image"
    SERIES = "series"
    DICOM_METADATA = "dicom_metadata"
    PRIOR_STUDY = "prior_study"
    MEASUREMENT = "measurement"
    GRAPH = "graph"
    MANUAL_REVIEW = "manual_review"


# ===== Knowledge Graph Structures =====

@dataclass
class KnowledgeNode:
    """Permanent knowledge node (immutable during reasoning)"""
    id: str
    type: NodeType
    label: str
    description: Optional[str] = None

    # Activation parameters
    base_activation: float = 0.0
    threshold: float = 0.25
    decay_rate: float = 0.85

    # Reliability
    reliability: float = 0.9
    priority: float = 1.0

    # Logical constraints
    mutually_exclusive_group: Optional[str] = None
    required_evidence: List[str] = field(default_factory=list)
    forbidden_evidence: List[str] = field(default_factory=list)

    # Metadata
    metadata: Dict = field(default_factory=dict)


@dataclass
class ContextModifier:
    """Context-based modifier for edge weight"""
    context_node_id: str
    multiplier: float
    condition: Optional[str] = None


@dataclass
class KnowledgeEdge:
    """Permanent edge (immutable during reasoning)"""
    id: str
    source_id: str
    target_id: str
    type: EdgeType

    # Weight and reliability
    weight: float
    reliability: float = 0.9

    # Properties
    bidirectional: bool = False
    polarity: str = "excitatory"  # or "inhibitory"

    # Context modifiers (for future use)
    context_modifiers: List[ContextModifier] = field(default_factory=list)

    # Plasticity (Phase 2+)
    plasticity_enabled: bool = False
    min_weight: float = 0.0
    max_weight: float = 1.0

    # Metadata
    metadata: Dict = field(default_factory=dict)


# ===== Temporary Activation State =====

@dataclass
class ActivationEvidence:
    """Record of activation change at a node"""
    source_node_id: Optional[str] = None
    target_node_id: Optional[str] = None
    edge_id: Optional[str] = None
    contribution: float = 0.0
    reason: str = ""
    iteration: int = 0
    event_type: ActivationEventType = ActivationEventType.PROPAGATION
    timestamp_ms: int = 0
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "source_node_id": self.source_node_id,
            "target_node_id": self.target_node_id,
            "edge_id": self.edge_id,
            "contribution": self.contribution,
            "reason": self.reason,
            "iteration": self.iteration,
            "event_type": self.event_type.value,
            "timestamp_ms": self.timestamp_ms,
            "metadata": self.metadata,
        }


@dataclass
class NodeActivationState:
    """Temporary activation state (created fresh for each case)"""
    node_id: str

    # Current values
    activation: float = 0.0
    previous_activation: float = 0.0
    confidence: float = 0.0
    attention: float = 0.0

    # Iteration tracking
    iteration: int = 0
    last_updated: int = 0

    # Delta change
    delta: float = 0.0

    # History
    activated_by: List[ActivationEvidence] = field(default_factory=list)
    inhibited_by: List[ActivationEvidence] = field(default_factory=list)
    contradictions: List[str] = field(default_factory=list)

    # State
    is_above_threshold: bool = False

    def add_excitatory_evidence(self, evidence: ActivationEvidence):
        """Record excitatory evidence"""
        evidence.target_node_id = self.node_id
        self.activated_by.append(evidence)

    def add_inhibitory_evidence(self, evidence: ActivationEvidence):
        """Record inhibitory evidence"""
        evidence.target_node_id = self.node_id
        self.inhibited_by.append(evidence)

    def get_total_excitation(self) -> float:
        """Sum of all excitatory contributions"""
        return sum(e.contribution for e in self.activated_by if e.contribution > 0)

    def get_total_inhibition(self) -> float:
        """Sum of all inhibitory contributions"""
        return sum(abs(e.contribution) for e in self.inhibited_by if e.contribution < 0)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "node_id": self.node_id,
            "activation": self.activation,
            "previous_activation": self.previous_activation,
            "delta": self.delta,
            "confidence": self.confidence,
            "attention": self.attention,
            "iteration": self.iteration,
            "is_above_threshold": self.is_above_threshold,
            "num_excitations": len(self.activated_by),
            "num_inhibitions": len(self.inhibited_by),
            "num_contradictions": len(self.contradictions),
        }


# ===== Session Configuration =====

@dataclass
class CognitiveSessionConfig:
    """Configuration for cognitive session"""
    # Memory management
    max_history_events: int = 10000
    snapshot_interval: int = 5
    trace_enabled: bool = True
    retain_completed_session: bool = False

    # Convergence control
    max_iterations: int = 100
    convergence_epsilon: float = 1e-9
    convergence_timeout_ms: int = 60000

    # Mode
    mode: str = "observe_only"  # observe_only or active (Phase 2+)

    # Debugging
    debug_mode: bool = False
    verbose_logging: bool = False


@dataclass
class CognitiveSessionMetadata:
    """Metadata about a cognitive session"""
    session_id: str
    case_id: str
    timestamp_iso: str
    graph_version: str
    graph_hash: str
    algorithm_version: str = "1.0"
    config: Optional[CognitiveSessionConfig] = None


# ===== Reasoning Trace =====

@dataclass
class ReasoningStep:
    """Single step in reasoning trace"""
    iteration: int
    node_id: str
    activation_before: float
    activation_after: float
    delta: float
    contribution: float
    reason: str
    source_nodes: List[str] = field(default_factory=list)
    event_type: ActivationEventType = ActivationEventType.PROPAGATION

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "iteration": self.iteration,
            "node_id": self.node_id,
            "activation_before": self.activation_before,
            "activation_after": self.activation_after,
            "delta": self.delta,
            "contribution": self.contribution,
            "reason": self.reason,
            "source_nodes": self.source_nodes,
            "event_type": self.event_type.value,
        }


# ===== Result Types =====

class ResultStatus(str, Enum):
    """Status of reasoning result"""
    STABLE_HYPOTHESIS = "STABLE_HYPOTHESIS"
    DIFFERENTIAL = "DIFFERENTIAL"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    CONTRADICTION = "CONTRADICTION"
    NOVEL_CASE = "NOVEL_CASE"


@dataclass
class HypothesisResult:
    """Result for a single hypothesis"""
    node_id: str
    label: str
    activation: float
    confidence: float
    rank: int
    supporting_evidence: List[str] = field(default_factory=list)
    contradicting_evidence: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "node_id": self.node_id,
            "label": self.label,
            "activation": self.activation,
            "confidence": self.confidence,
            "rank": self.rank,
            "supporting_evidence": self.supporting_evidence,
            "contradicting_evidence": self.contradicting_evidence,
        }


# ===== Check Generation Types (Phase 2C) =====

@dataclass(frozen=True)
class CheckOption:
    """One possible answer to a check"""
    value: str
    label: str
    effect: str
    target_hypothesis_ids: Tuple[str, ...] = ()
    expected_direction: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "value": self.value,
            "label": self.label,
            "effect": self.effect,
            "target_hypotheses": self.target_hypothesis_ids,
        }


@dataclass
class CognitiveCheck:
    """A structured check to resolve uncertainty"""
    id: str
    check_type: CheckType
    status: CheckStatus

    title: str
    question: str
    reason: str

    priority: float
    severity: ContradictionSeverity

    source_contradiction_ids: Tuple[str, ...] = ()
    affected_hypothesis_ids: Tuple[str, ...] = ()
    required_evidence_ids: Tuple[str, ...] = ()

    target_scope: Optional[str] = None
    target_series_id: Optional[str] = None
    target_node_id: Optional[str] = None

    answer_options: Tuple[CheckOption, ...] = ()
    recommended_source: CheckSource = CheckSource.USER

    expected_information_gain: float = 0.5
    would_block_output: bool = False

    created_iteration: int = 0
    answered_iteration: Optional[int] = None

    answer: Optional[str] = None
    answer_confidence: Optional[float] = None

    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "id": self.id,
            "type": self.check_type.value,
            "status": self.status.value,
            "title": self.title,
            "question": self.question,
            "priority": self.priority,
            "information_gain": self.expected_information_gain,
            "affected_hypotheses": self.affected_hypothesis_ids,
            "options": [opt.to_dict() for opt in self.answer_options],
        }


@dataclass(frozen=True)
class CheckGenerationReport:
    """Report of generated checks"""
    checks: Tuple[CognitiveCheck, ...] = ()
    blocking_checks: Tuple[str, ...] = ()
    highest_priority_check_id: Optional[str] = None
    unresolved_contradiction_ids: Tuple[str, ...] = ()
    summary: str = ""

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "count": len(self.checks),
            "blocking_checks": self.blocking_checks,
            "highest_priority": self.highest_priority_check_id,
            "unresolved_contradictions": self.unresolved_contradiction_ids,
            "summary": self.summary,
        }


@dataclass(frozen=True)
class ExpectedCheckEffect:
    """Expected effect of an answer on a hypothesis"""
    hypothesis_id: str
    direction: str  # SUPPORT, INHIBIT, NO_CHANGE, REQUEST_MORE_DATA
    strength: float  # 0.0–1.0
    reason: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "hypothesis_id": self.hypothesis_id,
            "direction": self.direction,
            "strength": self.strength,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class CheckEffectPreview:
    """Preview of what answering a check would do (without mutation)"""
    check_id: str
    answer: str
    answer_confidence: float

    # Effects on hypotheses
    affected_hypothesis_ids: Tuple[str, ...] = ()
    expected_effects: Tuple[ExpectedCheckEffect, ...] = ()

    # Contradiction status after answer
    would_resolve_contradiction_ids: Tuple[str, ...] = ()
    would_leave_unresolved_ids: Tuple[str, ...] = ()
    would_create_new_checks: bool = False

    # Explanation
    explanation: str = ""

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "check_id": self.check_id,
            "answer": self.answer,
            "confidence": self.answer_confidence,
            "affected_hypotheses": self.affected_hypothesis_ids,
            "effects": [e.to_dict() for e in self.expected_effects],
            "would_resolve": self.would_resolve_contradiction_ids,
            "would_leave_unresolved": self.would_leave_unresolved_ids,
            "would_create_new_checks": self.would_create_new_checks,
            "explanation": self.explanation,
        }


@dataclass(frozen=True)
class ExpectedPatternEffect:
    """Expected effect of an answer on a pattern"""
    pattern_id: str
    direction: str  # SUPPORT, INHIBIT, NO_CHANGE, REQUEST_MORE_DATA
    strength: float  # 0.0–1.0
    reason: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "pattern_id": self.pattern_id,
            "direction": self.direction,
            "strength": self.strength,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class PatternCheckEffectPreview:
    """Preview of what answering a pattern-derived check would do"""
    check_id: str
    answer: str
    answer_confidence: float

    # Effects on patterns
    affected_pattern_ids: Tuple[str, ...] = ()
    expected_pattern_effects: Tuple[ExpectedPatternEffect, ...] = ()

    # Pattern status after answer
    would_resolve_pattern_conflicts: Tuple[str, ...] = ()
    would_leave_unresolved: Tuple[str, ...] = ()
    would_trigger_re_evaluation: bool = False

    # Explanation
    explanation: str = ""

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "check_id": self.check_id,
            "answer": self.answer,
            "confidence": self.answer_confidence,
            "affected_patterns": self.affected_pattern_ids,
            "effects": [e.to_dict() for e in self.expected_pattern_effects],
            "would_resolve": self.would_resolve_pattern_conflicts,
            "would_leave_unresolved": self.would_leave_unresolved,
            "would_trigger_re_evaluation": self.would_trigger_re_evaluation,
            "explanation": self.explanation,
        }


@dataclass
class CheckGeneratorConfig:
    """Configuration for check generator"""
    max_checks: int = 10
    min_priority: float = 0.1
    deduplicate: bool = True
    include_non_blocking_checks: bool = True
    max_checks_per_contradiction: int = 3
    prefer_direct_checks: bool = True
    auto_generate_on_contradiction: bool = False
    debug_mode: bool = False
    # Priority weighting
    weight_information_gain: float = 0.35
    weight_severity: float = 0.30
    weight_output_blocking: float = 0.20
    weight_affected_hypotheses: float = 0.15
    # Pattern weighting
    weight_critical_missing_pattern: float = 0.40
    weight_pattern_conflict: float = 0.35
    weight_discriminating_pattern: float = 0.30


# ===== Contradiction Detection Types =====

@dataclass(frozen=True)
class ContradictionRule:
    """Rule for detecting contradictions"""
    id: str
    contradiction_type: ContradictionType
    left_node_id: Optional[str] = None
    right_node_id: Optional[str] = None
    left_node_type: Optional[NodeType] = None
    right_node_type: Optional[NodeType] = None
    left_value: Optional[str] = None
    right_value: Optional[str] = None
    severity: ContradictionSeverity = ContradictionSeverity.MEDIUM
    confidence_threshold: float = 0.5
    activation_threshold: float = 0.25
    symmetric: bool = True
    reason: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "id": self.id,
            "contradiction_type": self.contradiction_type.value,
            "left_node_id": self.left_node_id,
            "right_node_id": self.right_node_id,
            "severity": self.severity.value,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class DetectedContradiction:
    """A detected contradiction"""
    id: str
    contradiction_type: ContradictionType
    severity: ContradictionSeverity
    left_entity_id: str
    right_entity_id: Optional[str] = None
    rule_id: Optional[str] = None
    left_activation: Optional[float] = None
    right_activation: Optional[float] = None
    confidence: float = 1.0
    reason: str = ""
    affected_hypothesis_ids: Tuple[str, ...] = ()
    context_ids: Tuple[str, ...] = ()
    evidence_ids: Tuple[str, ...] = ()
    iteration: int = 0
    blocks_stable_output: bool = False
    status: ContradictionStatus = ContradictionStatus.ACTIVE
    first_seen_iteration: int = 0
    last_seen_iteration: int = 0
    occurrence_count: int = 1
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "id": self.id,
            "type": self.contradiction_type.value,
            "severity": self.severity.value,
            "left": self.left_entity_id,
            "right": self.right_entity_id,
            "confidence": self.confidence,
            "reason": self.reason,
            "blocks_output": self.blocks_stable_output,
            "affected_hypotheses": self.affected_hypothesis_ids,
        }


@dataclass(frozen=True)
class ContradictionReport:
    """Report of all detected contradictions"""
    contradictions: Tuple[DetectedContradiction, ...] = ()
    highest_severity: Optional[ContradictionSeverity] = None
    blocks_stable_output: bool = False
    affected_hypothesis_ids: Tuple[str, ...] = ()
    summary: str = ""

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "count": len(self.contradictions),
            "highest_severity": self.highest_severity.value if self.highest_severity else None,
            "blocks_output": self.blocks_stable_output,
            "affected_hypotheses": self.affected_hypothesis_ids,
            "summary": self.summary,
        }


@dataclass
class ContradictionDetectorConfig:
    """Configuration for contradiction detector"""
    enabled: bool = True
    auto_detect_on_snapshot: bool = True
    min_activation_threshold: float = 0.25
    min_confidence_threshold: float = 0.5
    deduplicate: bool = True
    retain_resolved: bool = True
    block_on_critical: bool = True
    block_on_high: bool = False
    debug_mode: bool = False


# ===== Context Engine Types =====

@dataclass(frozen=True)
class ContextFact:
    """A contextual fact that modulates reasoning"""
    id: str
    type: ContextType
    value: str
    confidence: float
    source: str
    scope: Optional[EvidenceScope] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "id": self.id,
            "type": self.type.value,
            "value": self.value,
            "confidence": self.confidence,
            "source": self.source,
            "scope": self.scope.value if self.scope else None,
            "metadata": self.metadata,
        }


@dataclass(frozen=True)
class ContextCondition:
    """Condition for applying a context rule"""
    field_name: str
    operator: str
    value: Any


@dataclass(frozen=True)
class ContextRule:
    """Rule for modulating edge weight based on context"""
    id: str
    context_type: ContextType
    context_value: str
    edge_type: Optional[EdgeType] = None
    source_node_type: Optional[NodeType] = None
    target_node_type: Optional[NodeType] = None
    source_node_id: Optional[str] = None
    target_node_id: Optional[str] = None
    multiplier: float = 1.0
    priority: int = 100
    reason: str = ""
    conditions: Tuple[ContextCondition, ...] = ()

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "id": self.id,
            "context_type": self.context_type.value,
            "context_value": self.context_value,
            "edge_type": self.edge_type.value if self.edge_type else None,
            "source_node_type": self.source_node_type.value if self.source_node_type else None,
            "target_node_type": self.target_node_type.value if self.target_node_type else None,
            "source_node_id": self.source_node_id,
            "target_node_id": self.target_node_id,
            "multiplier": self.multiplier,
            "priority": self.priority,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class ContextModification:
    """Record of context-based weight modification"""
    rule_id: str
    edge_id: str
    original_weight: float
    effective_weight: float
    multiplier: float
    context_fact_id: str
    context_fact_value: str
    confidence: float
    reason: str

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "rule_id": self.rule_id,
            "edge_id": self.edge_id,
            "original_weight": self.original_weight,
            "effective_weight": self.effective_weight,
            "multiplier": self.multiplier,
            "context_fact_id": self.context_fact_id,
            "context_fact_value": self.context_fact_value,
            "confidence": self.confidence,
            "reason": self.reason,
        }


@dataclass
class ContextEngineConfig:
    """Configuration for context engine"""
    min_effective_weight: float = -3.0
    max_effective_weight: float = 3.0
    max_combined_multiplier: float = 3.0
    min_combined_multiplier: float = 0.0
    require_context_confidence: float = 0.5
    debug_mode: bool = False


@dataclass
class CognitiveResult:
    """Result of cognitive reasoning"""
    session_id: str
    status: ResultStatus
    iterations: int
    converged: bool
    leading_hypotheses: List[HypothesisResult] = field(default_factory=list)
    active_nodes: List[str] = field(default_factory=list)
    reasoning_steps: List[ReasoningStep] = field(default_factory=list)
    stop_reason: str = ""
    error: Optional[str] = None

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "session_id": self.session_id,
            "status": self.status.value,
            "iterations": self.iterations,
            "converged": self.converged,
            "leading_hypotheses": [h.to_dict() for h in self.leading_hypotheses],
            "active_nodes": self.active_nodes,
            "reasoning_steps": [s.to_dict() for s in self.reasoning_steps],
            "stop_reason": self.stop_reason,
            "error": self.error,
        }


# ===== Pattern Engine Types (Phase B: PATTERN Layer) =====

class PatternStatus(str, Enum):
    """Status of pattern evaluation"""
    INACTIVE = "inactive"
    PARTIAL = "partial"
    PROBABLE = "probable"
    ACTIVE = "active"
    CONFLICTED = "conflicted"
    INSUFFICIENT_DATA = "insufficient_data"


@dataclass(frozen=True)
class PatternFeatureRequirement:
    """Requirement for a pattern to match"""
    feature_id: str
    weight: float
    minimum_activation: float

    critical: bool = False
    required_scope: Optional[str] = None
    required_location: Optional[str] = None
    required_distribution: Optional[str] = None
    reason: str = ""

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "feature_id": self.feature_id,
            "weight": self.weight,
            "minimum_activation": self.minimum_activation,
            "critical": self.critical,
            "required_scope": self.required_scope,
            "required_location": self.required_location,
            "required_distribution": self.required_distribution,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class PatternDefinition:
    """Definition of a diagnostic pattern"""
    id: str
    label: str
    description: str

    required_features: Tuple[PatternFeatureRequirement, ...]
    supporting_features: Tuple[PatternFeatureRequirement, ...] = ()
    conflicting_features: Tuple[PatternFeatureRequirement, ...] = ()
    optional_features: Tuple[PatternFeatureRequirement, ...] = ()

    mutually_exclusive_patterns: Tuple[str, ...] = ()

    minimum_active_score: float = 0.75
    minimum_probable_score: float = 0.55
    minimum_required_ratio: float = 0.70

    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "id": self.id,
            "label": self.label,
            "description": self.description,
            "required_features": [f.to_dict() for f in self.required_features],
            "supporting_features": [f.to_dict() for f in self.supporting_features],
            "conflicting_features": [f.to_dict() for f in self.conflicting_features],
            "optional_features": [f.to_dict() for f in self.optional_features],
            "minimum_active_score": self.minimum_active_score,
            "minimum_probable_score": self.minimum_probable_score,
            "minimum_required_ratio": self.minimum_required_ratio,
        }


@dataclass(frozen=True)
class PatternEvaluation:
    """Result of pattern evaluation"""
    pattern_id: str
    status: PatternStatus

    activation: float
    confidence: float

    required_score: float
    supporting_score: float
    context_score: float
    conflict_penalty: float
    required_ratio: float

    matched_required_features: Tuple[str, ...]
    missing_required_features: Tuple[str, ...]
    matched_supporting_features: Tuple[str, ...]
    matched_conflicting_features: Tuple[str, ...]

    blocked_by_critical_missing: Tuple[str, ...] = ()
    blocked_by_critical_conflict: Tuple[str, ...] = ()

    explanation: str = ""

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "pattern_id": self.pattern_id,
            "status": self.status.value,
            "activation": self.activation,
            "confidence": self.confidence,
            "required_score": self.required_score,
            "supporting_score": self.supporting_score,
            "context_score": self.context_score,
            "conflict_penalty": self.conflict_penalty,
            "required_ratio": self.required_ratio,
            "matched_required": self.matched_required_features,
            "missing_required": self.missing_required_features,
            "matched_supporting": self.matched_supporting_features,
            "matched_conflicting": self.matched_conflicting_features,
            "blocked_by_critical_missing": self.blocked_by_critical_missing,
            "blocked_by_critical_conflict": self.blocked_by_critical_conflict,
            "explanation": self.explanation,
        }


@dataclass
class PatternEngineConfig:
    """Configuration for PatternEngine"""
    required_weight: float = 0.55
    supporting_weight: float = 0.30
    context_weight: float = 0.15

    default_conflict_penalty: float = 0.25
    critical_conflict_penalty: float = 1.0

    minimum_feature_activation: float = 0.25
    minimum_context_confidence: float = 0.5

    clamp_min: float = 0.0
    clamp_max: float = 1.0

    deterministic_sorting: bool = True


# ===== Concept Layer Types (Phase 3) =====

class ConceptCategory(str, Enum):
    """Categories of diagnostic concepts"""
    MORPHOLOGIC_PROCESS = "morphologic_process"
    DISTRIBUTION_PROCESS = "distribution_process"
    PATHOPHYSIOLOGIC_PROCESS = "pathophysiologic_process"
    TEMPORAL_PROCESS = "temporal_process"
    AIRWAY_PROCESS = "airway_process"
    INTERSTITIAL_PROCESS = "interstitial_process"
    ALVEOLAR_PROCESS = "alveolar_process"
    VASCULAR_PROCESS = "vascular_process"
    PLEURAL_PROCESS = "pleural_process"
    DISSEMINATION_PROCESS = "dissemination_process"
    CHRONIC_DISEASE_PROCESS = "chronic_disease_process"


class EvidencePolarity(str, Enum):
    """Polarity of evidence for concept evaluation"""
    PRESENT = "present"
    ABSENT = "absent"
    UNKNOWN = "unknown"


class EvidenceGroupMode(str, Enum):
    """Logical mode for grouping evidence requirements"""
    ALL = "all"  # All evidence in group must be satisfied
    ANY = "any"  # At least one evidence in group must be satisfied
    AT_LEAST = "at_least"  # At least N evidence must be satisfied


@dataclass(frozen=True)
class SessionEvidenceState:
    """Session-local evidence state from answered concept checks (Phase 4A)

    Stores temporary evidence updates in-memory, not persisted to GraphState.
    Enables check answers to inform subsequent reasoning without modifying permanent knowledge.
    """
    node_id: str
    polarity: EvidencePolarity
    confidence: float
    source_check_id: str
    source_answer: str  # YES, NO, UNCERTAIN
    updated_iteration: int
    previous_polarity: Optional[EvidencePolarity] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ConceptCheckRefreshResult:
    """Result of refreshing concept checks after contradiction refresh (Phase 4A Part 4)

    Compares check state before and after contradiction re-detection.
    """
    previous_check_ids: Tuple[str, ...] = ()
    current_check_ids: Tuple[str, ...] = ()
    new_check_ids: Tuple[str, ...] = ()
    invalidated_check_ids: Tuple[str, ...] = ()
    persistent_check_ids: Tuple[str, ...] = ()
    source_new_contradiction_ids: Tuple[str, ...] = ()
    source_cleared_contradiction_ids: Tuple[str, ...] = ()
    refreshed_iteration: int = 0
    explanation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ConceptContradictionRefreshResult:
    """Result of refreshing concept contradictions after re-evaluation (Phase 4A Part 3)

    Compares contradiction state before and after concept re-evaluation.
    """
    previous_contradiction_ids: Tuple[str, ...] = ()
    current_contradiction_ids: Tuple[str, ...] = ()
    new_contradiction_ids: Tuple[str, ...] = ()
    resolved_contradiction_ids: Tuple[str, ...] = ()
    persistent_contradiction_ids: Tuple[str, ...] = ()
    changed_concept_ids: Tuple[str, ...] = ()
    refreshed_iteration: int = 0
    explanation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ConceptReevaluationResult:
    """Result of re-evaluating a concept from session evidence (Phase 4A Part 2)

    Compares concept state before and after applying session evidence.
    """
    concept_id: str
    previous_evaluation: Optional["ConceptEvaluation"]
    new_evaluation: "ConceptEvaluation"
    activation_delta: float
    confidence_delta: float
    previous_status: Optional[str]
    new_status: str
    changed_evidence_ids: Tuple[str, ...] = ()
    reevaluated_iteration: int = 0
    explanation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


class EffectiveEvidenceSource(str, Enum):
    """Source of effective evidence contribution (Phase 4B Part 1)

    Extensible framework for combining evidence from multiple sources:
    - PARSER: CT image analysis
    - SESSION: Doctor-answered checks
    - EXTERNAL_AI: Future AI model predictions
    - PRIOR_STUDY: Prior imaging studies
    - LABORATORY: Lab test results
    - GENERIC: Other sources
    """
    PARSER = "parser"
    SESSION = "session"
    EXTERNAL_AI = "external_ai"
    PRIOR_STUDY = "prior_study"
    LABORATORY = "laboratory"
    GENERIC = "generic"


@dataclass(frozen=True)
class EffectiveEvidenceContribution:
    """Single source's contribution to effective evidence (Phase 4B Part 1)

    Represents one source's view of a feature's evidence state.
    Multiple contributions are merged into unified EffectiveEvidenceState.
    """
    source: EffectiveEvidenceSource
    activation: float  # 0.0–1.0
    confidence: float  # 0.0–1.0 (reliability/trust in this source)
    polarity: EvidencePolarity
    updated_iteration: int
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EffectiveEvidenceState:
    """Unified view of all evidence for a knowledge node (Phase 4B Part 1)

    Combines evidence from all sources (parser, session answers, future AI, etc.)
    into a single coherent state without modifying GraphState or pattern/concept engines.

    Enables evidence-aware reasoning while preserving immutability and extensibility.
    """
    node_id: str
    node_type: NodeType

    # Merged evidence state
    effective_polarity: EvidencePolarity
    effective_activation: float
    effective_confidence: float

    # Source tracking
    sources: Tuple[EffectiveEvidenceContribution, ...] = ()
    dominant_source: Optional[EffectiveEvidenceSource] = None

    # Conflict detection
    conflicts_present: bool = False

    # Iteration and metadata
    built_iteration: int = 0
    explanation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PatternReevaluationResult:
    """Result of re-evaluating a pattern from effective evidence (Phase 4B Part 2)

    Compares pattern state before and after applying effective evidence.
    """
    pattern_id: str
    previous_evaluation: Optional["PatternEvaluation"]
    new_evaluation: "PatternEvaluation"
    score_delta: float
    confidence_delta: float
    previous_status: Optional[str]
    new_status: str
    changed_feature_ids: Tuple[str, ...] = ()
    reevaluated_iteration: int = 0
    explanation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ReactiveReasoningStepResult:
    """Result of one controlled reactive reasoning step (Phase 4C Part 1)

    Records complete outcome of a single evidence→pattern→concept→contradiction→check→focus cycle
    after a doctor answers a check.
    """
    step_id: str
    source_check_id: str
    source_answer: str  # YES, NO, UNCERTAIN
    session_evidence_node_ids: Tuple[str, ...]
    effective_evidence_node_ids: Tuple[str, ...]
    reevaluated_pattern_ids: Tuple[str, ...]
    changed_pattern_ids: Tuple[str, ...]
    reevaluated_concept_ids: Tuple[str, ...]
    changed_concept_ids: Tuple[str, ...]
    new_contradiction_ids: Tuple[str, ...]
    cleared_contradiction_ids: Tuple[str, ...]
    persistent_contradiction_ids: Tuple[str, ...]
    new_check_ids: Tuple[str, ...]
    invalidated_check_ids: Tuple[str, ...]
    persistent_check_ids: Tuple[str, ...]
    previous_focus_id: Optional[str]
    current_focus_id: Optional[str]
    iteration: int
    completed: bool
    explanation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ConceptEvidenceRequirement:
    """Requirement for evidence in concept evaluation"""
    source_id: str
    source_type: str  # FEATURE, PATTERN, CONTEXT, CONCEPT

    weight: float
    minimum_activation: float

    critical: bool = False
    required_scope: Optional[str] = None
    polarity: EvidencePolarity = EvidencePolarity.PRESENT

    reason: str = ""

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "source_id": self.source_id,
            "source_type": self.source_type,
            "weight": self.weight,
            "minimum_activation": self.minimum_activation,
            "critical": self.critical,
            "required_scope": self.required_scope,
            "polarity": self.polarity.value,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class ConceptEvidenceGroup:
    """Group of evidence requirements with logical operation (Phase 3A-B Extended)

    Supports nested groups for composite logic like:
        ANY: UIP_PATTERN OR (reticulation AND architectural_distortion)
    """
    id: str
    mode: EvidenceGroupMode
    evidence: Tuple[ConceptEvidenceRequirement, ...] = ()
    child_groups: Tuple["ConceptEvidenceGroup", ...] = ()

    minimum_matches: int = 1
    critical: bool = False
    weight: float = 1.0
    reason: str = ""

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "id": self.id,
            "mode": self.mode.value,
            "evidence": [e.to_dict() for e in self.evidence],
            "child_groups": [g.to_dict() for g in self.child_groups],
            "minimum_matches": self.minimum_matches,
            "critical": self.critical,
            "weight": self.weight,
            "reason": self.reason,
        }

    def validate(self, max_depth: int = 5) -> bool:
        """Validate group structure: no cycles, reasonable depth, not empty"""
        # Check not empty
        if not self.evidence and not self.child_groups:
            raise ValueError(f"Group {self.id} is empty (no evidence, no child_groups)")

        # Check minimum_matches is reasonable
        total_items = len(self.evidence) + len(self.child_groups)
        if self.minimum_matches < 1 or self.minimum_matches > total_items:
            raise ValueError(
                f"Group {self.id}: minimum_matches {self.minimum_matches} out of range [1, {total_items}]"
            )

        # Check max_depth
        if max_depth <= 0:
            raise ValueError(f"Group {self.id}: exceeded maximum nesting depth")

        # Recursively validate child groups
        for child in self.child_groups:
            child.validate(max_depth - 1)

        return True


@dataclass(frozen=True)
class ConceptEvidenceGroupEvaluation:
    """Result of evaluating an evidence group"""
    group_id: str
    mode: EvidenceGroupMode

    satisfied: bool
    ratio: float  # 0.0-1.0
    score: float  # 0.0-1.0
    confidence: float  # 0.0-1.0

    matched_evidence_ids: Tuple[str, ...]
    missing_evidence_ids: Tuple[str, ...]
    unknown_evidence_ids: Tuple[str, ...]

    blocked_by_critical_missing: bool
    explanation: str

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "group_id": self.group_id,
            "mode": self.mode.value,
            "satisfied": self.satisfied,
            "ratio": self.ratio,
            "score": self.score,
            "confidence": self.confidence,
            "matched": self.matched_evidence_ids,
            "missing": self.missing_evidence_ids,
            "unknown": self.unknown_evidence_ids,
            "blocked_by_critical": self.blocked_by_critical_missing,
            "explanation": self.explanation,
        }


@dataclass(frozen=True)
class ConceptDefinition:
    """Definition of a diagnostic concept"""
    id: str
    label: str
    description: str
    category: ConceptCategory

    required_evidence: Tuple[ConceptEvidenceRequirement, ...]
    supporting_evidence: Tuple[ConceptEvidenceRequirement, ...] = ()
    conflicting_evidence: Tuple[ConceptEvidenceRequirement, ...] = ()
    optional_evidence: Tuple[ConceptEvidenceRequirement, ...] = ()

    # Group-based requirements (Phase 3A-B Core)
    required_groups: Tuple[ConceptEvidenceGroup, ...] = ()
    supporting_groups: Tuple[ConceptEvidenceGroup, ...] = ()
    conflicting_groups: Tuple[ConceptEvidenceGroup, ...] = ()

    mutually_exclusive_concepts: Tuple[str, ...] = ()

    minimum_active_score: float = 0.75
    minimum_probable_score: float = 0.55
    minimum_required_ratio: float = 0.70

    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "id": self.id,
            "label": self.label,
            "description": self.description,
            "category": self.category.value,
            "required_evidence": [e.to_dict() for e in self.required_evidence],
            "supporting_evidence": [e.to_dict() for e in self.supporting_evidence],
            "conflicting_evidence": [e.to_dict() for e in self.conflicting_evidence],
            "optional_evidence": [e.to_dict() for e in self.optional_evidence],
            "required_groups": [g.to_dict() for g in self.required_groups],
            "supporting_groups": [g.to_dict() for g in self.supporting_groups],
            "conflicting_groups": [g.to_dict() for g in self.conflicting_groups],
            "minimum_active_score": self.minimum_active_score,
            "minimum_probable_score": self.minimum_probable_score,
            "minimum_required_ratio": self.minimum_required_ratio,
        }


class ConceptStatus(str, Enum):
    """Status of concept evaluation"""
    INACTIVE = "inactive"
    PARTIAL = "partial"
    PROBABLE = "probable"
    ACTIVE = "active"
    CONFLICTED = "conflicted"
    INSUFFICIENT_DATA = "insufficient_data"


@dataclass(frozen=True)
class ConceptEvaluation:
    """Result of concept evaluation"""
    concept_id: str
    status: ConceptStatus

    activation: float
    confidence: float

    required_score: float
    supporting_score: float
    context_score: float
    conflict_penalty: float
    required_ratio: float

    matched_required_evidence: Tuple[str, ...]
    missing_required_evidence: Tuple[str, ...]
    matched_supporting_evidence: Tuple[str, ...]
    matched_conflicting_evidence: Tuple[str, ...]

    source_pattern_ids: Tuple[str, ...] = ()
    source_feature_ids: Tuple[str, ...] = ()
    source_context_ids: Tuple[str, ...] = ()

    blocked_by_critical_missing: Tuple[str, ...] = ()
    blocked_by_critical_conflict: Tuple[str, ...] = ()

    explanation: str = ""

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "concept_id": self.concept_id,
            "status": self.status.value,
            "activation": self.activation,
            "confidence": self.confidence,
            "required_score": self.required_score,
            "supporting_score": self.supporting_score,
            "context_score": self.context_score,
            "conflict_penalty": self.conflict_penalty,
            "required_ratio": self.required_ratio,
            "matched_required": self.matched_required_evidence,
            "missing_required": self.missing_required_evidence,
            "matched_supporting": self.matched_supporting_evidence,
            "matched_conflicting": self.matched_conflicting_evidence,
            "source_patterns": self.source_pattern_ids,
            "source_features": self.source_feature_ids,
            "source_contexts": self.source_context_ids,
            "blocked_by_critical_missing": self.blocked_by_critical_missing,
            "blocked_by_critical_conflict": self.blocked_by_critical_conflict,
            "explanation": self.explanation,
        }


@dataclass(frozen=True)
class ExpectedConceptEffect:
    """Expected effect of an answer on a concept"""
    concept_id: str
    direction: str  # SUPPORT, INHIBIT, NO_CHANGE, REQUEST_MORE_DATA
    strength: float  # 0.0–1.0
    reason: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "concept_id": self.concept_id,
            "direction": self.direction,
            "strength": self.strength,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class ConceptCheckEffectPreview:
    """Preview of what answering a concept-derived check would do"""
    check_id: str
    answer: str
    answer_confidence: float

    # Effects on concepts
    affected_concept_ids: Tuple[str, ...] = ()
    expected_concept_effects: Tuple[ExpectedConceptEffect, ...] = ()

    # Concept status after answer
    would_resolve_concept_conflicts: Tuple[str, ...] = ()
    would_leave_unresolved: Tuple[str, ...] = ()
    would_trigger_re_evaluation: bool = False

    # Explanation
    explanation: str = ""

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "check_id": self.check_id,
            "answer": self.answer,
            "confidence": self.answer_confidence,
            "affected_concepts": self.affected_concept_ids,
            "effects": [e.to_dict() for e in self.expected_concept_effects],
            "would_resolve": self.would_resolve_concept_conflicts,
            "would_leave_unresolved": self.would_leave_unresolved,
            "would_trigger_re_evaluation": self.would_trigger_re_evaluation,
            "explanation": self.explanation,
        }


@dataclass(frozen=True)
class ConceptResolutionEvaluation:
    """Evaluation of whether an answered check resolves related contradictions"""
    check_id: str
    answer: str
    answer_confidence: float

    # Contradiction resolution analysis
    resolvable_contradiction_ids: Tuple[str, ...] = ()
    unresolved_contradiction_ids: Tuple[str, ...] = ()
    requires_additional_check_ids: Tuple[str, ...] = ()

    # Confidence in resolution
    resolution_confidence: float = 0.0

    # Explanation
    explanation: str = ""

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "check_id": self.check_id,
            "answer": self.answer,
            "answer_confidence": self.answer_confidence,
            "resolvable_contradiction_ids": self.resolvable_contradiction_ids,
            "unresolved_contradiction_ids": self.unresolved_contradiction_ids,
            "requires_additional_check_ids": self.requires_additional_check_ids,
            "resolution_confidence": self.resolution_confidence,
            "explanation": self.explanation,
        }


@dataclass
class ConceptEngineConfig:
    """Configuration for ConceptEngine"""
    required_weight: float = 0.50
    supporting_weight: float = 0.30
    context_weight: float = 0.20

    default_conflict_penalty: float = 0.25
    critical_conflict_penalty: float = 1.0

    minimum_source_activation: float = 0.25
    minimum_context_confidence: float = 0.5

    clamp_min: float = 0.0
    clamp_max: float = 1.0

    deterministic_sorting: bool = True

    # Pattern status contribution multipliers
    pattern_status_multipliers: Dict[str, float] = field(default_factory=lambda: {
        "active": 1.0,
        "probable": 0.8,
        "partial": 0.4,
        "conflicted": 0.0,
        "insufficient_data": 0.0,
        "inactive": 0.0,
    })


class ReasoningDecisionType(str, Enum):
    """Types of reasoning decisions (Phase 4C Part 2)"""
    CONTINUE_QUESTIONING = "continue_questioning"
    READY_FOR_HYPOTHESES = "ready_for_hypotheses"
    INSUFFICIENT_DATA = "insufficient_data"


@dataclass
class ReasoningDecisionConfig:
    """Configuration for reasoning decision gate (Phase 4C Part 2)

    Thresholds for determining when to continue questioning or proceed to hypotheses.
    """
    # Concept confidence thresholds
    minimum_concept_confidence: float = 0.4
    minimum_active_concepts: int = 1
    high_confidence_threshold: float = 0.7

    # Contradiction/Check thresholds
    maximum_allowed_active_contradictions: int = 5
    minimum_pending_checks: int = 1

    # Information gain estimation
    minimum_estimated_information_gain: float = 0.1

    # Decision logic
    allow_ready_with_uncertain_concepts: bool = False
    allow_insufficient_data_with_pending_checks: bool = False

    deterministic: bool = True


@dataclass(frozen=True)
class ReasoningDecision:
    """Immutable decision from reasoning state evaluation (Phase 4C Part 2)

    Represents the system's decision to continue questioning or proceed to hypotheses,
    with detailed reasoning and metadata for traceability.
    """
    decision: ReasoningDecisionType
    reason: str
    confidence: float
    active_contradictions: int
    pending_checks: int
    active_concepts: int
    high_confidence_concepts: int
    estimated_information_gain: float
    recommended_next_check_id: Optional[str]
    recommended_next_focus: Optional[str]
    iteration: int
    metadata: Dict[str, Any] = field(default_factory=dict)


class HypothesisStatus(str, Enum):
    """Status of hypothesis evaluation (Phase 5A Part 1)"""
    INACTIVE = "inactive"
    INSUFFICIENT_DATA = "insufficient_data"
    PARTIAL = "partial"
    POSSIBLE = "possible"
    PROBABLE = "probable"
    LEADING = "leading"
    CONFLICTED = "conflicted"


@dataclass
class HypothesisEngineConfig:
    """Configuration for hypothesis evaluation (Phase 5A Part 1)

    Thresholds and weights for evaluating hypotheses from concepts, patterns, and features.
    """
    # Contribution weights
    concept_support_weight: float = 0.35
    pattern_support_weight: float = 0.35
    feature_support_weight: float = 0.20
    context_support_weight: float = 0.10

    # Penalty weights
    conflict_penalty: float = 0.25
    missing_required_penalty: float = 0.15
    critical_contradiction_penalty: float = 0.40

    # Activation thresholds for status classification
    activation_threshold_inactive: float = 0.1
    activation_threshold_insufficient: float = 0.2
    activation_threshold_partial: float = 0.35
    activation_threshold_possible: float = 0.5
    activation_threshold_probable: float = 0.65
    activation_threshold_leading: float = 0.75

    # Confidence thresholds
    minimum_confidence_for_leading: float = 0.6
    confidence_conflict_reduction: float = 0.3

    # Competition detection
    leading_margin_threshold: float = 0.1

    # Clamping
    clamp_min: float = 0.0
    clamp_max: float = 1.0

    deterministic: bool = True


@dataclass(frozen=True)
class HypothesisEvaluation:
    """Session-local evaluation of a hypothesis (Phase 5A Part 1)

    Immutable result of hypothesis assessment based on current session evidence.
    """
    hypothesis_id: str
    activation: float
    confidence: float
    status: HypothesisStatus

    supporting_concept_ids: Tuple[str, ...] = ()
    supporting_pattern_ids: Tuple[str, ...] = ()
    supporting_feature_ids: Tuple[str, ...] = ()
    supporting_context_ids: Tuple[str, ...] = ()

    conflicting_evidence_ids: Tuple[str, ...] = ()
    required_evidence_missing: Tuple[str, ...] = ()

    source_contributions: Dict[str, float] = field(default_factory=dict)

    evaluated_iteration: int = 0
    explanation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DifferentialRankingConfig:
    """Configuration for differential ranking (Phase 5A Part 2)

    Weights and thresholds for ranking hypotheses into differential diagnosis.
    """
    # Weighting
    activation_weight: float = 0.5
    confidence_weight: float = 0.5

    # Penalties
    contradiction_penalty: float = 0.2
    missing_required_penalty: float = 0.15

    # Ranking thresholds
    leading_margin_threshold: float = 0.1
    stable_ranking_margin: float = 0.1
    minimum_candidate_activation: float = 0.15
    minimum_candidate_confidence: float = 0.1

    # List limits
    maximum_candidates: int = 10

    # Summary readiness
    maximum_unresolved_contradictions_for_summary: int = 2
    minimum_leading_confidence: float = 0.6

    # Clamping
    clamp_min: float = 0.0
    clamp_max: float = 1.0

    deterministic: bool = True


@dataclass(frozen=True)
class DifferentialCandidate:
    """Ranked differential diagnosis candidate (Phase 5A Part 2)

    Immutable representation of one hypothesis in ranked differential list.
    """
    hypothesis_id: str
    rank: int
    activation: float
    confidence: float
    status: HypothesisStatus

    combined_score: float

    supporting_concept_ids: Tuple[str, ...] = ()
    supporting_pattern_ids: Tuple[str, ...] = ()
    supporting_feature_ids: Tuple[str, ...] = ()
    supporting_context_ids: Tuple[str, ...] = ()

    conflicting_evidence_ids: Tuple[str, ...] = ()
    required_evidence_missing: Tuple[str, ...] = ()
    active_contradiction_ids: Tuple[str, ...] = ()

    arguments_for: Tuple[str, ...] = ()
    arguments_against: Tuple[str, ...] = ()
    uncertainty_reasons: Tuple[str, ...] = ()

    explanation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DifferentialEvaluation:
    """Ranked differential diagnosis evaluation (Phase 5A Part 2)

    Immutable result of ranking hypotheses into structured differential list.
    Does NOT represent final diagnosis - only evaluation of current evidence.
    """
    candidates: Tuple[DifferentialCandidate, ...]

    leading_hypothesis_id: Optional[str]
    competing_hypothesis_ids: Tuple[str, ...]

    confidence_in_ranking: float
    ranking_is_stable: bool

    unresolved_contradiction_ids: Tuple[str, ...] = ()
    missing_critical_evidence_ids: Tuple[str, ...] = ()

    ready_for_summary: bool = False

    evaluated_iteration: int = 0
    explanation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


class DiagnosticSummaryStatus(str, Enum):
    """Status of diagnostic reasoning readiness (Phase 5A Part 3)

    Not a diagnosis - indicates readiness state of diagnostic result.
    """
    LEADING_HYPOTHESIS_AVAILABLE = "leading_hypothesis_available"
    DIFFERENTIAL_ONLY = "differential_only"
    COMPETING_HYPOTHESES = "competing_hypotheses"
    INSUFFICIENT_DATA = "insufficient_data"
    BLOCKED_BY_CONTRADICTION = "blocked_by_contradiction"


class DiagnosticRecommendedAction(str, Enum):
    """Recommended action based on diagnostic readiness (Phase 5A Part 3)

    Not an automatic trigger - only a recommendation for UI/API caller.
    """
    PRESENT_LEADING_HYPOTHESIS = "present_leading_hypothesis"
    PRESENT_DIFFERENTIAL = "present_differential"
    ASK_NEXT_QUESTION = "ask_next_question"
    REQUEST_ADDITIONAL_DATA = "request_additional_data"
    REVIEW_CONTRADICTION = "review_contradiction"


@dataclass
class DiagnosticSummaryConfig:
    """Configuration for diagnostic reasoning summary (Phase 5A Part 3)

    Thresholds and limits for summary generation.
    """
    # Evidence thresholds
    maximum_alternatives: int = 5
    minimum_candidate_score: float = 0.15

    # Contradiction gating
    blocking_contradiction_severities: Tuple[str, ...] = ("critical", "high")

    # Ranking requirements
    minimum_ranking_confidence: float = 0.5
    require_stable_ranking_for_leading: bool = True

    # Summary readiness
    maximum_unresolved_contradictions: int = 2


@dataclass(frozen=True)
class DiagnosticReasoningSummary:
    """Structured diagnostic reasoning summary (Phase 5A Part 3)

    Immutable representation of diagnostic readiness state.
    Does NOT create final diagnosis - only summarizes current evidence state.
    """
    # Status and decision
    summary_status: DiagnosticSummaryStatus
    recommended_action: DiagnosticRecommendedAction

    # Hypothesis identification
    leading_hypothesis_id: Optional[str]
    alternative_hypothesis_ids: Tuple[str, ...]
    competing_hypothesis_ids: Tuple[str, ...]

    # Confidence metrics
    leading_confidence: float
    ranking_confidence: float
    ranking_is_stable: bool

    # Evidence aggregation
    key_supporting_evidence: Tuple[str, ...]
    key_conflicting_evidence: Tuple[str, ...]
    missing_critical_evidence: Tuple[str, ...]

    # Contradiction and uncertainty
    unresolved_contradiction_ids: Tuple[str, ...]
    residual_uncertainty: Tuple[str, ...]

    # Next step guidance
    recommended_next_check_id: Optional[str]

    # Metadata
    evaluated_iteration: int = 0
    explanation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


class OrchestratorNextAction(str, Enum):
    """Next action for diagnostic orchestrator (Phase 5A Part 4)

    High-level decision on what to do next in diagnostic workflow.
    """
    ASK_QUESTION = "ask_question"
    PRESENT_DIAGNOSIS = "present_diagnosis"
    REQUEST_MORE_DATA = "request_more_data"


@dataclass(frozen=True)
class DiagnosticOrchestratorResult:
    """Result from diagnostic orchestrator (Phase 5A Part 4)

    Immutable container referencing results from orchestrated components.
    Does not copy or create new data - only coordinates existing results.
    """
    # Decision flow
    next_action: OrchestratorNextAction
    reasoning_decision: Optional[ReasoningDecision]

    # Component results (or None if not executed)
    hypothesis_evaluations: Dict[str, HypothesisEvaluation]
    differential_evaluation: Optional[DifferentialEvaluation]
    diagnostic_summary: Optional[DiagnosticReasoningSummary]

    # Current state
    selected_check: Optional[CognitiveCheck]
    current_focus: Optional[tuple]  # (focus_id, focus_type)

    # Metadata
    evaluated_iteration: int = 0
    explanation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
