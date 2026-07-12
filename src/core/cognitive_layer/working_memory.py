"""
Phase 3C: Working Memory

Stores current reasoning state aggregated from session-local objects.

WorkingMemory is a snapshot of active cognitive state:
- Active patterns (from pattern_evaluations)
- Active concepts (from concept_evaluations)
- Active contradictions (from concept_contradictions)
- Pending checks (from concept_checks)
- Preview results (from concept_effect_previews)

Does NOT calculate anything new.
Does NOT store references to GraphState.
Does NOT maintain history.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from src.core.cognitive_layer import (
    PatternEvaluation,
    ConceptEvaluation,
    DetectedContradiction,
    CognitiveCheck,
    CheckEffectPreview,
)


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

    def is_empty(self) -> bool:
        """Check if memory is empty"""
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

    def get_snapshot(self) -> "WorkingMemory":
        """Return safe copy of current state"""
        return WorkingMemory(
            active_patterns=dict(self.active_patterns),
            active_concepts=dict(self.active_concepts),
            active_contradictions=dict(self.active_contradictions),
            pending_checks=dict(self.pending_checks),
            preview_results=dict(self.preview_results),
        )

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "active_patterns": {k: v.to_dict() for k, v in self.active_patterns.items()},
            "active_concepts": {k: v.to_dict() for k, v in self.active_concepts.items()},
            "active_contradictions": {k: v.to_dict() for k, v in self.active_contradictions.items()},
            "pending_checks": {k: v.to_dict() for k, v in self.pending_checks.items()},
            "preview_results": {k: v.to_dict() for k, v in self.preview_results.items()},
        }

    def __repr__(self) -> str:
        return (
            f"WorkingMemory("
            f"patterns={len(self.active_patterns)}, "
            f"concepts={len(self.active_concepts)}, "
            f"contradictions={len(self.active_contradictions)}, "
            f"checks={len(self.pending_checks)}, "
            f"previews={len(self.preview_results)})"
        )
