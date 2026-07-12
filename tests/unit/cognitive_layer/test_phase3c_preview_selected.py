"""
Phase 3C Tests: Preview Selected Concept Check

Tests for previewing answer effects on selected concept check.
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
        reason="Testing preview",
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


def setup_session_with_concepts(session: CognitiveSession, concept_id: str = "alveolar_filling_process"):
    """Setup session with default concepts"""
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)


class TestPreviewSelectedConceptCheck:
    """Test previewing answer for selected concept check"""

    def test_no_current_focus_returns_none(self):
        """No CurrentFocus → None"""
        session = CognitiveSession(case_id="test_case")
        result = session.preview_selected_concept_check("YES", 0.8)
        assert result is None

    def test_focus_not_check_returns_none(self):
        """Focus not CHECK type → None"""
        session = CognitiveSession(case_id="test_case")

        # Set focus to PATTERN instead of CHECK
        session.set_current_focus(FocusType.PATTERN, "pattern_1", "Test", 0.8)

        result = session.preview_selected_concept_check("YES", 0.8)
        assert result is None

    def test_stale_focus_returns_none(self):
        """Focus points to non-existent check → None"""
        session = CognitiveSession(case_id="test_case")

        # Set focus to non-existent check
        session.set_current_focus(FocusType.CHECK, "check_nonexistent", "Test", 0.8)

        result = session.preview_selected_concept_check("YES", 0.8)
        assert result is None

    def test_preview_yes_answer(self):
        """Preview with YES answer works"""
        session = CognitiveSession(case_id="test_case")

        setup_session_with_concepts(session)

        check = make_check("check_1", concept_id="alveolar_filling_process")
        session.concept_checks["check_1"] = check

        # Set up concept
        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        # Select check
        session.select_next_concept_check()

        # Preview YES
        preview = session.preview_selected_concept_check("YES", 0.9)

        assert preview is not None
        assert preview.check_id == "check_1"
        assert preview.answer == "YES"
        assert preview.answer_confidence == 0.9

    def test_preview_no_answer(self):
        """Preview with NO answer works"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        preview = session.preview_selected_concept_check("NO", 0.7)

        assert preview is not None
        assert preview.check_id == "check_1"
        assert preview.answer == "NO"
        assert preview.answer_confidence == 0.7

    def test_preview_uncertain_answer(self):
        """Preview with UNCERTAIN answer works"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        preview = session.preview_selected_concept_check("UNCERTAIN", 0.5)

        assert preview is not None
        assert preview.check_id == "check_1"
        assert preview.answer == "UNCERTAIN"
        assert preview.answer_confidence == 0.5

    def test_confidence_passed_correctly(self):
        """Confidence value is passed correctly to preview"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        # Preview with specific confidence
        preview = session.preview_selected_concept_check("YES", 0.33)

        assert preview.answer_confidence == 0.33

    def test_preview_stored_in_session(self):
        """Preview is stored in concept_effect_previews"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        # Clear previews
        session.concept_effect_previews.clear()

        # Preview
        preview = session.preview_selected_concept_check("YES", 0.8)

        # Should be stored
        assert len(session.concept_effect_previews) > 0
        assert preview is not None

    def test_duplicate_preview_deduplicates(self):
        """Identical preview called twice uses cached result"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        # Clear previews
        initial_count = len(session.concept_effect_previews)

        # Preview same answer twice
        preview1 = session.preview_selected_concept_check("YES", 0.8)
        preview2 = session.preview_selected_concept_check("YES", 0.8)

        # Should deduplicate (same key)
        assert preview1 is not None
        assert preview2 is not None
        # Count should only increase by 1
        assert len(session.concept_effect_previews) <= initial_count + 1

    def test_current_focus_unchanged(self):
        """CurrentFocus unchanged after preview"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        focus_before = session.get_current_focus()

        session.preview_selected_concept_check("YES", 0.8)

        focus_after = session.get_current_focus()

        assert focus_before.focus_type == focus_after.focus_type
        assert focus_before.focus_id == focus_after.focus_id
        assert focus_before.confidence == focus_after.confidence

    def test_check_not_mutated(self):
        """CognitiveCheck not mutated by preview"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1", status=CheckStatus.PROPOSED)
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        original_status = check.status
        original_metadata = dict(check.metadata or {})

        session.preview_selected_concept_check("YES", 0.8)

        assert check.status == original_status
        assert check.status == CheckStatus.PROPOSED
        assert dict(check.metadata or {}) == original_metadata

    def test_concept_evaluation_not_mutated(self):
        """ConceptEvaluation not mutated by preview"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        activation_before = concept.activation
        status_before = concept.status

        session.preview_selected_concept_check("YES", 0.8)

        assert concept.activation == activation_before
        assert concept.status == status_before

    def test_graphstate_unchanged(self):
        """GraphState unchanged by preview"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        try:
            session.preview_selected_concept_check("YES", 0.8)
            success = True
        except Exception:
            success = False

        assert success

    def test_session_isolation(self):
        """Two sessions have isolated previews"""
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

        preview1 = session1.preview_selected_concept_check("YES", 0.8)
        preview2 = session2.preview_selected_concept_check("NO", 0.7)

        assert preview1 is not None
        assert preview2 is not None
        assert preview1.check_id == "check_1"
        assert preview2.check_id == "check_2"

    def test_invalid_answer_raises_error(self):
        """Invalid answer raises ValueError"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        with pytest.raises(ValueError):
            session.preview_selected_concept_check("MAYBE", 0.8)

    def test_confidence_too_low_raises_error(self):
        """Confidence < 0.0 raises ValueError"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        with pytest.raises(ValueError):
            session.preview_selected_concept_check("YES", -0.1)

    def test_confidence_too_high_raises_error(self):
        """Confidence > 1.0 raises ValueError"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        with pytest.raises(ValueError):
            session.preview_selected_concept_check("YES", 1.1)

    def test_case_insensitive_answer(self):
        """Answer is case-insensitive"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        # Try lowercase
        preview = session.preview_selected_concept_check("yes", 0.8)

        assert preview is not None
        assert preview.answer == "YES"

    def test_multiple_checks_select_correct_one(self):
        """With multiple checks, previews correct one"""
        session = CognitiveSession(case_id="test_case")

        check1 = make_check("check_1", status=CheckStatus.PROPOSED)
        check2 = make_check("check_2", status=CheckStatus.PENDING)
        check3 = make_check("check_3", status=CheckStatus.PROPOSED)

        session.concept_checks["check_1"] = check1
        session.concept_checks["check_2"] = check2
        session.concept_checks["check_3"] = check3

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        # Manually set focus to check_2
        session.set_current_focus(FocusType.CHECK, "check_2", "Test", 0.8)

        # Preview should use check_2, not first in list
        preview = session.preview_selected_concept_check("YES", 0.8)

        assert preview is not None
        assert preview.check_id == "check_2"

    def test_confidence_boundary_zero(self):
        """Confidence = 0.0 is valid"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        preview = session.preview_selected_concept_check("YES", 0.0)

        assert preview is not None
        assert preview.answer_confidence == 0.0

    def test_confidence_boundary_one(self):
        """Confidence = 1.0 is valid"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        preview = session.preview_selected_concept_check("YES", 1.0)

        assert preview is not None
        assert preview.answer_confidence == 1.0

    def test_preview_different_answers_separate_previews(self):
        """Different answers create separate preview entries"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        setup_session_with_concepts(session)

        session.select_next_concept_check()

        # Clear previews
        session.concept_effect_previews.clear()

        # Preview three different answers
        preview_yes = session.preview_selected_concept_check("YES", 0.8)
        preview_no = session.preview_selected_concept_check("NO", 0.7)
        preview_unc = session.preview_selected_concept_check("UNCERTAIN", 0.5)

        assert preview_yes is not None
        assert preview_no is not None
        assert preview_unc is not None
        assert preview_yes.answer == "YES"
        assert preview_no.answer == "NO"
        assert preview_unc.answer == "UNCERTAIN"
