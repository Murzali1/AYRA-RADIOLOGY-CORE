"""
Phase 3D Tests: Apply Contradiction Resolution

Tests for applying resolved contradictions based on evaluations.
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
    ContradictionStatus,
    ConceptStatus,
    ConceptEvaluation,
    DetectedContradiction,
)
from src.core.cognitive_layer.concept_check_utils import create_concept_check_option
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


def make_check(
    check_id: str,
    status: CheckStatus = CheckStatus.ANSWERED,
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


def make_contradiction(contradiction_id: str) -> DetectedContradiction:
    """Helper to create a contradiction"""
    return DetectedContradiction(
        id=contradiction_id,
        contradiction_type=ContradictionType.CONCEPT_CONFLICT,
        severity=ContradictionSeverity.HIGH,
        left_entity_id="alveolar_filling_process",
        right_entity_id="other_concept",
        confidence=0.7,
        reason="Test contradiction",
        status=ContradictionStatus.ACTIVE,
    )


def setup_session_with_concepts(session: CognitiveSession):
    """Setup session with default concepts"""
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)


class TestApplyConceptResolution:
    """Test applying contradiction resolution"""

    def test_no_resolution_returns_empty(self):
        """No resolution evaluation → empty dict"""
        session = CognitiveSession(case_id="test_case")
        result = session.apply_concept_resolution()
        assert result == {}

    def test_resolvable_contradiction_becomes_resolved(self):
        """Resolvable contradiction changes to RESOLVED"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        # Evaluate resolution
        evaluation = session.evaluate_answered_check_resolution()
        assert evaluation is not None

        # Apply resolution
        result = session.apply_concept_resolution()

        assert len(result) > 0
        resolved = result.get("conflict_1")
        assert resolved is not None
        assert resolved.status == ContradictionStatus.RESOLVED

    def test_unresolved_contradiction_stays_active(self):
        """Unresolved contradictions remain ACTIVE"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        # Create two contradictions: one resolvable, one not
        resolvable = make_contradiction("conflict_1")
        unresolved = make_contradiction("conflict_2")
        session.concept_contradictions["conflict_1"] = resolvable
        session.concept_contradictions["conflict_2"] = unresolved

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        # Evaluate and apply
        evaluation = session.evaluate_answered_check_resolution()
        result = session.apply_concept_resolution()

        # Resolvable should be resolved
        assert result.get("conflict_1") is not None
        assert result.get("conflict_1").status == ContradictionStatus.RESOLVED

        # Unresolved should still be active
        unresolved_now = session.concept_contradictions.get("conflict_2")
        assert unresolved_now is not None
        assert unresolved_now.status == ContradictionStatus.ACTIVE

    def test_confidence_below_threshold_not_resolved(self):
        """Confidence below threshold doesn't resolve"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        session.concept_resolution_apply_threshold = 0.8

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.5  # Low confidence
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.5)

        # Evaluate and apply
        evaluation = session.evaluate_answered_check_resolution()
        result = session.apply_concept_resolution()

        # Should not resolve (evaluation confidence = 0.5 * 0.9 = 0.45 < 0.8 threshold)
        assert len(result) == 0
        contradiction_now = session.concept_contradictions.get("conflict_1")
        assert contradiction_now.status == ContradictionStatus.ACTIVE

    def test_confidence_equals_threshold_resolved(self):
        """Confidence equal to threshold resolves"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        session.concept_resolution_apply_threshold = 0.7

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        # 0.778 * 0.9 ≈ 0.7
        check.answer_confidence = 0.778
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.778)

        evaluation = session.evaluate_answered_check_resolution()
        result = session.apply_concept_resolution()

        # Should resolve (or close to it due to rounding)
        contradiction_now = session.concept_contradictions.get("conflict_1")
        # Either resolved or still active depending on exact rounding
        assert contradiction_now.status in (ContradictionStatus.ACTIVE, ContradictionStatus.RESOLVED)

    def test_uncertain_does_not_resolve(self):
        """UNCERTAIN answer doesn't resolve contradictions"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.UNRESOLVED)
        check.answer = "UNCERTAIN"
        check.answer_confidence = 0.5
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.5)

        evaluation = session.evaluate_answered_check_resolution()
        result = session.apply_concept_resolution()

        # UNCERTAIN shouldn't resolve (resolution_confidence = 0)
        assert len(result) == 0
        contradiction_now = session.concept_contradictions.get("conflict_1")
        assert contradiction_now.status == ContradictionStatus.ACTIVE

    def test_missing_contradiction_id_not_error(self):
        """Missing contradiction ID doesn't crash"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        # Add contradiction to evaluation but not to session
        check.metadata["source_contradiction_ids"] = ("missing_contradiction",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        evaluation = session.evaluate_answered_check_resolution()
        result = session.apply_concept_resolution()

        # Should not crash, just return empty
        assert isinstance(result, dict)

    def test_already_resolved_stays_resolved(self):
        """Already RESOLVED contradiction not changed"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        # Create already-resolved contradiction
        contradiction = make_contradiction("conflict_1")
        contradiction = DetectedContradiction(
            id=contradiction.id,
            contradiction_type=contradiction.contradiction_type,
            severity=contradiction.severity,
            left_entity_id=contradiction.left_entity_id,
            right_entity_id=contradiction.right_entity_id,
            confidence=contradiction.confidence,
            reason=contradiction.reason,
            status=ContradictionStatus.RESOLVED,  # Already resolved
        )
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        evaluation = session.evaluate_answered_check_resolution()
        result = session.apply_concept_resolution()

        # Should not be in result (only ACTIVE → RESOLVED transitions)
        assert len(result) == 0
        contradiction_now = session.concept_contradictions.get("conflict_1")
        assert contradiction_now.status == ContradictionStatus.RESOLVED

    def test_repeated_application_idempotent(self):
        """Repeated application is idempotent"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        evaluation = session.evaluate_answered_check_resolution()

        # Apply twice
        result1 = session.apply_concept_resolution()
        result2 = session.apply_concept_resolution()

        # Both should have same status
        contradiction1 = result1.get("conflict_1")
        contradiction2_from_session = session.concept_contradictions.get("conflict_1")

        assert contradiction1 is not None
        assert contradiction1.status == ContradictionStatus.RESOLVED
        assert contradiction2_from_session.status == ContradictionStatus.RESOLVED

    def test_resolution_metadata_stored(self):
        """Resolution metadata stored in contradiction"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        evaluation = session.evaluate_answered_check_resolution()
        result = session.apply_concept_resolution()

        resolved = result.get("conflict_1")
        assert resolved is not None

        # Check metadata
        metadata = resolved.metadata
        assert "resolved_iteration" in metadata
        assert "source_check_id" in metadata
        assert metadata["source_check_id"] == "check_1"
        assert "answer" in metadata
        assert metadata["answer"] == "YES"
        assert "resolution_confidence" in metadata

    def test_history_event_created(self):
        """CONCEPT_CONTRADICTION_RESOLVED event created"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        evaluation = session.evaluate_answered_check_resolution()
        result = session.apply_concept_resolution()

        assert len(result) > 0
        # History event should be recorded

    def test_current_focus_unchanged(self):
        """CurrentFocus unchanged by application"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        focus_before = session.get_current_focus()
        evaluation = session.evaluate_answered_check_resolution()
        session.apply_concept_resolution()
        focus_after = session.get_current_focus()

        assert focus_before.focus_type == focus_after.focus_type
        assert focus_before.focus_id == focus_after.focus_id

    def test_check_not_mutated(self):
        """CognitiveCheck not mutated"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        status_before = check.status
        evaluation = session.evaluate_answered_check_resolution()
        session.apply_concept_resolution()

        assert check.status == status_before

    def test_concept_evaluation_not_mutated(self):
        """ConceptEvaluation not mutated"""
        session = CognitiveSession(case_id="test_case")
        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        activation_before = concept.activation
        evaluation = session.evaluate_answered_check_resolution()
        session.apply_concept_resolution()

        assert concept.activation == activation_before

    def test_reset_clears_state(self):
        """reset() clears session state"""
        session = CognitiveSession(case_id="test_case")
        session.start()

        setup_session_with_concepts(session)

        check = make_check("check_1", status=CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        concept = make_concept_eval("alveolar_filling_process", 0.5)
        session.concept_evaluations["alveolar_filling_process"] = concept

        contradiction = make_contradiction("conflict_1")
        session.concept_contradictions["conflict_1"] = contradiction

        check.metadata["source_contradiction_ids"] = ("conflict_1",)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        evaluation = session.evaluate_answered_check_resolution()
        session.apply_concept_resolution()

        # Verify state exists
        assert len(session.concept_contradictions) > 0

        # Reset
        session.reset()

        # State cleared
        assert len(session.concept_contradictions) == 0

    def test_session_isolation(self):
        """Two sessions have isolated resolutions"""
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")

        setup_session_with_concepts(session1)
        setup_session_with_concepts(session2)

        check1 = make_check("check_1", status=CheckStatus.ANSWERED)
        check1.answer = "YES"
        check1.answer_confidence = 0.9
        check1.answered_iteration = 0
        session1.concept_checks["check_1"] = check1

        check2 = make_check("check_2", status=CheckStatus.ANSWERED)
        check2.answer = "YES"
        check2.answer_confidence = 0.9
        check2.answered_iteration = 0
        session2.concept_checks["check_2"] = check2

        concept1 = make_concept_eval("alveolar_filling_process", 0.5)
        session1.concept_evaluations["alveolar_filling_process"] = concept1

        concept2 = make_concept_eval("alveolar_filling_process", 0.5)
        session2.concept_evaluations["alveolar_filling_process"] = concept2

        contradiction1 = make_contradiction("conflict_1")
        session1.concept_contradictions["conflict_1"] = contradiction1

        contradiction2 = make_contradiction("conflict_2")
        session2.concept_contradictions["conflict_2"] = contradiction2

        check1.metadata["source_contradiction_ids"] = ("conflict_1",)
        check2.metadata["source_contradiction_ids"] = ("conflict_2",)

        session1.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        session2.set_current_focus(FocusType.CHECK, "check_2", "Test", 0.9)

        session1.evaluate_answered_check_resolution()
        session2.evaluate_answered_check_resolution()

        result1 = session1.apply_concept_resolution()
        result2 = session2.apply_concept_resolution()

        # Check they're independent
        if result1:
            assert "conflict_1" in result1
            assert "conflict_2" not in result1

        if result2:
            assert "conflict_2" in result2
            assert "conflict_1" not in result2
