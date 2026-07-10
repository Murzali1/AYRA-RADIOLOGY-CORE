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
)
from .cognitive_session import CognitiveSession
from .activation_history import ActivationHistory
from .context_engine import ContextEngine

__all__ = [
    # Types
    "NodeType",
    "EdgeType",
    "ActivationEventType",
    "SessionState",
    "ContextType",
    "EvidenceScope",
    "KnowledgeNode",
    "KnowledgeEdge",
    "NodeActivationState",
    "ActivationEvidence",
    "CognitiveSessionConfig",
    "CognitiveSessionMetadata",
    "ReasoningStep",
    "CognitiveResult",
    "ResultStatus",
    "ContextFact",
    "ContextCondition",
    "ContextRule",
    "ContextModification",
    "ContextEngineConfig",
    # Classes
    "CognitiveSession",
    "ActivationHistory",
    "ContextEngine",
]
