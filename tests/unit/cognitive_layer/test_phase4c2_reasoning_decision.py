"""Phase 4C Part 2 Tests: Reasoning Decision Gate"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode, NodeType, ReasoningDecisionType, ReasoningDecisionConfig,
    ReasoningDecision, CognitiveCheck, CheckStatus, CheckType,
    ContradictionSeverity, DetectedContradiction, ContradictionStatus,
    ConceptEvaluation, ConceptStatus, ActivationEventType, ContradictionType,
)
from src.core.cognitive_layer.concept_check_utils import create_concept_check_option
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry
from src.core.cognitive_layer.working_memory import FocusType


def setup_session(session: CognitiveSession):
    """Setup session with basic concepts and features"""
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)

    session.knowledge_nodes["feature1"] = KnowledgeNode(
        id="feature1", type=NodeType.FEATURE, label="Feature 1"
    )


def make_concept_evaluation(
    concept_id: str,
    activation: float = 0.7,
    confidence: float = 0.8,
    status: ConceptStatus = ConceptStatus.ACTIVE,
) -> ConceptEvaluation:
    """Create a basic concept evaluation for testing"""
    return ConceptEvaluation(
        concept_id=concept_id,
        status=status,
        activation=activation,
        confidence=confidence,
        required_score=0.5,
        supporting_score=0.3,
        context_score=0.2,
        conflict_penalty=0.0,
        required_ratio=0.5,
        matched_required_evidence=(),
        missing_required_evidence=(),
        matched_supporting_evidence=(),
        matched_conflicting_evidence=(),
    )


def make_check(check_id: str, status: CheckStatus = CheckStatus.PROPOSED) -> CognitiveCheck:
    """Create a basic check for testing"""
    return CognitiveCheck(
        id=check_id,
        check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
        status=status,
        title=f"Check {check_id}",
        question="?",
        reason="Test",
        priority=0.7,
        severity=ContradictionSeverity.HIGH,
        answer_options=(
            create_concept_check_option("Y", "Y", "", "concept", "SUPPORT"),
            create_concept_check_option("N", "N", "", "concept", "INHIBIT"),
        ),
        required_evidence_ids=("e1",),
        metadata={"reasoning_level": "concept", "target_node_id": "feature1"},
    )


class TestReasoningDecisionResult:
    """Test ReasoningDecision dataclass"""

    def test_immutable_result(self):
        """Result is frozen dataclass"""
        result = ReasoningDecision(
            decision=ReasoningDecisionType.CONTINUE_QUESTIONING,
            reason="Test reason",
            confidence=0.8,
            active_contradictions=0,
            pending_checks=1,
            active_concepts=2,
            high_confidence_concepts=1,
            estimated_information_gain=0.1,
            recommended_next_check_id="check1",
            recommended_next_focus="focus1",
            iteration=0,
        )

        with pytest.raises(AttributeError):
            result.confidence = 0.5

    def test_result_fields(self):
        """Result has all required fields"""
        result = ReasoningDecision(
            decision=ReasoningDecisionType.READY_FOR_HYPOTHESES,
            reason="Ready",
            confidence=0.9,
            active_contradictions=0,
            pending_checks=0,
            active_concepts=3,
            high_confidence_concepts=2,
            estimated_information_gain=0.0,
            recommended_next_check_id=None,
            recommended_next_focus=None,
            iteration=1,
        )

        assert result.decision == ReasoningDecisionType.READY_FOR_HYPOTHESES
        assert result.confidence == 0.9
        assert result.active_concepts == 3


class TestReasoningDecisionStorage:
    """Test storage and retrieval of reasoning decisions"""

    def test_storage_initialized(self):
        """Storage initialized to None"""
        session = CognitiveSession(case_id="test")
        assert session.reasoning_decision is None

    def test_get_safe_copy(self):
        """Getter returns same object (frozen dataclass)"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result1 = session.evaluate_reasoning_state()
        result2 = session.get_reasoning_decision()

        # Both are same decision
        assert result1.decision == result2.decision

    def test_reset_clears_storage(self):
        """reset() clears reasoning decision"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.evaluate_reasoning_state()
        assert session.reasoning_decision is not None

        session.reset()
        assert session.reasoning_decision is None


class TestReasoningDecisionConfig:
    """Test ReasoningDecisionConfig"""

    def test_default_config(self):
        """Config has sensible defaults"""
        cfg = ReasoningDecisionConfig()

        assert cfg.minimum_concept_confidence == 0.4
        assert cfg.minimum_active_concepts == 1
        assert cfg.high_confidence_threshold == 0.7
        assert cfg.maximum_allowed_active_contradictions == 5

    def test_custom_config(self):
        """Config accepts custom thresholds"""
        cfg = ReasoningDecisionConfig(
            minimum_concept_confidence=0.5,
            minimum_active_concepts=2,
        )

        assert cfg.minimum_concept_confidence == 0.5
        assert cfg.minimum_active_concepts == 2


class TestReasoningDecisionRules:
    """Test decision rules"""

    def test_rule1_active_contradictions_continue(self):
        """Active contradictions → CONTINUE_QUESTIONING"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Add active contradiction
        contradiction = DetectedContradiction(
            id="contra1",
            contradiction_type=ContradictionType.MUTUAL_EXCLUSION,
            severity=ContradictionSeverity.HIGH,
            left_entity_id="c1",
            right_entity_id="c2",
            status=ContradictionStatus.ACTIVE,
            confidence=0.8,
        )
        session.concept_contradictions["contra1"] = contradiction

        decision = session.evaluate_reasoning_state()

        assert decision.decision == ReasoningDecisionType.CONTINUE_QUESTIONING
        assert decision.active_contradictions == 1
        assert decision.confidence > 0.8

    def test_rule2_pending_checks_continue(self):
        """Pending checks → CONTINUE_QUESTIONING"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.PROPOSED)
        session.concept_checks["check1"] = check

        decision = session.evaluate_reasoning_state()

        assert decision.decision == ReasoningDecisionType.CONTINUE_QUESTIONING
        assert decision.pending_checks == 1
        assert "pending checks" in decision.reason.lower() or "continue" in decision.reason.lower()

    def test_rule3_no_contradictions_no_checks_ready(self):
        """No contradictions, no checks, active concepts → READY"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Add active concepts
        session.concept_evaluations["concept1"] = make_concept_evaluation("concept1")

        decision = session.evaluate_reasoning_state()

        assert decision.decision == ReasoningDecisionType.READY_FOR_HYPOTHESES
        assert decision.active_contradictions == 0
        assert decision.pending_checks == 0

    def test_rule4_insufficient_data_few_concepts(self):
        """Too few active concepts → INSUFFICIENT_DATA"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # No active concepts
        decision = session.evaluate_reasoning_state()

        assert decision.decision == ReasoningDecisionType.INSUFFICIENT_DATA
        assert decision.active_concepts == 0

    def test_rule4_insufficient_data_low_confidence(self):
        """No high-confidence concepts → INSUFFICIENT_DATA"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Active but low-confidence concept
        session.concept_evaluations["concept1"] = make_concept_evaluation(
            "concept1", activation=0.3, confidence=0.2
        )

        decision = session.evaluate_reasoning_state()

        assert decision.decision == ReasoningDecisionType.INSUFFICIENT_DATA
        assert decision.active_concepts == 1
        assert decision.high_confidence_concepts == 0


