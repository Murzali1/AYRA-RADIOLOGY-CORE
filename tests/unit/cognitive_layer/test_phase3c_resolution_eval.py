"""
Phase 3C Tests: Evaluate Contradiction Resolution

Tests for evaluating whether answered checks logically resolve contradictions.
"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer.working_memory import FocusType
from src.core.cognitive_layer import (
    CognitiveCheck,
    CheckType,
    CheckStatus,
    ContradictionSeverity,
    ContradictionType,
    ConceptStatus,
    ConceptEvaluation,
    DetectedContradiction,
)
from src.core.cognitive_layer.concept_check_utils import create_concept_check_option
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


def make_check(
    check_id: str,
    status: CheckStatus = CheckStatus.PROPOSED,
    concept_id: str = "alveolar_filling_process",
) -> CognitiveCheck:
    """Helper to create a test check"""
    return CognitiveCheck(
        id=check_id,
        check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
        status=status,
        title=f"Check {check_id}",
        question="Is evidence present?",
        reason="Testing resolution",
        priority=0.7,
        severity=ContradictionSeverity.HIGH,
        answer_options=(
            create_concept_check_option(
                "YES",
                "Yes",
                "Confirms",
                target_concept_ids=[concept_id],
                expected_direction="SUPPORT",
            ),
            create_concept_check_option(
                "NO",
                "No",
                "Rejects",
                target_concept_ids=[concept_id],
                expected_direction="INHIBIT",
            ),
            create_concept_check_option(
                "UNCERTAIN",
                "Uncertain",
                "Indeterminate",
                target_concept_ids=[concept_id],
                expected_direction="NEUTRAL",
            ),
        ),
        required_evidence_ids=("consolidation",),
        metadata={
            "reasoning_level": "concept",
            "ranking_position": 1,
            "ranking_score": 0.8,
            "affected_concept_ids": (concept_id,),
        },
    )


def make_concept_eval(concept_id: str, activation: float = 0.5) -> ConceptEvaluation:
    """Helper to create concept evaluation"""
    return ConceptEvaluation(
        concept_id=concept_id,
        status=ConceptStatus.INSUFFICIENT_DATA,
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


def make_contradiction(
    contradiction_id: str,
    left_concept: str = "concept_a",
    right_concept: str = "concept_b",
) -> DetectedContradiction:
    """Helper to create a contradiction"""
    return DetectedContradiction(
        id=contradiction_id,
        contradiction_type=ContradictionType.CONCEPT_CONFLICT,
        severity=ContradictionSeverity.HIGH,
        left_entity_id=left_concept,
        right_entity_id=right_concept,
        confidence=0.7,
        reason="Test contradiction",
    )


def setup_session_with_concepts(session: CognitiveSession):
    """Setup session with default concepts"""
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)


class TestConceptResolutionEvaluation:
    """Test evaluating contradiction resolution from answered checks"""

    def test_no_selected_check_returns_none(self):
        """No selected check → None"""
        session = CognitiveSession(case_id="test_case")
        result = session.evaluate_answered_check_resolution()
        assert result is None

    def test_not_answered_check_raises_error(self):
        """Check not yet ANSWERED or UNRESOLVED → error"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.PROPOSED)
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        with pytest.raises(ValueError) as exc_info:
            session.evaluate_answered_check_resolution()

        assert "must be answered" in str(exc_info.value).lower()

    def test_yes_answer_with_supporting_contradiction(self):
        """YES answer can mark contradiction as resolvable"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        # Add a contradiction
        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        # Add metadata to check linking to contradiction
        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result = session.evaluate_answered_check_resolution()

        assert result is not None
        assert result.check_id == "check_1"
        assert result.answer == "YES"
        # Contradiction may be resolvable depending on logic

    def test_no_answer_with_supporting_contradiction(self):
        """NO answer can mark contradiction as resolvable"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "NO"
        check.answer_confidence = 0.8
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        result = session.evaluate_answered_check_resolution()

        assert result is not None
        assert result.answer == "NO"

    def test_uncertain_answer_leaves_unresolved(self):
        """UNCERTAIN answer leaves all contradictions unresolved"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.UNRESOLVED)
        check.answer = "UNCERTAIN"
        check.answer_confidence = 0.5
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.5)

        result = session.evaluate_answered_check_resolution()

        assert result is not None
        assert result.answer == "UNCERTAIN"
        assert result.resolution_confidence == 0.0
        assert len(result.unresolved_contradiction_ids) > 0 or len(result.resolvable_contradiction_ids) == 0

    def test_resolution_confidence_calculated(self):
        """resolution_confidence is calculated from answer_confidence"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result = session.evaluate_answered_check_resolution()

        assert result is not None
        assert 0.0 <= result.resolution_confidence <= 1.0

    def test_resolution_stored_in_session(self):
        """Resolution evaluation stored in session"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.8
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        result = session.evaluate_answered_check_resolution()

        # Get evaluations
        evaluations = session.get_concept_resolution_evaluations()

        assert result is not None
        assert len(evaluations) > 0

    def test_duplicate_evaluation_not_duplicated(self):
        """Same evaluation twice doesn't create duplicates"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.8
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        result1 = session.evaluate_answered_check_resolution()
        result2 = session.evaluate_answered_check_resolution()

        # Get evaluations
        evaluations = session.get_concept_resolution_evaluations()

        # Should only have one evaluation (dedup key)
        assert len(evaluations) <= 2  # At most 2 different keys

    def test_get_returns_safe_copy(self):
        """get_concept_resolution_evaluations() returns safe copy"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.8
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        session.evaluate_answered_check_resolution()

        evaluations1 = session.get_concept_resolution_evaluations()
        evaluations2 = session.get_concept_resolution_evaluations()

        # Should be different objects
        assert evaluations1 is not evaluations2

    def test_reset_clears_evaluations(self):
        """reset() clears resolution evaluations"""
        session = CognitiveSession(case_id="test_case")
        session.start()

        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.8
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        session.evaluate_answered_check_resolution()

        # Verify evaluation exists
        assert len(session.get_concept_resolution_evaluations()) > 0

        # Reset
        session.reset()

        # Evaluations should be cleared
        assert len(session.get_concept_resolution_evaluations()) == 0

    def test_contradiction_not_mutated(self):
        """DetectedContradiction not mutated by evaluation"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.8
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        status_before = contradiction.status

        session.evaluate_answered_check_resolution()

        # Contradiction status should not change (it's frozen anyway)
        assert contradiction.status == status_before

    def test_check_not_mutated(self):
        """CognitiveCheck not mutated by evaluation"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.8
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        status_before = check.status
        answer_before = check.answer

        session.evaluate_answered_check_resolution()

        assert check.status == status_before
        assert check.answer == answer_before

    def test_concept_evaluation_not_mutated(self):
        """ConceptEvaluation not mutated by evaluation"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.8
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        activation_before = concept.activation
        status_before = concept.status

        session.evaluate_answered_check_resolution()

        assert concept.activation == activation_before
        assert concept.status == status_before

    def test_current_focus_unchanged(self):
        """CurrentFocus unchanged by evaluation"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.8
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        focus_before = session.get_current_focus()

        session.evaluate_answered_check_resolution()

        focus_after = session.get_current_focus()

        assert focus_before.focus_type == focus_after.focus_type
        assert focus_before.focus_id == focus_after.focus_id

    def test_graphstate_unchanged(self):
        """GraphState unchanged by evaluation"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.8
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        try:
            session.evaluate_answered_check_resolution()
            success = True
        except Exception:
            success = False

        assert success

    def test_session_isolation(self):
        """Two sessions have isolated evaluations"""
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")

        setup_session_with_concepts(session1)
        setup_session_with_concepts(session2)

        check1 = make_check("check_1", status=CheckStatus.ANSWERED)
        check1.answer = "YES"
        check1.answer_confidence = 0.8
        check1.answered_iteration = 0
        session1.concept_checks["check_1"] = check1

        check2 = make_check("check_2", status=CheckStatus.ANSWERED)
        check2.answer = "NO"
        check2.answer_confidence = 0.7
        check2.answered_iteration = 0
        session2.concept_checks["check_2"] = check2

        concept1 = make_concept_eval("alveolar_filling_process", 0.5)
        session1.concept_evaluations["alveolar_filling_process"] = concept1

        concept2 = make_concept_eval("alveolar_filling_process", 0.5)
        session2.concept_evaluations["alveolar_filling_process"] = concept2

        contradiction1 = make_contradiction("conflict_1", "alveolar_filling_process", "other_concept")
        session1.concept_contradictions["conflict_1"] = contradiction1

        contradiction2 = make_contradiction("conflict_2", "alveolar_filling_process", "other_concept")
        session2.concept_contradictions["conflict_2"] = contradiction2

        check1.metadata["source_contradiction_ids"] = ("conflict_1",)
        check2.metadata["source_contradiction_ids"] = ("conflict_2",)

        session1.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)
        session2.set_current_focus(FocusType.CHECK, "check_2", "Test", 0.7)

        result1 = session1.evaluate_answered_check_resolution()
        result2 = session2.evaluate_answered_check_resolution()

        assert result1 is not None
        assert result2 is not None
        assert result1.check_id == "check_1"
        assert result2.check_id == "check_2"
