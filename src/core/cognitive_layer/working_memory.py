"""
Phase 3C: Working Memory

Stores current reasoning state aggregated from session-local objects.

WorkingMemory is a snapshot of active cognitive state:
- Active patterns (from pattern_evaluations)
- Active concepts (from concept_evaluations)
- Active contradictions (from concept_contradictions)
- Pending checks (from concept_checks)
- Preview results (from concept_effect_previews)
- Current focus (center of attention)

Does NOT calculate anything new.
Does NOT store references to GraphState.
Does NOT maintain history.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple
from src.core.cognitive_layer import (
    PatternEvaluation,
    ConceptEvaluation,
    DetectedContradiction,
    CognitiveCheck,
    CheckEffectPreview,
)


class FocusType(str, Enum):
    """Types of objects that can be the current focus"""
    PATTERN = "PATTERN"
    CONCEPT = "CONCEPT"
    CONTRADICTION = "CONTRADICTION"
    CHECK = "CHECK"


@dataclass
class CurrentFocus:
    """
    Center of attention in reasoning.

    Stores which object is currently being analyzed or resolved.
    Does NOT determine what to focus on (that's for attention mechanisms).
    Only stores the current focus state.
    """

    focus_type: Optional[FocusType] = None
    focus_id: Optional[str] = None
    reason: str = ""
    confidence: float = 0.0
    updated_iteration: int = 0

    def is_empty(self) -> bool:
        """Check if focus is empty"""
        return self.focus_type is None or self.focus_id is None

    def clear(self) -> None:
        """Clear focus"""
        self.focus_type = None
        self.focus_id = None
        self.reason = ""
        self.confidence = 0.0
        self.updated_iteration = 0

    def set(
        self,
        focus_type: FocusType,
        focus_id: str,
        reason: str = "",
        confidence: float = 0.0,
        iteration: int = 0,
    ) -> None:
        """Set focus to specific object"""
        self.focus_type = focus_type
        self.focus_id = focus_id
        self.reason = reason
        self.confidence = confidence
        self.updated_iteration = iteration

    def get_snapshot(self) -> "CurrentFocus":
        """Return safe copy"""
        return CurrentFocus(
            focus_type=self.focus_type,
            focus_id=self.focus_id,
            reason=self.reason,
            confidence=self.confidence,
            updated_iteration=self.updated_iteration,
        )

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "focus_type": self.focus_type.value if self.focus_type else None,
            "focus_id": self.focus_id,
            "reason": self.reason,
            "confidence": self.confidence,
            "updated_iteration": self.updated_iteration,
        }

    def __repr__(self) -> str:
        if self.is_empty():
            return "CurrentFocus(empty)"
        return f"CurrentFocus({self.focus_type.value}:{self.focus_id}@iter{self.updated_iteration})"


@dataclass
class WorkingMemory:
    """
    Current reasoning state snapshot.

    Stores only active objects from session-local storage.
    No history, no archive, no GraphState references.
    """

    # Active patterns (pattern_id → PatternEvaluation)
    active_patterns: Dict[str, PatternEvaluation] = field(default_factory=dict)

    # Active concepts (concept_id → ConceptEvaluation)
    active_concepts: Dict[str, ConceptEvaluation] = field(default_factory=dict)

    # Contradictions (contradiction_id → DetectedContradiction)
    active_contradictions: Dict[str, DetectedContradiction] = field(default_factory=dict)

    # Pending checks ranked by diagnostic value (check_id → CognitiveCheck)
    pending_checks: Dict[str, CognitiveCheck] = field(default_factory=dict)

    # Preview results (preview_key → CheckEffectPreview)
    preview_results: Dict[str, CheckEffectPreview] = field(default_factory=dict)

    # Center of attention (what is being analyzed now)
    current_focus: CurrentFocus = field(default_factory=CurrentFocus)

    def is_empty(self) -> bool:
        """Check if memory is empty (only checks active objects, not focus)"""
        return (
            len(self.active_patterns) == 0
            and len(self.active_concepts) == 0
            and len(self.active_contradictions) == 0
            and len(self.pending_checks) == 0
            and len(self.preview_results) == 0
        )

    def clear(self) -> None:
        """Clear all working memory (session only)"""
        self.active_patterns.clear()
        self.active_concepts.clear()
        self.active_contradictions.clear()
        self.pending_checks.clear()
        self.preview_results.clear()
        # Note: focus is NOT cleared here, only by explicit clear_current_focus()

    def clear_all(self) -> None:
        """Clear all memory including focus (for session reset)"""
        self.clear()
        self.current_focus.clear()

    def get_snapshot(self) -> "WorkingMemory":
        """Return safe copy of current state"""
        return WorkingMemory(
            active_patterns=dict(self.active_patterns),
            active_concepts=dict(self.active_concepts),
            active_contradictions=dict(self.active_contradictions),
            pending_checks=dict(self.pending_checks),
            preview_results=dict(self.preview_results),
            current_focus=self.current_focus.get_snapshot(),
        )

    def set_current_focus(
        self,
        focus_type: FocusType,
        focus_id: str,
        reason: str = "",
        confidence: float = 0.0,
        iteration: int = 0,
    ) -> None:
        """
        Set current focus explicitly.

        Does NOT automatically select focus based on rules.
        Only stores what is explicitly set.
        """
        self.current_focus.set(focus_type, focus_id, reason, confidence, iteration)

    def get_current_focus(self) -> CurrentFocus:
        """Get safe copy of current focus"""
        return self.current_focus.get_snapshot()

    def clear_current_focus(self) -> None:
        """Clear focus only (keep other memory)"""
        self.current_focus.clear()

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "active_patterns": {k: v.to_dict() for k, v in self.active_patterns.items()},
            "active_concepts": {k: v.to_dict() for k, v in self.active_concepts.items()},
            "active_contradictions": {k: v.to_dict() for k, v in self.active_contradictions.items()},
            "pending_checks": {k: v.to_dict() for k, v in self.pending_checks.items()},
            "preview_results": {k: v.to_dict() for k, v in self.preview_results.items()},
            "current_focus": self.current_focus.to_dict(),
        }

    def __repr__(self) -> str:
        focus_str = "no-focus" if self.current_focus.is_empty() else str(self.current_focus)
        return (
            f"WorkingMemory("
            f"patterns={len(self.active_patterns)}, "
            f"concepts={len(self.active_concepts)}, "
            f"contradictions={len(self.active_contradictions)}, "
            f"checks={len(self.pending_checks)}, "
            f"previews={len(self.preview_results)}, "
            f"focus={focus_str})"
        )
