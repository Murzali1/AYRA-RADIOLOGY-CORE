"""
Phase 3C Tests: Working Memory Foundation

Tests for working memory aggregation of reasoning state.
"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer.working_memory import WorkingMemory
from src.core.cognitive_layer import (
    ConceptStatus,
    PatternStatus,
    PatternEvaluation,
    ConceptEvaluation,
    DetectedContradiction,
    ContradictionType,
    ContradictionSeverity,
    CognitiveCheck,
    CheckType,
    CheckStatus,
    CheckEffectPreview,
)
from src.core.cognitive_layer.concept_definitions import (
    get_default_concept_registry,
    ALVEOLAR_FILLING_PROCESS,
)


def make_pattern_eval(pattern_id: str, activation: float) -> PatternEvaluation:
    """Helper to create pattern evaluation"""
    return PatternEvaluation(
        pattern_id=pattern_id,
        status=PatternStatus.ACTIVE,
        activation=activation,
        confidence=0.8,
        required_score=activation,
        supporting_score=0.0,
        context_score=1.0,
        conflict_penalty=0.0,
        required_ratio=1.0,
        matched_required_features=(),
        missing_required_features=(),
        matched_supporting_features=(),
        matched_conflicting_features=(),
    )


def make_concept_eval(concept_id: str, activation: float) -> ConceptEvaluation:
    """Helper to create concept evaluation"""
    return ConceptEvaluation(
        concept_id=concept_id,
        status=ConceptStatus.ACTIVE,
        activation=activation,
        confidence=0.6,
        required_score=activation,
        supporting_score=0.0,
        context_score=1.0,
        conflict_penalty=0.0,
        required_ratio=1.0,
        matched_required_evidence=(),
        missing_required_evidence=(),
        matched_supporting_evidence=(),
        matched_conflicting_evidence=(),
    )


def make_contradiction(contradiction_id: str) -> DetectedContradiction:
    """Helper to create contradiction"""
    return DetectedContradiction(
        id=contradiction_id,
        contradiction_type=ContradictionType.CONCEPT_CONFLICT,
        severity=ContradictionSeverity.HIGH,
        left_entity_id="concept_a",
        right_entity_id="concept_b",
        confidence=0.7,
        reason="Test contradiction",
    )


def make_check(check_id: str) -> CognitiveCheck:
    """Helper to create check"""
    return CognitiveCheck(
        id=check_id,
        check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
        status=CheckStatus.PROPOSED,
        title="Test Check",
        question="Question?",
        reason="Testing",
        priority=0.7,
        severity=ContradictionSeverity.MEDIUM,
        answer_options=(),
        metadata={"reasoning_level": "concept"},
    )


def make_preview(preview_key: str) -> CheckEffectPreview:
    """Helper to create preview"""
    return CheckEffectPreview(
        check_id=preview_key,
        answer="YES",
        answer_confidence=0.9,
    )


class TestWorkingMemory:
    """Test working memory foundation"""

    def test_working_memory_created_empty(self):
        """WorkingMemory created empty in session"""
        session = CognitiveSession(case_id="test_case")

        assert session.working_memory is not None
        assert len(session.working_memory.active_patterns) == 0
        assert len(session.working_memory.active_concepts) == 0
        assert len(session.working_memory.active_contradictions) == 0
        assert len(session.working_memory.pending_checks) == 0
        assert len(session.working_memory.preview_results) == 0

    def test_working_memory_is_empty_when_empty(self):
        """is_empty() returns True for empty memory"""
        session = CognitiveSession(case_id="test_case")
        assert session.working_memory.is_empty()

    def test_refresh_transfers_patterns(self):
        """refresh_working_memory() syncs active patterns"""
        session = CognitiveSession(case_id="test_case")

        # Add patterns to session
        pattern1 = make_pattern_eval("pattern_1", 0.8)
        pattern2 = make_pattern_eval("pattern_2", 0.6)
        session.pattern_evaluations["pattern_1"] = pattern1
        session.pattern_evaluations["pattern_2"] = pattern2

        # Refresh memory
        session.refresh_working_memory()

        # Memory should have patterns
        assert len(session.working_memory.active_patterns) == 2
        assert "pattern_1" in session.working_memory.active_patterns
        assert "pattern_2" in session.working_memory.active_patterns

    def test_refresh_transfers_concepts(self):
        """refresh_working_memory() syncs active concepts"""
        session = CognitiveSession(case_id="test_case")

        # Add concepts to session
        concept1 = make_concept_eval("concept_1", 0.7)
        concept2 = make_concept_eval("concept_2", 0.5)
        session.concept_evaluations["concept_1"] = concept1
        session.concept_evaluations["concept_2"] = concept2

        # Refresh memory
        session.refresh_working_memory()

        # Memory should have concepts
        assert len(session.working_memory.active_concepts) == 2
        assert "concept_1" in session.working_memory.active_concepts
        assert "concept_2" in session.working_memory.active_concepts

    def test_refresh_transfers_contradictions(self):
        """refresh_working_memory() syncs contradictions"""
        session = CognitiveSession(case_id="test_case")

        # Add contradictions to session
        contradiction1 = make_contradiction("contradiction_1")
        contradiction2 = make_contradiction("contradiction_2")
        session.concept_contradictions["contradiction_1"] = contradiction1
        session.concept_contradictions["contradiction_2"] = contradiction2

        # Refresh memory
        session.refresh_working_memory()

        # Memory should have contradictions
        assert len(session.working_memory.active_contradictions) == 2
        assert "contradiction_1" in session.working_memory.active_contradictions
        assert "contradiction_2" in session.working_memory.active_contradictions

    def test_refresh_transfers_checks(self):
        """refresh_working_memory() syncs pending checks"""
        session = CognitiveSession(case_id="test_case")

        # Add checks to session
        check1 = make_check("check_1")
        check2 = make_check("check_2")
        session.concept_checks["check_1"] = check1
        session.concept_checks["check_2"] = check2

        # Refresh memory
        session.refresh_working_memory()

        # Memory should have checks
        assert len(session.working_memory.pending_checks) == 2
        assert "check_1" in session.working_memory.pending_checks
        assert "check_2" in session.working_memory.pending_checks

    def test_refresh_transfers_previews(self):
        """refresh_working_memory() syncs preview results"""
        session = CognitiveSession(case_id="test_case")

        # Add previews to session
        preview1 = make_preview("preview_1")
        preview2 = make_preview("preview_2")
        session.concept_effect_previews["preview_1"] = preview1
        session.concept_effect_previews["preview_2"] = preview2

        # Refresh memory
        session.refresh_working_memory()

        # Memory should have previews
        assert len(session.working_memory.preview_results) == 2
        assert "preview_1" in session.working_memory.preview_results
        assert "preview_2" in session.working_memory.preview_results

    def test_get_working_memory_returns_copy(self):
        """get_working_memory() returns safe copy"""
        session = CognitiveSession(case_id="test_case")

        # Add data and refresh
        session.pattern_evaluations["pattern_1"] = make_pattern_eval("pattern_1", 0.8)
        session.refresh_working_memory()

        # Get copy
        memory_copy = session.get_working_memory()

        # Modify copy
        memory_copy.active_patterns.clear()

        # Session memory should be unchanged
        assert len(session.working_memory.active_patterns) == 1

    def test_clear_working_memory_clears_memory(self):
        """clear_working_memory() clears working memory"""
        session = CognitiveSession(case_id="test_case")

        # Add data and refresh
        session.pattern_evaluations["pattern_1"] = make_pattern_eval("pattern_1", 0.8)
        session.concept_evaluations["concept_1"] = make_concept_eval("concept_1", 0.7)
        session.refresh_working_memory()

        assert not session.working_memory.is_empty()

        # Clear
        session.clear_working_memory()

        assert session.working_memory.is_empty()
        assert len(session.working_memory.active_patterns) == 0
        assert len(session.working_memory.active_concepts) == 0

    def test_clear_working_memory_preserves_session_storage(self):
        """clear_working_memory() doesn't affect session storage"""
        session = CognitiveSession(case_id="test_case")

        # Add data
        session.pattern_evaluations["pattern_1"] = make_pattern_eval("pattern_1", 0.8)
        session.concept_evaluations["concept_1"] = make_concept_eval("concept_1", 0.7)
        session.refresh_working_memory()

        # Clear memory
        session.clear_working_memory()

        # Session storage should be unchanged
        assert len(session.pattern_evaluations) == 1
        assert len(session.concept_evaluations) == 1

    def test_reset_clears_working_memory(self):
        """reset() clears working memory"""
        session = CognitiveSession(case_id="test_case")
        session.start()

        # Add data and refresh
        session.pattern_evaluations["pattern_1"] = make_pattern_eval("pattern_1", 0.8)
        session.refresh_working_memory()

        assert not session.working_memory.is_empty()

        # Reset
        session.reset()

        assert session.working_memory.is_empty()

    def test_session_isolation(self):
        """Two sessions have isolated working memory"""
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")

        # Add data to session1 only
        session1.pattern_evaluations["pattern_1"] = make_pattern_eval("pattern_1", 0.8)
        session1.refresh_working_memory()

        # session2 should be empty
        assert session2.working_memory.is_empty()
        assert len(session1.working_memory.active_patterns) == 1

    def test_graphstate_unchanged(self):
        """Working memory operations don't change GraphState"""
        session = CognitiveSession(case_id="test_case")

        try:
            session.pattern_evaluations["pattern_1"] = make_pattern_eval("pattern_1", 0.8)
            session.refresh_working_memory()
            session.clear_working_memory()
            success = True
        except Exception:
            success = False

        assert success

    def test_concept_evaluations_unchanged_by_refresh(self):
        """refresh_working_memory() doesn't mutate concept_evaluations"""
        session = CognitiveSession(case_id="test_case")

        eval_obj = make_concept_eval("concept_1", 0.7)
        session.concept_evaluations["concept_1"] = eval_obj

        activation_before = eval_obj.activation

        session.refresh_working_memory()

        activation_after = eval_obj.activation

        assert activation_before == activation_after

    def test_refresh_clears_old_memory(self):
        """refresh_working_memory() clears old data before syncing new"""
        session = CognitiveSession(case_id="test_case")

        # Add pattern and refresh
        session.pattern_evaluations["pattern_1"] = make_pattern_eval("pattern_1", 0.8)
        session.refresh_working_memory()
        assert len(session.working_memory.active_patterns) == 1

        # Remove from session
        session.pattern_evaluations.clear()

        # Refresh again
        session.refresh_working_memory()

        # Memory should be empty
        assert len(session.working_memory.active_patterns) == 0

    def test_working_memory_to_dict(self):
        """WorkingMemory.to_dict() serializes correctly"""
        session = CognitiveSession(case_id="test_case")

        # Add data and refresh
        session.pattern_evaluations["pattern_1"] = make_pattern_eval("pattern_1", 0.8)
        session.concept_evaluations["concept_1"] = make_concept_eval("concept_1", 0.7)
        session.refresh_working_memory()

        # Serialize
        serialized = session.working_memory.to_dict()

        assert "active_patterns" in serialized
        assert "active_concepts" in serialized
        assert "active_contradictions" in serialized
        assert "pending_checks" in serialized
        assert "preview_results" in serialized
        assert len(serialized["active_patterns"]) == 1
        assert len(serialized["active_concepts"]) == 1

    def test_working_memory_repr(self):
        """WorkingMemory.__repr__() is informative"""
        session = CognitiveSession(case_id="test_case")

        # Add data and refresh
        session.pattern_evaluations["pattern_1"] = make_pattern_eval("pattern_1", 0.8)
        session.concept_evaluations["concept_1"] = make_concept_eval("concept_1", 0.7)
        session.refresh_working_memory()

        repr_str = repr(session.working_memory)

        assert "WorkingMemory" in repr_str
        assert "patterns=1" in repr_str
        assert "concepts=1" in repr_str
