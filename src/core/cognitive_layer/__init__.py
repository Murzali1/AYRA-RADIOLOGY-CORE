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
)
from .cognitive_session import CognitiveSession
from .activation_history import ActivationHistory
from .context_engine import ContextEngine
from .contradiction_detector import ContradictionDetector
from .check_generator import CheckGenerator
from .pattern_engine import PatternEngine

__all__ = [
    # Types - Basic
    "NodeType",
    "EdgeType",
    "ActivationEventType",
    "SessionState",
    # Types - Context (Phase 2A)
    "ContextType",
    "EvidenceScope",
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
    # Classes
    "CognitiveSession",
    "ActivationHistory",
    "ContextEngine",
    "ContradictionDetector",
    "CheckGenerator",
    "PatternEngine",
]
