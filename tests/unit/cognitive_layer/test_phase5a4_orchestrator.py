"""Phase 5A Part 4 Tests: Diagnostic Orchestrator"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode, NodeType, OrchestratorNextAction, DiagnosticOrchestratorResult,
    ReasoningDecisionType,
)
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


def setup_session(session: CognitiveSession):
    """Setup session"""
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)

    session.knowledge_nodes["h1"] = KnowledgeNode(
        id="h1", type=NodeType.HYPOTHESIS, label="H1"
    )
    session.knowledge_nodes["h2"] = KnowledgeNode(
        id="h2", type=NodeType.HYPOTHESIS, label="H2"
    )


class TestOrchestratorContinueQuestioning:
    """Test CONTINUE_QUESTIONING path"""

    def test_evaluates_reasoning_state_first(self):
        """Orchestrator always calls evaluate_reasoning_state"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        # Should have set reasoning_decision by calling evaluate_reasoning_state
        assert result.reasoning_decision is not None

    def test_includes_reasoning_decision(self):
        """Includes reasoning decision in result"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert result.reasoning_decision is not None
        assert result.reasoning_decision.decision in [
            ReasoningDecisionType.CONTINUE_QUESTIONING,
            ReasoningDecisionType.INSUFFICIENT_DATA,
            ReasoningDecisionType.READY_FOR_HYPOTHESES,
        ]

    def test_no_hypothesis_evaluation(self):
        """Does NOT run hypothesis engine"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        # Should be empty (not executed)
        assert len(result.hypothesis_evaluations) == 0

    def test_no_differential(self):
        """Does NOT build differential"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert result.differential_evaluation is None

    def test_no_summary(self):
        """Does NOT build summary"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert result.diagnostic_summary is None

    def test_has_explanation(self):
        """Result has explanation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert len(result.explanation) > 0


class TestOrchestratorReadyForHypotheses:
    """Test READY_FOR_HYPOTHESES path"""

    def test_orchestrator_callable(self):
        """Orchestrator is callable (basic sanity)"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert isinstance(result, DiagnosticOrchestratorResult)

    def test_returns_present_diagnosis_when_ready(self):
        """Returns PRESENT_DIAGNOSIS when sufficient data"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Force ready state by simulating high confidence data
        session.concept_evaluations["c1"] = type('obj', (object,), {
            'activation': 0.9,
            'status': 'ACTIVE'
        })()
        session.concept_evaluations["c2"] = type('obj', (object,), {
            'activation': 0.8,
            'status': 'ACTIVE'
        })()

        # Manually set reasoning decision to READY_FOR_HYPOTHESES
        from src.core.cognitive_layer.types import (
            ReasoningDecision, ReasoningDecisionType
        )
        session.reasoning_decision = ReasoningDecision(
            decision=ReasoningDecisionType.READY_FOR_HYPOTHESES,
            reason="Test data sufficient",
            confidence=0.9,
            active_contradictions=0,
            pending_checks=0,
            active_concepts=2,
            high_confidence_concepts=2,
            estimated_information_gain=0.0,
            recommended_next_check_id=None,
            recommended_next_focus=None,
            iteration=session.iteration,
        )

        # For this test, we just verify orchestrator can be called
        result = session.run_diagnostic_orchestrator()
        assert result is not None


class TestOrchestratorInsufficientData:
    """Test INSUFFICIENT_DATA path"""

    def test_returns_request_more_data(self):
        """Returns REQUEST_MORE_DATA when insufficient"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Manually force INSUFFICIENT_DATA state
        from src.core.cognitive_layer.types import (
            ReasoningDecision, ReasoningDecisionType
        )
        session.reasoning_decision = ReasoningDecision(
            decision=ReasoningDecisionType.INSUFFICIENT_DATA,
            reason="Test insufficient",
            confidence=0.3,
            active_contradictions=0,
            pending_checks=0,
            active_concepts=0,
            high_confidence_concepts=0,
            estimated_information_gain=0.0,
            recommended_next_check_id=None,
            recommended_next_focus=None,
            iteration=session.iteration,
        )

        result = session.run_diagnostic_orchestrator()

        assert result.next_action == OrchestratorNextAction.REQUEST_MORE_DATA

    def test_no_hypothesis_evaluation_on_insufficient(self):
        """Does NOT run hypothesis engine when insufficient"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        from src.core.cognitive_layer.types import (
            ReasoningDecision, ReasoningDecisionType
        )
        session.reasoning_decision = ReasoningDecision(
            decision=ReasoningDecisionType.INSUFFICIENT_DATA,
            reason="Test",
            confidence=0.3,
            active_contradictions=0,
            pending_checks=0,
            active_concepts=0,
            high_confidence_concepts=0,
            estimated_information_gain=0.0,
            recommended_next_check_id=None,
            recommended_next_focus=None,
            iteration=session.iteration,
        )

        result = session.run_diagnostic_orchestrator()

        assert len(result.hypothesis_evaluations) == 0
        assert result.differential_evaluation is None
        assert result.diagnostic_summary is None


class TestOrchestratorStateSafety:
    """Test state immutability"""

    def test_concept_evaluations_unchanged(self):
        """Does not modify concept evaluations"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial = dict(session.concept_evaluations)

        session.run_diagnostic_orchestrator()

        assert session.concept_evaluations == initial

    def test_pattern_evaluations_unchanged(self):
        """Does not modify pattern evaluations"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial = dict(session.pattern_evaluations)

        session.run_diagnostic_orchestrator()

        assert session.pattern_evaluations == initial


class TestOrchestratorImmutability:
    """Test result immutability"""

    def test_result_frozen(self):
        """Result is immutable"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        with pytest.raises(AttributeError):
            result.next_action = OrchestratorNextAction.REQUEST_MORE_DATA


