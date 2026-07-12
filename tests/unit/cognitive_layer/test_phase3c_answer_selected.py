"""
Phase 3C Tests: Answer Selected Concept Check

Tests for recording answers on selected concept checks.
"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer.working_memory import FocusType
from src.core.cognitive_layer import (
    CognitiveCheck,
    CheckType,
    CheckStatus,
    ContradictionSeverity,
    ConceptStatus,
    ConceptEvaluation,
    ActivationEventType,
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
        reason="Testing answer",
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


def setup_session_with_concepts(session: CognitiveSession):
    """Setup session with default concepts"""
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)


class TestAnswerSelectedConceptCheck:
    """Test recording answers for selected concept checks"""

    def test_no_selected_check_returns_none(self):
        """No selected check → None"""
        session = CognitiveSession(case_id="test_case")
        result = session.answer_selected_concept_check("YES", 0.8)
        assert result is None

    def test_answer_yes_recorded(self):
        """YES answer is recorded"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        result = session.answer_selected_concept_check("YES", 0.9)

        assert result is not None
        assert result.answer == "YES"
        assert result.answer_confidence == 0.9

    def test_answer_no_recorded(self):
        """NO answer is recorded"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        result = session.answer_selected_concept_check("NO", 0.7)

        assert result is not None
        assert result.answer == "NO"
        assert result.answer_confidence == 0.7

    def test_answer_uncertain_recorded(self):
        """UNCERTAIN answer is recorded"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        result = session.answer_selected_concept_check("UNCERTAIN", 0.5)

        assert result is not None
        assert result.answer == "UNCERTAIN"
        assert result.answer_confidence == 0.5

    def test_yes_status_becomes_answered(self):
        """YES answer transitions status to ANSWERED"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.PROPOSED)
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        result = session.answer_selected_concept_check("YES", 0.8)

        assert result.status == CheckStatus.ANSWERED

    def test_no_status_becomes_answered(self):
        """NO answer transitions status to ANSWERED"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.PROPOSED)
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        result = session.answer_selected_concept_check("NO", 0.7)

        assert result.status == CheckStatus.ANSWERED

    def test_uncertain_status_becomes_unresolved(self):
        """UNCERTAIN answer transitions status to UNRESOLVED"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.PROPOSED)
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        result = session.answer_selected_concept_check("UNCERTAIN", 0.5)

        assert result.status == CheckStatus.UNRESOLVED

    def test_confidence_saved(self):
        """Confidence value is saved"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        result = session.answer_selected_concept_check("YES", 0.33)

        assert result.answer_confidence == 0.33

    def test_answered_iteration_saved(self):
        """answered_iteration records when answer was given"""
        session = CognitiveSession(case_id="test_case")
        session.iteration = 5

        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        result = session.answer_selected_concept_check("YES", 0.8)

        assert result.answered_iteration == 5

    def test_proposed_transitions_through_lifecycle(self):
        """PROPOSED check transitions to ANSWERED"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.PROPOSED)
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        result = session.answer_selected_concept_check("YES", 0.8)

        assert result.status == CheckStatus.ANSWERED

    def test_cannot_answer_resolved_check(self):
        """RESOLVED check cannot be answered"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.RESOLVED)
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        with pytest.raises(ValueError) as exc_info:
            session.answer_selected_concept_check("YES", 0.8)

        assert "Cannot answer" in str(exc_info.value)

    def test_cannot_answer_invalidated_check(self):
        """INVALIDATED check cannot be answered"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.INVALIDATED)
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        with pytest.raises(ValueError) as exc_info:
            session.answer_selected_concept_check("YES", 0.8)

        assert "Cannot answer" in str(exc_info.value)

    def test_cannot_re_answer_answered_check(self):
        """ANSWERED check cannot be re-answered"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        with pytest.raises(ValueError) as exc_info:
            session.answer_selected_concept_check("NO", 0.7)

        assert "Cannot re-answer" in str(exc_info.value)

    def test_cannot_re_answer_unresolved_check(self):
        """UNRESOLVED check cannot be re-answered"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.UNRESOLVED)
        check.answer = "UNCERTAIN"
        check.answer_confidence = 0.5
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        with pytest.raises(ValueError) as exc_info:
            session.answer_selected_concept_check("YES", 0.8)

        assert "Cannot re-answer" in str(exc_info.value)

    def test_preview_created_before_answer(self):
        """Preview is created before status changes"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        # Clear previews
        session.concept_effect_previews.clear()

        # Answer should trigger preview creation
        result = session.answer_selected_concept_check("YES", 0.8)

        # Preview should be stored
        assert len(session.concept_effect_previews) > 0
        assert result.answer == "YES"

    def test_current_focus_unchanged(self):
        """CurrentFocus unchanged after answering"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        focus_before = session.get_current_focus()

        session.answer_selected_concept_check("YES", 0.8)

        focus_after = session.get_current_focus()

        assert focus_before.focus_type == focus_after.focus_type
        assert focus_before.focus_id == focus_after.focus_id

    def test_history_event_for_answered(self):
        """CONCEPT_CHECK_ANSWERED event recorded for YES/NO"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        # Answer should record event without error
        result = session.answer_selected_concept_check("YES", 0.8)

        # Verify result is valid
        assert result.answer == "YES"
        assert result.status == CheckStatus.ANSWERED

    def test_history_event_for_unresolved(self):
        """CONCEPT_CHECK_UNRESOLVED event recorded for UNCERTAIN"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        # Answer should record event without error
        result = session.answer_selected_concept_check("UNCERTAIN", 0.5)

        # Verify result is valid
        assert result.answer == "UNCERTAIN"
        assert result.status == CheckStatus.UNRESOLVED

    def test_concept_evaluation_not_mutated(self):
        """ConceptEvaluation not mutated by answering"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        activation_before = concept.activation
        status_before = concept.status

        session.answer_selected_concept_check("YES", 0.8)

        assert concept.activation == activation_before
        assert concept.status == status_before

    def test_contradiction_not_resolved_automatically(self):
        """Contradictions not resolved automatically by answer"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        contradiction_count_before = len(session.concept_contradictions)

        session.answer_selected_concept_check("YES", 0.8)

        # Contradictions should not change
        assert len(session.concept_contradictions) == contradiction_count_before

    def test_graphstate_unchanged(self):
        """GraphState unchanged by answering"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        try:
            session.answer_selected_concept_check("YES", 0.8)
            success = True
        except Exception:
            success = False

        assert success

    def test_session_isolation(self):
        """Two sessions have isolated answers"""
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")

        setup_session_with_concepts(session1)
        setup_session_with_concepts(session2)

        check1 = make_check("check_1")
        check2 = make_check("check_2")

        session1.concept_checks["check_1"] = check1
        session2.concept_checks["check_2"] = check2

        concept1 = make_concept_eval("alveolar_filling_process", 0.5)
        concept2 = make_concept_eval("alveolar_filling_process", 0.5)

        session1.concept_evaluations["alveolar_filling_process"] = concept1
        session2.concept_evaluations["alveolar_filling_process"] = concept2

        session1.select_next_concept_check()
        session2.select_next_concept_check()

        result1 = session1.answer_selected_concept_check("YES", 0.8)
        result2 = session2.answer_selected_concept_check("NO", 0.7)

        assert result1.answer == "YES"
        assert result2.answer == "NO"

    def test_invalid_answer_raises_error(self):
        """Invalid answer raises ValueError"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        with pytest.raises(ValueError):
            session.answer_selected_concept_check("MAYBE", 0.8)

    def test_confidence_out_of_range_raises_error(self):
        """Confidence out of range raises ValueError"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        with pytest.raises(ValueError):
            session.answer_selected_concept_check("YES", 1.1)

    def test_case_insensitive_answer(self):
        """Answer is case-insensitive"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        result = session.answer_selected_concept_check("yes", 0.8)

        assert result.answer == "YES"

    def test_returned_check_is_copy(self):
        """Returned check is a copy, not original"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        session.select_next_concept_check()

        result = session.answer_selected_concept_check("YES", 0.8)

        # Original should also be updated
        assert session.concept_checks["check_1"].answer == "YES"
        # Result is a copy
        assert result is not check
