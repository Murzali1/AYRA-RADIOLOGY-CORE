"""
Cognitive Layer

Provides temporary activation state management and reasoning traceability
for the diagnostic reasoning engine.

Separates permanent knowledge (GraphState, minimal_graph.json) from
temporary activation state (CognitiveSession, ActivationHistory).

Main exports:
    - CognitiveSession: Lifecycle management
    - ActivationHistory: Event recording and tracing
    - Types: Data structures for knowledge and activation
"""

from .types import (
    NodeType,
    EdgeType,
    ActivationEventType,
    SessionState,
    ContextType,
    EvidenceScope,
    ConceptCategory,
    EvidencePolarity,
    EvidenceGroupMode,
    ContradictionType,
    ContradictionSeverity,
    ContradictionStatus,
    EvidenceSource,
    CheckType,
    CheckStatus,
    CheckSource,
    CheckOption,
    CognitiveCheck,
    CheckGenerationReport,
    CheckGeneratorConfig,
    ExpectedCheckEffect,
    CheckEffectPreview,
    ExpectedPatternEffect,
    PatternCheckEffectPreview,
    PatternStatus,
    PatternFeatureRequirement,
    PatternDefinition,
    PatternEvaluation,
    PatternEngineConfig,
    ConceptEvidenceRequirement,
    ConceptEvidenceGroup,
    ConceptEvidenceGroupEvaluation,
    ConceptDefinition,
    ConceptStatus,
    ConceptEvaluation,
    ExpectedConceptEffect,
    ConceptCheckEffectPreview,
    ConceptEngineConfig,
    KnowledgeNode,
    KnowledgeEdge,
    NodeActivationState,
    ActivationEvidence,
    CognitiveSessionConfig,
    CognitiveSessionMetadata,
    ReasoningStep,
    CognitiveResult,
    ResultStatus,
    ContextFact,
    ContextCondition,
    ContextRule,
    ContextModification,
    ContextEngineConfig,
    ContradictionRule,
    DetectedContradiction,
    ContradictionReport,
    ContradictionDetectorConfig,
    SessionEvidenceState,
    ConceptReevaluationResult,
    ConceptContradictionRefreshResult,
    ConceptCheckRefreshResult,
    EffectiveEvidenceSource,
    EffectiveEvidenceContribution,
    EffectiveEvidenceState,
    PatternReevaluationResult,
    ReactiveReasoningStepResult,
    ReasoningDecisionType,
    ReasoningDecisionConfig,
    ReasoningDecision,
    HypothesisStatus,
    HypothesisEngineConfig,
    HypothesisEvaluation,
    DifferentialRankingConfig,
    DifferentialCandidate,
    DifferentialEvaluation,
    DiagnosticSummaryStatus,
    DiagnosticRecommendedAction,
    DiagnosticSummaryConfig,
    DiagnosticReasoningSummary,
    OrchestratorNextAction,
    DiagnosticOrchestratorResult,
)
from .cognitive_session import CognitiveSession
from .activation_history import ActivationHistory
from .context_engine import ContextEngine
from .contradiction_detector import ContradictionDetector
from .check_generator import CheckGenerator
from .pattern_engine import PatternEngine
from .concept_engine import ConceptEngine

__all__ = [
    # Types - Basic
    "NodeType",
    "EdgeType",
    "ActivationEventType",
    "SessionState",
    # Types - Context (Phase 2A)
    "ContextType",
    "EvidenceScope",
    # Types - Concept (Phase 3)
    "ConceptCategory",
    "EvidencePolarity",
    "EvidenceGroupMode",
    # Types - Contradiction (Phase 2B)
    "ContradictionType",
    "ContradictionSeverity",
    "ContradictionStatus",
    "EvidenceSource",
    # Data classes
    "KnowledgeNode",
    "KnowledgeEdge",
    "NodeActivationState",
    "ActivationEvidence",
    "CognitiveSessionConfig",
    "CognitiveSessionMetadata",
    "ReasoningStep",
    "CognitiveResult",
    "ResultStatus",
    # Context types
    "ContextFact",
    "ContextCondition",
    "ContextRule",
    "ContextModification",
    "ContextEngineConfig",
    # Contradiction types
    "ContradictionRule",
    "DetectedContradiction",
    "ContradictionReport",
    "ContradictionDetectorConfig",
    # Check types (Phase 2C)
    "CheckType",
    "CheckStatus",
    "CheckSource",
    "CheckOption",
    "CognitiveCheck",
    "CheckGenerationReport",
    "CheckGeneratorConfig",
    "ExpectedCheckEffect",
    "CheckEffectPreview",
    "ExpectedPatternEffect",
    "PatternCheckEffectPreview",
    # Pattern types (Phase B)
    "PatternStatus",
    "PatternFeatureRequirement",
    "PatternDefinition",
    "PatternEvaluation",
    "PatternEngineConfig",
    # Concept types (Phase 3)
    "ConceptEvidenceRequirement",
    "ConceptEvidenceGroup",
    "ConceptEvidenceGroupEvaluation",
    "ConceptDefinition",
    "ConceptStatus",
    "ConceptEvaluation",
    "ExpectedConceptEffect",
    "ConceptCheckEffectPreview",
    "ConceptEngineConfig",
    # Session evidence (Phase 4A)
    "SessionEvidenceState",
    "ConceptReevaluationResult",
    "ConceptContradictionRefreshResult",
    "ConceptCheckRefreshResult",
    # Effective evidence (Phase 4B Part 1)
    "EffectiveEvidenceSource",
    "EffectiveEvidenceContribution",
    "EffectiveEvidenceState",
    # Pattern re-evaluation (Phase 4B Part 2)
    "PatternReevaluationResult",
    # Reactive reasoning step (Phase 4C Part 1)
    "ReactiveReasoningStepResult",
    # Reasoning decision gate (Phase 4C Part 2)
    "ReasoningDecisionType",
    "ReasoningDecisionConfig",
    "ReasoningDecision",
    # Hypothesis evaluation (Phase 5A Part 1)
    "HypothesisStatus",
    "HypothesisEngineConfig",
    "HypothesisEvaluation",
    # Differential ranking (Phase 5A Part 2)
    "DifferentialRankingConfig",
    "DifferentialCandidate",
    "DifferentialEvaluation",
    # Diagnostic reasoning summary (Phase 5A Part 3)
    "DiagnosticSummaryStatus",
    "DiagnosticRecommendedAction",
    "DiagnosticSummaryConfig",
    "DiagnosticReasoningSummary",
    # Diagnostic orchestrator (Phase 5A Part 4)
    "OrchestratorNextAction",
    "DiagnosticOrchestratorResult",
    # Classes
    "CognitiveSession",
    "ActivationHistory",
    "ContextEngine",
    "ContradictionDetector",
    "CheckGenerator",
    "PatternEngine",
    "ConceptEngine",
]
