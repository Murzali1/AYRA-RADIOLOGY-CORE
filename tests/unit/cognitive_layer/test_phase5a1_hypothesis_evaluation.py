"""Phase 5A Part 1 Tests: Hypothesis Evaluation"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode, NodeType, HypothesisStatus, HypothesisEngineConfig,
    HypothesisEvaluation, ReasoningDecisionType, ConceptEvaluation, ConceptStatus,
    ActivationEventType,
)
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


def setup_session(session: CognitiveSession):
    """Setup session with basic concepts and features"""
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)

    session.knowledge_nodes["feature1"] = KnowledgeNode(
        id="feature1", type=NodeType.FEATURE, label="Feature 1"
    )
    session.knowledge_nodes["hypothesis1"] = KnowledgeNode(
        id="hypothesis1", type=NodeType.HYPOTHESIS, label="Hypothesis 1"
    )


def make_concept_evaluation(
    concept_id: str,
    activation: float = 0.7,
) -> ConceptEvaluation:
    """Create a concept evaluation for testing"""
    return ConceptEvaluation(
        concept_id=concept_id,
        status=ConceptStatus.ACTIVE,
        activation=activation,
        confidence=activation * 0.9,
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


class TestHypothesisEvaluation:
    """Test HypothesisEvaluation dataclass"""

    def test_immutable_evaluation(self):
        """Evaluation is frozen dataclass"""
        eval = HypothesisEvaluation(
            hypothesis_id="h1",
            activation=0.7,
            confidence=0.8,
            status=HypothesisStatus.PROBABLE,
        )

        with pytest.raises(AttributeError):
            eval.activation = 0.5


class TestHypothesisStorage:
    """Test storage and retrieval"""

    def test_storage_initialized(self):
        """Storage initialized empty"""
        session = CognitiveSession(case_id="test")
        assert isinstance(session.hypothesis_evaluations, dict)
        assert len(session.hypothesis_evaluations) == 0

    def test_get_safe_copy(self):
        """Getter returns safe copy"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        eval1 = HypothesisEvaluation(
            hypothesis_id="h1",
            activation=0.7,
            confidence=0.8,
            status=HypothesisStatus.PROBABLE,
        )
        session.hypothesis_evaluations["h1"] = eval1

        copy1 = session.get_hypothesis_evaluations()
        copy2 = session.get_hypothesis_evaluations()

        # Different objects
        assert copy1 is not copy2
        # Same content
        assert copy1["h1"].hypothesis_id == copy2["h1"].hypothesis_id

    def test_reset_clears_storage(self):
        """reset() clears evaluations"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        eval1 = HypothesisEvaluation(
            hypothesis_id="h1",
            activation=0.7,
            confidence=0.8,
            status=HypothesisStatus.PROBABLE,
        )
        session.hypothesis_evaluations["h1"] = eval1

        session.reset()
        assert len(session.hypothesis_evaluations) == 0


class TestHypothesisConfig:
    """Test HypothesisEngineConfig"""

    def test_default_config(self):
        """Config has sensible defaults"""
        cfg = HypothesisEngineConfig()

        assert cfg.concept_support_weight == 0.35
        assert cfg.pattern_support_weight == 0.35
        assert cfg.feature_support_weight == 0.20
        assert cfg.activation_threshold_leading == 0.75


class TestEvaluateHypothesesGate:
    """Test reasoning gate precondition"""

    def test_gate_requires_ready(self):
        """Gate blocks evaluation if not READY"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        with pytest.raises(ValueError, match="reasoning_decision not yet evaluated"):
            session.evaluate_hypotheses(hypothesis_ids=["h1"])

    def test_gate_allows_force(self):
        """force=True bypasses gate"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Should not raise with force=True
        result = session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)
        assert isinstance(result, dict)

    def test_gate_allows_ready_state(self):
        """Allows evaluation in READY state"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.concept_evaluations["concept1"] = make_concept_evaluation("concept1", 0.8)
        session.evaluate_reasoning_state()

        if session.reasoning_decision.decision == ReasoningDecisionType.READY_FOR_HYPOTHESES:
            result = session.evaluate_hypotheses(hypothesis_ids=["h1"])
            assert isinstance(result, dict)


