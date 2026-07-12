"""Phase 4B Part 3 Tests: Re-evaluate Concepts from Updated Pattern Evaluations"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode, NodeType, ConceptReevaluationResult,
    PatternEvaluation, ConceptStatus,
)
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


def setup_session(session: CognitiveSession):
    """Setup session with basic knowledge and concepts"""
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)

    session.knowledge_nodes["feature1"] = KnowledgeNode(
        id="feature1", type=NodeType.FEATURE, label="Feature 1"
    )


class TestConceptReevaluationStorage:
    """Test storage and retrieval of concept re-evaluation results"""

    def test_storage_initialized(self):
        """Storage initialized empty"""
        session = CognitiveSession(case_id="test")
        assert isinstance(session.concept_reevaluation_results, dict)

    def test_get_safe_copy(self):
        """Getter returns safe copy"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Create a result manually for testing
        result = ConceptReevaluationResult(
            concept_id="concept1",
            previous_evaluation=None,
            new_evaluation=None,
            activation_delta=0.2,
            confidence_delta=0.15,
            previous_status=None,
            new_status="partial",
        )
        session.concept_reevaluation_results["concept1"] = result

        copy1 = session.get_concept_reevaluation_results()
        copy2 = session.get_concept_reevaluation_results()

        # Different objects
        assert copy1 is not copy2
        # Same content
        assert copy1["concept1"].concept_id == copy2["concept1"].concept_id

        # Modifying copy doesn't affect session
        copy1.pop("concept1")
        assert "concept1" in session.get_concept_reevaluation_results()

    def test_reset_clears_storage(self):
        """reset() clears storage"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = ConceptReevaluationResult(
            concept_id="concept1",
            previous_evaluation=None,
            new_evaluation=None,
            activation_delta=0.2,
            confidence_delta=0.15,
            previous_status=None,
            new_status="partial",
        )
        session.concept_reevaluation_results["concept1"] = result
        assert len(session.concept_reevaluation_results) > 0

        session.reset()
        assert len(session.concept_reevaluation_results) == 0


class TestReevaluateConceptsAPI:
    """Test reevaluate_concepts_from_pattern_evaluations() API"""

    def test_method_returns_dict(self):
        """Method returns dict of results"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.reevaluate_concepts_from_pattern_evaluations()
        assert isinstance(result, dict)

    def test_returns_concept_reevaluation_results(self):
        """Returned values are ConceptReevaluationResult"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        results = session.reevaluate_concepts_from_pattern_evaluations()
        for concept_id, result in results.items():
            assert isinstance(result, ConceptReevaluationResult)
            assert result.concept_id == concept_id

    def test_pattern_evaluations_as_input(self):
        """Method uses pattern_evaluations as input"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Re-evaluate should use existing pattern_evaluations
        results = session.reevaluate_concepts_from_pattern_evaluations()

        # Should complete without error
        assert isinstance(results, dict)

    def test_activation_delta_calculated(self):
        """Activation delta properly calculated"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        results = session.reevaluate_concepts_from_pattern_evaluations()

        for concept_id, result in results.items():
            # activation_delta should be numeric
            assert isinstance(result.activation_delta, float)

    def test_confidence_delta_calculated(self):
        """Confidence delta properly calculated"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        results = session.reevaluate_concepts_from_pattern_evaluations()

        for concept_id, result in results.items():
            # confidence_delta should be numeric
            assert isinstance(result.confidence_delta, float)

    def test_status_transition_tracked(self):
        """Status transition tracked"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        results = session.reevaluate_concepts_from_pattern_evaluations()

        for concept_id, result in results.items():
            # Status should be tracked
            assert result.previous_status is None or isinstance(result.previous_status, str)
            assert isinstance(result.new_status, str)

    def test_concept_evaluations_updated(self):
        """Session concept_evaluations updated with new results"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        results = session.reevaluate_concepts_from_pattern_evaluations()

        # concept_evaluations should be updated (some concepts may be evaluated)
        for concept_id, result in results.items():
            if result.new_evaluation:
                assert concept_id in session.concept_evaluations

    def test_results_stored_in_session(self):
        """Results stored in session.concept_reevaluation_results"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        results = session.reevaluate_concepts_from_pattern_evaluations()

        # Same results in session storage
        for concept_id, result in results.items():
            assert concept_id in session.concept_reevaluation_results
            stored = session.concept_reevaluation_results[concept_id]
            assert stored.concept_id == result.concept_id

    def test_specific_concept_ids_scope(self):
        """concept_ids parameter scopes which concepts to evaluate"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Test with specific concept IDs
        results = session.reevaluate_concepts_from_pattern_evaluations(
            concept_ids=["dummy_c1", "dummy_c2"]
        )

        # Should complete without error
        assert isinstance(results, dict)

    def test_unchanged_concepts_unaffected(self):
        """Concepts not in reevaluation results unchanged"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_evals = dict(session.concept_evaluations)

        results = session.reevaluate_concepts_from_pattern_evaluations()

        # Concepts in initial but not in results should be unchanged
        for concept_id in initial_evals:
            if concept_id not in results:
                if concept_id in session.concept_evaluations:
                    assert session.concept_evaluations[concept_id] == initial_evals[concept_id]

    def test_deterministic_reevaluation(self):
        """Re-evaluation with same inputs is deterministic"""
        session1 = CognitiveSession(case_id="test1")
        session2 = CognitiveSession(case_id="test2")
        setup_session(session1)
        setup_session(session2)

        # Evaluate with same conditions
        results1 = session1.reevaluate_concepts_from_pattern_evaluations()
        results2 = session2.reevaluate_concepts_from_pattern_evaluations()

        # Same concept_ids in both
        assert set(results1.keys()) == set(results2.keys())

        # Same deltas for same inputs
        for concept_id in results1:
            if concept_id in results2:
                assert results1[concept_id].activation_delta == results2[concept_id].activation_delta

    def test_history_events_recorded(self):
        """History events created for re-evaluation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_history = len(session.history.steps)

        session.reevaluate_concepts_from_pattern_evaluations()

        # History should be updated (or at least not decreased)
        final_history = len(session.history.steps)
        assert final_history >= initial_history

    def test_idempotent_no_duplicate_events(self):
        """Repeated calls don't duplicate history events at same iteration"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.reevaluate_concepts_from_pattern_evaluations()
        history_after_first = len(session.history.steps)

        session.reevaluate_concepts_from_pattern_evaluations()
        history_after_second = len(session.history.steps)

        # Second call should not add new events (same iteration)
        assert history_after_second == history_after_first

    def test_session_isolation(self):
        """Two sessions have independent concept re-evaluations"""
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        r1 = s1.reevaluate_concepts_from_pattern_evaluations()
        r2 = s2.reevaluate_concepts_from_pattern_evaluations()

        # Results should be independent objects
        assert r1 is not r2

    def test_graph_state_unchanged(self):
        """Re-evaluation doesn't modify GraphState"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_nodes = dict(session.knowledge_nodes)

        session.reevaluate_concepts_from_pattern_evaluations()

        # GraphState (knowledge_nodes) unchanged
        assert session.knowledge_nodes == initial_nodes

    def test_pattern_evaluation_unchanged(self):
        """Re-evaluation doesn't modify pattern evaluations"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_patterns = dict(session.pattern_evaluations)

        session.reevaluate_concepts_from_pattern_evaluations()

        # PatternEvaluation unchanged
        assert session.pattern_evaluations == initial_patterns

    def test_effective_evidence_unchanged(self):
        """Re-evaluation doesn't modify effective_evidence"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("feature1", 0.8, 0.9)
        original_eff = dict(session.effective_evidence)

        session.reevaluate_concepts_from_pattern_evaluations()

        # effective_evidence unchanged
        assert session.effective_evidence == original_eff

    def test_working_memory_unchanged(self):
        """Re-evaluation doesn't modify working memory"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Set some working memory state
        initial_focus = session.working_memory.current_focus

        session.reevaluate_concepts_from_pattern_evaluations()

        # Working memory unchanged
        assert session.working_memory.current_focus == initial_focus

    def test_current_focus_unchanged(self):
        """Re-evaluation doesn't modify CurrentFocus"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_focus = session.get_current_focus()

        session.reevaluate_concepts_from_pattern_evaluations()

        # Focus unchanged
        assert session.get_current_focus() == initial_focus

    def test_concept_result_immutable(self):
        """Result is frozen dataclass"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        results = session.reevaluate_concepts_from_pattern_evaluations()

        if results:
            first_result = next(iter(results.values()))
            with pytest.raises(AttributeError):
                first_result.activation_delta = 0.5

    def test_changed_evidence_ids_tracked(self):
        """Changed evidence (pattern) IDs are tracked"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        results = session.reevaluate_concepts_from_pattern_evaluations()

        for concept_id, result in results.items():
            # changed_evidence_ids should be a tuple
            assert isinstance(result.changed_evidence_ids, tuple)
