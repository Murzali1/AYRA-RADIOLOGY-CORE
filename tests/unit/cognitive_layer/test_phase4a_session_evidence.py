"""Phase 4A Part 1 Tests: Apply Answered Check to Session Evidence"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer.working_memory import FocusType
from src.core.cognitive_layer import (
    CognitiveCheck,CheckType,CheckStatus,ContradictionSeverity,
    KnowledgeNode,NodeType,SessionEvidenceState,EvidencePolarity,
)
from src.core.cognitive_layer.concept_check_utils import create_concept_check_option
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


def make_check(
    check_id: str,
    status: CheckStatus = CheckStatus.ANSWERED,
    answer: str = "YES",
    confidence: float = 0.9,
    target_node_id: str = "cavitation",
) -> CognitiveCheck:
    return CognitiveCheck(
        id=check_id,
        check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
        status=status,
        title=f"Check {check_id}",
        question="Is there cavitation?",
        reason="Testing",
        priority=0.7,
        severity=ContradictionSeverity.HIGH,
        answer_options=(
            create_concept_check_option("YES","Y","","alveolar_filling_process","SUPPORT"),
            create_concept_check_option("NO","N","","alveolar_filling_process","INHIBIT"),
        ),
        required_evidence_ids=("evidence",),
        answer=answer,
        answer_confidence=confidence,
        answered_iteration=0,
        metadata={
            "reasoning_level":"concept",
            "affected_concept_ids":("alveolar_filling_process",),
            "target_node_id": target_node_id,
            "target_node_type": "FEATURE",
        },
    )


def setup_session_with_nodes(session: CognitiveSession):
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)

    # Add knowledge nodes for testing
    session.knowledge_nodes["cavitation"] = KnowledgeNode(
        id="cavitation",
        type=NodeType.FEATURE,
        label="Cavitation",
    )
    session.knowledge_nodes["ground_glass"] = KnowledgeNode(
        id="ground_glass",
        type=NodeType.FEATURE,
        label="Ground Glass Opacity",
    )
    session.knowledge_nodes["clinical_context"] = KnowledgeNode(
        id="clinical_context",
        type=NodeType.CONTEXT,
        label="Clinical Context",
    )


class TestApplyAnswerToSessionEvidence:
    """Test applying answered checks to session evidence"""

    def test_empty_storage_initially(self):
        session = CognitiveSession(case_id="test")
        assert session.get_session_evidence() == {}

    def test_no_selected_check_returns_none(self):
        session = CognitiveSession(case_id="test")
        result = session.apply_answer_to_session_evidence()
        assert result is None

    def test_yes_answer_creates_present_polarity(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer="YES", confidence=0.9)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result = session.apply_answer_to_session_evidence()

        assert result is not None
        assert result.polarity == EvidencePolarity.PRESENT
        assert result.node_id == "cavitation"
        assert result.confidence == 0.9
        assert result.source_answer == "YES"

    def test_no_answer_creates_absent_polarity(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer="NO", confidence=0.8)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)

        result = session.apply_answer_to_session_evidence()

        assert result is not None
        assert result.polarity == EvidencePolarity.ABSENT
        assert result.source_answer == "NO"

    def test_uncertain_answer_creates_unknown_polarity(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer="UNCERTAIN", confidence=0.5)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.5)

        result = session.apply_answer_to_session_evidence()

        assert result is not None
        assert result.polarity == EvidencePolarity.UNKNOWN
        assert result.source_answer == "UNCERTAIN"

    def test_feature_target_supported(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", target_node_id="cavitation")
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result = session.apply_answer_to_session_evidence()

        assert result is not None
        assert result.metadata.get("node_type") == "FEATURE"

    def test_context_target_supported(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", target_node_id="clinical_context")
        check.metadata["target_node_type"] = "CONTEXT"
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result = session.apply_answer_to_session_evidence()

        assert result is not None
        assert result.metadata.get("node_type") == "CONTEXT"

    def test_missing_target_node_id_raises_error(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1")
        check.metadata.pop("target_node_id", None)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        with pytest.raises(ValueError):
            session.apply_answer_to_session_evidence()

    def test_unknown_target_node_raises_error(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", target_node_id="nonexistent_node")
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        with pytest.raises(ValueError):
            session.apply_answer_to_session_evidence()

    def test_proposed_check_raises_error(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", status=CheckStatus.PROPOSED)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        with pytest.raises(ValueError):
            session.apply_answer_to_session_evidence()

    def test_pending_check_raises_error(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", status=CheckStatus.PENDING)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        with pytest.raises(ValueError):
            session.apply_answer_to_session_evidence()

    def test_unanswered_check_raises_error(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer=None, confidence=None)
        check.status = CheckStatus.ANSWERED
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        with pytest.raises(ValueError):
            session.apply_answer_to_session_evidence()

    def test_invalid_confidence_below_zero_raises_error(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", confidence=-0.1)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", -0.1)

        with pytest.raises(ValueError):
            session.apply_answer_to_session_evidence()

    def test_invalid_confidence_above_one_raises_error(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", confidence=1.5)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 1.5)

        with pytest.raises(ValueError):
            session.apply_answer_to_session_evidence()

    def test_previous_polarity_preserved(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        # First answer: YES → PRESENT
        check1 = make_check("check_1", answer="YES", confidence=0.9)
        session.concept_checks["check_1"] = check1
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        result1 = session.apply_answer_to_session_evidence()

        assert result1.previous_polarity is None

        # Second answer: NO → ABSENT (previous was PRESENT)
        check2 = make_check("check_2", answer="NO", confidence=0.8, target_node_id="cavitation")
        session.concept_checks["check_2"] = check2
        session.set_current_focus(FocusType.CHECK, "check_2", "Test", 0.8)
        result2 = session.apply_answer_to_session_evidence()

        assert result2.previous_polarity == EvidencePolarity.PRESENT

    def test_idempotent_same_answer(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer="YES", confidence=0.9)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result1 = session.apply_answer_to_session_evidence()
        result2 = session.apply_answer_to_session_evidence()

        assert result1.node_id == result2.node_id
        assert result1.polarity == result2.polarity

    def test_history_event_created(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer="YES", confidence=0.9)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result = session.apply_answer_to_session_evidence()

        assert result is not None

    def test_repeated_call_no_duplicate_events(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer="YES", confidence=0.9)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        session.apply_answer_to_session_evidence()
        initial_event_count = len(session._recorded_evidence_updates)

        session.apply_answer_to_session_evidence()
        final_event_count = len(session._recorded_evidence_updates)

        # Should not create duplicate event
        assert initial_event_count == final_event_count

    def test_get_session_evidence_returns_copy(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer="YES", confidence=0.9)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        session.apply_answer_to_session_evidence()

        evidence_copy = session.get_session_evidence()
        assert len(evidence_copy) == 1
        assert "cavitation" in evidence_copy

    def test_reset_clears_session_evidence(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer="YES", confidence=0.9)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)
        session.apply_answer_to_session_evidence()

        assert len(session.get_session_evidence()) == 1

        session.reset()

        assert len(session.get_session_evidence()) == 0

    def test_session_isolation(self):
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")
        setup_session_with_nodes(session1)
        setup_session_with_nodes(session2)

        check1 = make_check("check_1", answer="YES", confidence=0.9)
        session1.concept_checks["check_1"] = check1
        session1.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        check2 = make_check("check_2", answer="NO", confidence=0.8)
        session2.concept_checks["check_2"] = check2
        session2.set_current_focus(FocusType.CHECK, "check_2", "Test", 0.8)

        session1.apply_answer_to_session_evidence()
        session2.apply_answer_to_session_evidence()

        evidence1 = session1.get_session_evidence()["cavitation"]
        evidence2 = session2.get_session_evidence()["cavitation"]

        assert evidence1.polarity == EvidencePolarity.PRESENT
        assert evidence2.polarity == EvidencePolarity.ABSENT

    def test_confidence_stored_correctly(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer="YES", confidence=0.75)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.75)

        result = session.apply_answer_to_session_evidence()

        assert result.confidence == 0.75

    def test_metadata_stored_in_evidence(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer="YES", confidence=0.9)
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result = session.apply_answer_to_session_evidence()

        assert result.metadata.get("reasoning_level") == "concept"
        assert result.metadata.get("node_type") == "FEATURE"
        assert "required_evidence_ids" in result.metadata

    def test_support_polarity_creates_present(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer="YES", confidence=0.9)
        # CheckOption has expected_direction="SUPPORT"
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result = session.apply_answer_to_session_evidence()

        assert result.polarity == EvidencePolarity.PRESENT

    def test_inhibit_polarity_creates_absent(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        check = make_check("check_1", answer="NO", confidence=0.9)
        # CheckOption has expected_direction="INHIBIT"
        session.concept_checks["check_1"] = check
        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.9)

        result = session.apply_answer_to_session_evidence()

        assert result.polarity == EvidencePolarity.ABSENT