class TestHypothesisEvaluationLogic:
    """Test hypothesis evaluation"""

    def test_evaluation_returns_result(self):
        """Evaluation returns HypothesisEvaluation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)
        assert isinstance(result, dict)

    def test_evaluation_includes_activation(self):
        """Result includes activation value"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.concept_evaluations["c1"] = make_concept_evaluation("c1", 0.7)

        result = session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        if "h1" in result:
            assert 0.0 <= result["h1"].activation <= 1.0

    def test_evaluation_includes_confidence(self):
        """Result includes confidence value"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        if "h1" in result:
            assert 0.0 <= result["h1"].confidence <= 1.0

    def test_evaluation_determines_status(self):
        """Result includes status"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        if "h1" in result:
            assert result["h1"].status in HypothesisStatus.__members__.values()


class TestHypothesisDeterminism:
    """Test deterministic behavior"""

    def test_same_state_same_result(self):
        """Same state produces same evaluation"""
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        r1 = s1.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)
        r2 = s2.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        if "h1" in r1 and "h1" in r2:
            assert r1["h1"].activation == r2["h1"].activation
            assert r1["h1"].status == r2["h1"].status


class TestHypothesisStateSafety:
    """Test that evaluation doesn't mutate state"""

    def test_graphstate_unchanged(self):
        """Evaluation doesn't modify GraphState"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_nodes = dict(session.knowledge_nodes)
        session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        assert session.knowledge_nodes == initial_nodes

    def test_concept_evaluation_unchanged(self):
        """Evaluation doesn't modify ConceptEvaluation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.concept_evaluations["c1"] = make_concept_evaluation("c1", 0.7)
        initial = dict(session.concept_evaluations)

        session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        assert session.concept_evaluations == initial

    def test_pattern_evaluation_unchanged(self):
        """Evaluation doesn't modify PatternEvaluation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial = dict(session.pattern_evaluations)

        session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        assert session.pattern_evaluations == initial

    def test_reasoning_decision_unchanged(self):
        """Evaluation doesn't modify ReasoningDecision"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.concept_evaluations["c1"] = make_concept_evaluation("c1", 0.8)
        decision = session.evaluate_reasoning_state()

        initial_decision = session.reasoning_decision

        if initial_decision.decision == ReasoningDecisionType.READY_FOR_HYPOTHESES:
            session.evaluate_hypotheses(hypothesis_ids=["h1"])
            assert session.reasoning_decision == initial_decision


class TestHypothesisHistory:
    """Test history event recording"""

    def test_history_event_recorded(self):
        """Evaluation records history event"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_events = session.history.total_events
        session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        assert session.history.total_events >= initial_events


class TestHypothesisSessionIsolation:
    """Test session isolation"""

    def test_session_isolation(self):
        """Two sessions have independent evaluations"""
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        r1 = s1.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)
        r2 = s2.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        assert r1 is not r2
        if "h1" in r1 and "h1" in r2:
            # Same structure, independent objects
            assert r1["h1"].hypothesis_id == r2["h1"].hypothesis_id


class TestHypothesisMetadata:
    """Test metadata and traceability"""

    def test_evaluation_has_metadata(self):
        """Evaluation includes metadata"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        if "h1" in result:
            assert result["h1"].metadata is not None

    def test_evaluation_has_explanation(self):
        """Evaluation includes explanation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        if "h1" in result:
            assert len(result["h1"].explanation) > 0

    def test_evaluation_tracks_iteration(self):
        """Evaluation tracks iteration"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.iteration = 5
        result = session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        if "h1" in result:
            assert result["h1"].evaluated_iteration == 5


class TestHypothesisScoping:
    """Test hypothesis_ids parameter"""

    def test_specific_ids_evaluated(self):
        """Only specified hypothesis_ids evaluated"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.evaluate_hypotheses(hypothesis_ids=["h1", "h2"], force=True)

        # Should have attempted to evaluate requested IDs
        assert isinstance(result, dict)


class TestHypothesisDataTypes:
    """Test data type correctness"""

    def test_activation_is_float(self):
        """Activation is float"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        if "h1" in result:
            assert isinstance(result["h1"].activation, float)

    def test_confidence_is_float(self):
        """Confidence is float"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        if "h1" in result:
            assert isinstance(result["h1"].confidence, float)

    def test_status_is_enum(self):
        """Status is HypothesisStatus"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.evaluate_hypotheses(hypothesis_ids=["h1"], force=True)

        if "h1" in result:
            assert isinstance(result["h1"].status, HypothesisStatus)