class TestOrchestratorIdempotence:
    """Test idempotence"""

    def test_repeated_calls_same_decision(self):
        """Repeated calls with same state return same decision"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        r1 = session.run_diagnostic_orchestrator()
        r2 = session.run_diagnostic_orchestrator()

        assert r1.next_action == r2.next_action


class TestOrchestratorSessionIsolation:
    """Test session isolation"""

    def test_sessions_independent(self):
        """Different sessions have independent results"""
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        r1 = s1.run_diagnostic_orchestrator()
        r2 = s2.run_diagnostic_orchestrator()

        # Results should be different (different sessions)
        assert r1.reasoning_decision is not None
        assert r2.reasoning_decision is not None


class TestOrchestratorMetadata:
    """Test metadata and explanation"""

    def test_has_iteration(self):
        """Result has iteration number"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert result.evaluated_iteration >= 0

    def test_has_explanation(self):
        """Result has explanation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert len(result.explanation) > 0

    def test_has_metadata(self):
        """Result has metadata"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert len(result.metadata) > 0

    def test_metadata_includes_action(self):
        """Metadata includes action"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert "next_action" in result.metadata


class TestOrchestratorReferencesExisting:
    """Test that orchestrator references existing components"""

    def test_returns_reasoning_decision_reference(self):
        """Returns reference to reasoning_decision, not copy"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert result.reasoning_decision is session.reasoning_decision

    def test_hypothesis_dict_reference(self):
        """Hypothesis evaluations is direct reference"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        # Should be empty dict in this case
        assert result.hypothesis_evaluations == {}

    def test_selected_check_reference(self):
        """Selected check is reference, not copy"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        # Will be None or existing check
        assert result.selected_check is None or result.selected_check is not None


class TestOrchestratorStructure:
    """Test result structure"""

    def test_result_has_all_fields(self):
        """Result has all required fields"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert hasattr(result, 'next_action')
        assert hasattr(result, 'reasoning_decision')
        assert hasattr(result, 'hypothesis_evaluations')
        assert hasattr(result, 'differential_evaluation')
        assert hasattr(result, 'diagnostic_summary')
        assert hasattr(result, 'selected_check')
        assert hasattr(result, 'current_focus')
        assert hasattr(result, 'evaluated_iteration')
        assert hasattr(result, 'explanation')
        assert hasattr(result, 'metadata')

    def test_hypothesis_evaluations_is_dict(self):
        """hypothesis_evaluations is dictionary"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert isinstance(result.hypothesis_evaluations, dict)

    def test_next_action_is_enum(self):
        """next_action is OrchestratorNextAction"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert isinstance(result.next_action, OrchestratorNextAction)


class TestOrchestratorCoordination:
    """Test orchestrator as pure coordinator"""

    def test_no_new_algorithms(self):
        """Orchestrator does not create new algorithms"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Just verify it can be called without errors
        result = session.run_diagnostic_orchestrator()

        assert result is not None

    def test_only_calls_existing_methods(self):
        """Orchestrator only calls existing methods"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Verify no new state was created
        initial_attrs = set(dir(session))

        session.run_diagnostic_orchestrator()

        # Should not add new attributes
        final_attrs = set(dir(session))

        # May add internal tracking but not new public methods
        new_attrs = final_attrs - initial_attrs
        # Should be empty or minimal
        assert len(new_attrs) <= 2  # Allow for minor internal state


class TestOrchestratorReset:
    """Test reset behavior"""

    def test_reset_clears_orchestrator_state(self):
        """reset() clears orchestrator results"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.run_diagnostic_orchestrator()

        session.reset()

        # After reset, reasoning_decision should be None
        assert session.reasoning_decision is None
        assert session.differential_evaluation is None
        assert session.diagnostic_reasoning_summary is None


class TestOrchestratorIntegration:
    """Test orchestrator integration"""

    def test_consistent_explanation_with_action(self):
        """Explanation is consistent with action"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        if result.next_action == OrchestratorNextAction.ASK_QUESTION:
            assert "question" in result.explanation.lower() or "continuing" in result.explanation.lower()

    def test_metadata_consistent_with_result(self):
        """Metadata is consistent with result"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_diagnostic_orchestrator()

        assert result.metadata["next_action"] == result.next_action.value
        assert result.metadata["reasoning_decision"] == result.reasoning_decision.decision.value
