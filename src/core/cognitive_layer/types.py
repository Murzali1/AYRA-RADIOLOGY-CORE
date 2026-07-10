"""
Cognitive Layer Types

Defines data structures for the cognitive session layer.
Separates permanent knowledge from temporary activation state.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum


class NodeType(str, Enum):
    """Types of knowledge nodes"""
    INPUT = "INPUT"
    CONTEXT = "CONTEXT"
    FEATURE = "FEATURE"
    FINDING = "FINDING"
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


class SessionState(str, Enum):
    """Lifecycle states of cognitive session"""
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    CONVERGED = "CONVERGED"
    STOPPED = "STOPPED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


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