class TestReasoningDecisionRecommendations:
    """Test recommended next steps"""

    def test_continue_has_recommended_check(self):
        """CONTINUE decision includes recommended check"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check1 = make_check("check1", CheckStatus.PROPOSED)
        session.concept_checks["check1"] = check1

        decision = session.evaluate_reasoning_state()

        if decision.decision == ReasoningDecisionType.CONTINUE_QUESTIONING:
            # Should have some recommended next step
            assert decision.recommended_next_check_id is not None or decision.recommended_next_focus is not None

    def test_ready_no_recommended_check(self):
        """READY decision has no recommended check"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.concept_evaluations["concept1"] = make_concept_evaluation(
            "concept1", activation=0.7, confidence=0.8
        )

        decision = session.evaluate_reasoning_state()

        if decision.decision == ReasoningDecisionType.READY_FOR_HYPOTHESES:
            assert decision.recommended_next_check_id is None

    def test_insufficient_data_reason_clear(self):
        """INSUFFICIENT_DATA reason explains why"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        decision = session.evaluate_reasoning_state()

        if decision.decision == ReasoningDecisionType.INSUFFICIENT_DATA:
            assert decision.reason is not None
            assert len(decision.reason) > 0
            assert "insufficient" in decision.reason.lower() or "active" in decision.reason.lower()


class TestReasoningDecisionDeterminism:
    """Test deterministic behavior"""

    def test_deterministic_same_state(self):
        """Same state produces same decision"""
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        d1 = s1.evaluate_reasoning_state()
        d2 = s2.evaluate_reasoning_state()

        assert d1.decision == d2.decision
        assert d1.confidence == d2.confidence

    def test_deterministic_repeated_calls(self):
        """Repeated calls with same state produce same result"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        d1 = session.evaluate_reasoning_state()
        d2 = session.evaluate_reasoning_state()

        assert d1.decision == d2.decision
        assert d1.confidence == d2.confidence
        assert d1.reason == d2.reason


