"""Phase 3D Part 2 Tests: Finalize Answered Concept Check"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer.working_memory import FocusType
from src.core.cognitive_layer import (
    CognitiveCheck,CheckType,CheckStatus,ContradictionSeverity,
    ContradictionType,ContradictionStatus,ConceptStatus,ConceptEvaluation,
    DetectedContradiction,
)
from src.core.cognitive_layer.concept_check_utils import create_concept_check_option
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


def make_check(check_id: str, status: CheckStatus = CheckStatus.ANSWERED) -> CognitiveCheck:
    return CognitiveCheck(
        id=check_id, check_type=CheckType.REVIEW_REQUIRED_EVIDENCE, status=status,
        title=f"Check {check_id}", question="?", reason="Testing",
        priority=0.7, severity=ContradictionSeverity.HIGH,
        answer_options=(
            create_concept_check_option("YES","Y","","alveolar_filling_process","SUPPORT"),
            create_concept_check_option("NO","N","","alveolar_filling_process","INHIBIT"),
        ),
        required_evidence_ids=("evidence",),
        metadata={"reasoning_level":"concept","affected_concept_ids":("alveolar_filling_process",)},
    )


def make_contradiction(contradiction_id: str, status: ContradictionStatus = ContradictionStatus.ACTIVE) -> DetectedContradiction:
    return DetectedContradiction(
        id=contradiction_id, contradiction_type=ContradictionType.CONCEPT_CONFLICT,
        severity=ContradictionSeverity.HIGH, left_entity_id="alveolar_filling_process",
        right_entity_id="other", confidence=0.7, reason="Test", status=status,
    )


def setup_session(session: CognitiveSession):
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)


class TestFinalizeAnsweredCheck:
    """Test finalizing answered checks"""

    def test_no_selected_check_returns_none(self):
        session = CognitiveSession(case_id="test")
        assert session.finalize_answered_concept_check() is None

    def test_answered_all_resolved_becomes_resolved(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check_1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        check.metadata["source_contradiction_ids"] = ("conflict_1",)
        session.concept_checks["check_1"] = check

        contradiction = make_contradiction("conflict_1", ContradictionStatus.RESOLVED)
        session.concept_contradictions["conflict_1"] = contradiction

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        result = session.finalize_answered_concept_check()

        assert result is not None
        assert result.status == CheckStatus.RESOLVED
        assert result.metadata.get("finalized") is True

    def test_answered_one_contradiction_active_stays_answered(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check_1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        check.metadata["source_contradiction_ids"] = ("conflict_1", "conflict_2")
        session.concept_checks["check_1"] = check

        session.concept_contradictions["conflict_1"] = make_contradiction("conflict_1", ContradictionStatus.RESOLVED)
        session.concept_contradictions["conflict_2"] = make_contradiction("conflict_2", ContradictionStatus.ACTIVE)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        result = session.finalize_answered_concept_check()

        assert result is not None
        assert result.status == CheckStatus.ANSWERED  # Stays ANSWERED

    def test_unresolved_stays_unresolved(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check_1", CheckStatus.UNRESOLVED)
        check.answer = "UNCERTAIN"
        check.answered_iteration = 0
        session.concept_checks["check_1"] = check

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.5)
        result = session.finalize_answered_concept_check()

        assert result is not None
        assert result.status == CheckStatus.UNRESOLVED  # Unchanged

    def test_no_source_contradictions_not_finalized(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check_1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answered_iteration = 0
        check.metadata["source_contradiction_ids"] = ()
        session.concept_checks["check_1"] = check

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        result = session.finalize_answered_concept_check()

        assert result is not None
        assert result.status == CheckStatus.ANSWERED  # Stays ANSWERED

    def test_proposed_raises_error(self):
        session = CognitiveSession(case_id="test")
        check = make_check("check_1", CheckStatus.PROPOSED)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        with pytest.raises(ValueError):
            session.finalize_answered_concept_check()

    def test_pending_raises_error(self):
        session = CognitiveSession(case_id="test")
        check = make_check("check_1", CheckStatus.PENDING)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        with pytest.raises(ValueError):
            session.finalize_answered_concept_check()

    def test_invalidated_unchanged(self):
        session = CognitiveSession(case_id="test")
        check = make_check("check_1", CheckStatus.INVALIDATED)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result = session.finalize_answered_concept_check()
        assert result.status == CheckStatus.INVALIDATED

    def test_skipped_unchanged(self):
        session = CognitiveSession(case_id="test")
        check = make_check("check_1", CheckStatus.SKIPPED)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result = session.finalize_answered_concept_check()
        assert result.status == CheckStatus.SKIPPED

    def test_already_resolved_idempotent(self):
        session = CognitiveSession(case_id="test")
        check = make_check("check_1", CheckStatus.RESOLVED)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result = session.finalize_answered_concept_check()
        assert result.status == CheckStatus.RESOLVED

    def test_finalization_metadata_stored(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check_1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        check.metadata["source_contradiction_ids"] = ("conflict_1",)
        session.concept_checks["check_1"] = check

        session.concept_contradictions["conflict_1"] = make_contradiction("conflict_1", ContradictionStatus.RESOLVED)
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        result = session.finalize_answered_concept_check()

        assert result.metadata.get("finalized") is True
        assert "finalized_iteration" in result.metadata
        assert result.metadata.get("source_check_id") is None
        assert "resolved_contradiction_ids" in result.metadata

    def test_history_event_created(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check_1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.answered_iteration = 0
        check.metadata["source_contradiction_ids"] = ("conflict_1",)
        session.concept_checks["check_1"] = check

        session.concept_contradictions["conflict_1"] = make_contradiction("conflict_1", ContradictionStatus.RESOLVED)
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        result = session.finalize_answered_concept_check()

        assert result.status == CheckStatus.RESOLVED

    def test_current_focus_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check_1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        check.metadata["source_contradiction_ids"] = ("conflict_1",)
        session.concept_checks["check_1"] = check
        session.concept_contradictions["conflict_1"] = make_contradiction("conflict_1", ContradictionStatus.RESOLVED)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        focus_before = session.get_current_focus()
        session.finalize_answered_concept_check()
        focus_after = session.get_current_focus()

        assert focus_before.focus_type == focus_after.focus_type
        assert focus_before.focus_id == focus_after.focus_id

    def test_other_checks_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check1 = make_check("check_1", CheckStatus.ANSWERED)
        check1.answer = "YES"
        check1.metadata["source_contradiction_ids"] = ("conflict_1",)

        check2 = make_check("check_2", CheckStatus.PROPOSED)

        session.concept_checks["check_1"] = check1
        session.concept_checks["check_2"] = check2
        session.concept_contradictions["conflict_1"] = make_contradiction("conflict_1", ContradictionStatus.RESOLVED)

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        session.finalize_answered_concept_check()

        assert session.concept_checks["check_2"].status == CheckStatus.PROPOSED

    def test_contradictions_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check_1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.metadata["source_contradiction_ids"] = ("conflict_1",)
        session.concept_checks["check_1"] = check

        contradiction = make_contradiction("conflict_1", ContradictionStatus.RESOLVED)
        session.concept_contradictions["conflict_1"] = contradiction

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        session.finalize_answered_concept_check()

        assert session.concept_contradictions["conflict_1"].status == ContradictionStatus.RESOLVED

    def test_session_isolation(self):
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")
        setup_session(session1)
        setup_session(session2)

        check1 = make_check("check_1", CheckStatus.ANSWERED)
        check1.answer = "YES"
        check1.metadata["source_contradiction_ids"] = ("conflict_1",)
        session1.concept_checks["check_1"] = check1
        session1.concept_contradictions["conflict_1"] = make_contradiction("conflict_1", ContradictionStatus.RESOLVED)

        check2 = make_check("check_2", CheckStatus.ANSWERED)
        check2.answer = "NO"
        check2.metadata["source_contradiction_ids"] = ("conflict_2",)
        session2.concept_checks["check_2"] = check2
        session2.concept_contradictions["conflict_2"] = make_contradiction("conflict_2", ContradictionStatus.ACTIVE)

        session1.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        session2.set_current_focus(FocusType.CHECK, "check_2", "Test", 0.8)

        result1 = session1.finalize_answered_concept_check()
        result2 = session2.finalize_answered_concept_check()

        assert result1.status == CheckStatus.RESOLVED
        assert result2.status == CheckStatus.ANSWERED
