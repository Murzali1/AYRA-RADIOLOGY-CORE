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
    KnowledgeNode,
    KnowledgeEdge,
    NodeActivationState,
    ActivationEvidence,
    CognitiveSessionConfig,
    CognitiveSessionMetadata,
    ReasoningStep,
    CognitiveResult,
    ResultStatus,
)
from .cognitive_session import CognitiveSession
from .activation_history import ActivationHistory

__all__ = [
    # Types
    "NodeType",
    "EdgeType",
    "ActivationEventType",
    "SessionState",
    "KnowledgeNode",
    "KnowledgeEdge",
    "NodeActivationState",
    "ActivationEvidence",
    "CognitiveSessionConfig",
    "CognitiveSessionMetadata",
    "ReasoningStep",
    "CognitiveResult",
    "ResultStatus",
    # Classes
    "CognitiveSession",
    "ActivationHistory",
]