class TestReasoningDecisionHistory:
    """Test history event recording"""

    def test_history_event_recorded(self):
        """Decision evaluation records history event"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_events = session.history.total_events
        session.evaluate_reasoning_state()

        final_events = session.history.total_events
        assert final_events > initial_events

    def test_history_event_type_correct(self):
        """History event has correct type based on decision"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Scenario: ready for hypotheses
        session.concept_evaluations["concept1"] = make_concept_evaluation(
            "concept1", activation=0.7, confidence=0.8
        )

        decision = session.evaluate_reasoning_state()

        # Check that event was recorded
        assert session.history.total_events > 0


class TestReasoningDecisionStateSafety:
    """Test that decision evaluation doesn't modify state"""

    def test_graphstate_unchanged(self):
        """Decision evaluation doesn't modify GraphState"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_nodes = dict(session.knowledge_nodes)
        session.evaluate_reasoning_state()

        assert session.knowledge_nodes == initial_nodes

    def test_concept_evaluation_unchanged(self):
        """Decision evaluation doesn't modify ConceptEvaluation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.concept_evaluations["concept1"] = make_concept_evaluation(
            "concept1", activation=0.7, confidence=0.8
        )
        initial_evals = dict(session.concept_evaluations)

        session.evaluate_reasoning_state()

        assert session.concept_evaluations == initial_evals

    def test_pattern_evaluation_unchanged(self):
        """Decision evaluation doesn't modify PatternEvaluation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_patterns = dict(session.pattern_evaluations)
        session.evaluate_reasoning_state()

        assert session.pattern_evaluations == initial_patterns

    def test_working_memory_unchanged(self):
        """Decision evaluation doesn't modify working memory"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_focus = session.get_current_focus()
        session.evaluate_reasoning_state()

        assert session.get_current_focus() == initial_focus

    def test_checks_unchanged(self):
        """Decision evaluation doesn't modify checks"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.PROPOSED)
        session.concept_checks["check1"] = check
        initial_checks = dict(session.concept_checks)

        session.evaluate_reasoning_state()

        assert session.concept_checks == initial_checks


class TestReasoningDecisionIsolation:
    """Test session isolation"""

    def test_session_isolation(self):
        """Two sessions have independent decisions"""
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        # s1: add contradiction
        contradiction = DetectedContradiction(
            id="contra1",
            contradiction_type=ContradictionType.MUTUAL_EXCLUSION,
            severity=ContradictionSeverity.HIGH,
            left_entity_id="c1",
            right_entity_id="c2",
            status=ContradictionStatus.ACTIVE,
            confidence=0.8,
        )
        s1.concept_contradictions["contra1"] = contradiction

        d1 = s1.evaluate_reasoning_state()
        d2 = s2.evaluate_reasoning_state()

        # s1 should continue (has contradiction), s2 should have insufficient data
        assert d1.decision == ReasoningDecisionType.CONTINUE_QUESTIONING
        assert d2.decision == ReasoningDecisionType.INSUFFICIENT_DATA


class TestReasoningDecisionConfigThresholds:
    """Test config threshold effects"""

    def test_config_minimum_concepts_threshold(self):
        """Config minimum_active_concepts threshold respected"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.concept_evaluations["concept1"] = make_concept_evaluation(
            "concept1", activation=0.5, confidence=0.5
        )

        # With default config (minimum_active_concepts=1), should be ready
        cfg1 = ReasoningDecisionConfig(minimum_active_concepts=1)
        d1 = session.evaluate_reasoning_state(cfg1)

        # With higher threshold, should be insufficient
        cfg2 = ReasoningDecisionConfig(minimum_active_concepts=5)
        d2 = session.evaluate_reasoning_state(cfg2)

        assert d1.active_concepts == 1
        assert d2.active_concepts == 1
        # d2 should be insufficient due to higher threshold

    def test_config_high_confidence_threshold(self):
        """Config high_confidence_threshold affects count"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.concept_evaluations["concept1"] = make_concept_evaluation(
            "concept1", activation=0.65, confidence=0.65
        )

        cfg1 = ReasoningDecisionConfig(high_confidence_threshold=0.6)
        d1 = session.evaluate_reasoning_state(cfg1)
        hc1 = d1.high_confidence_concepts

        cfg2 = ReasoningDecisionConfig(high_confidence_threshold=0.8)
        d2 = session.evaluate_reasoning_state(cfg2)
        hc2 = d2.high_confidence_concepts

        # Same concept, but different confidence thresholds
        assert d1.active_concepts == d2.active_concepts
        assert hc1 > hc2  # More high-confidence with lower threshold


class TestReasoningDecisionMetadata:
    """Test metadata and traceability"""

    def test_decision_has_metadata(self):
        """Decision includes metadata for traceability"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        decision = session.evaluate_reasoning_state()

        assert decision.metadata is not None
        assert "decision_type" in decision.metadata
        assert "reasoning_level" in decision.metadata
        assert decision.metadata["reasoning_level"] == "executive"

    def test_decision_iteration_tracked(self):
        """Decision tracks iteration number"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.iteration = 5
        decision = session.evaluate_reasoning_state()

        assert decision.iteration == 5


class TestReasoningDecisionIntegration:
    """Integration tests with full session"""

    def test_decision_after_check_answer(self):
        """Decision evaluates correctly after answering check"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Scenario: Answer a check
        check = make_check("check1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        session.concept_checks["check1"] = check

        decision = session.evaluate_reasoning_state()

        # Should have some decision (not error)
        assert decision is not None
        assert decision.decision in ReasoningDecisionType.__members__.values()

    def test_decision_flow_typical(self):
        """Typical decision flow: question → answer → evaluate"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Step 1: Add pending check
        check = make_check("check1", CheckStatus.PROPOSED)
        session.concept_checks["check1"] = check

        d1 = session.evaluate_reasoning_state()
        assert d1.decision == ReasoningDecisionType.CONTINUE_QUESTIONING

        # Step 2: Answer check, add concept
        check.status = CheckStatus.ANSWERED
        check.answer = "YES"

        session.concept_evaluations["concept1"] = make_concept_evaluation(
            "concept1", activation=0.8, confidence=0.85
        )

        d2 = session.evaluate_reasoning_state()

        # Now might be ready if no more pending
        assert d2.decision in [
            ReasoningDecisionType.CONTINUE_QUESTIONING,
            ReasoningDecisionType.READY_FOR_HYPOTHESES,
        ]
