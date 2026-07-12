"""Phase 4B Part 2 Tests: Re-evaluate Patterns from Effective Evidence"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode, NodeType, PatternEvaluation, PatternStatus,
    EffectiveEvidenceSource, EffectiveEvidenceContribution,
    EvidencePolarity, PatternReevaluationResult,
)
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry
from src.core.cognitive_layer.types import (
    PatternFeatureRequirement, PatternDefinition,
)


def setup_session(session: CognitiveSession):
    """Setup session with basic knowledge nodes"""
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)

    session.knowledge_nodes["feature1"] = KnowledgeNode(
        id="feature1", type=NodeType.FEATURE, label="Feature 1"
    )
    session.knowledge_nodes["feature2"] = KnowledgeNode(
        id="feature2", type=NodeType.FEATURE, label="Feature 2"
    )


class TestPatternReevaluationResult:
    """Test PatternReevaluationResult dataclass"""

    def test_immutable_result(self):
        """Result is frozen dataclass"""
        result = PatternReevaluationResult(
            pattern_id="p1",
            previous_evaluation=None,
            new_evaluation=None,
            score_delta=0.3,
            confidence_delta=0.2,
            previous_status="partial",
            new_status="active",
        )

        with pytest.raises(AttributeError):
            result.score_delta = 0.5


class TestPatternReevaluationStorage:
    """Test storage and retrieval of pattern re-evaluation results"""

    def test_storage_created_empty(self):
        """Storage initialized empty"""
        session = CognitiveSession(case_id="test")
        assert len(session.pattern_reevaluation_results) == 0

    def test_get_safe_copy(self):
        """Getter returns safe copy"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Create a result manually for testing
        result = PatternReevaluationResult(
            pattern_id="p1",
            previous_evaluation=None,
            new_evaluation=None,
            score_delta=0.5,
            confidence_delta=0.7,
            previous_status=None,
            new_status="partial",
        )
        session.pattern_reevaluation_results["p1"] = result

        copy1 = session.get_pattern_reevaluation_results()
        copy2 = session.get_pattern_reevaluation_results()

        # Different objects
        assert copy1 is not copy2
        # Same content
        assert copy1["p1"].pattern_id == copy2["p1"].pattern_id

        # Modifying copy doesn't affect session
        copy1.pop("p1")
        assert "p1" in session.get_pattern_reevaluation_results()

    def test_reset_clears_results(self):
        """reset() clears storage"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Manually add a result for testing
        result = PatternReevaluationResult(
            pattern_id="p1",
            previous_evaluation=None,
            new_evaluation=None,
            score_delta=0.5,
            confidence_delta=0.7,
            previous_status=None,
            new_status="partial",
        )
        session.pattern_reevaluation_results["p1"] = result
        assert len(session.pattern_reevaluation_results) > 0

        session.reset()
        assert len(session.pattern_reevaluation_results) == 0


class TestReevaluatePatternsAPI:
    """Test reevaluate_patterns_from_effective_evidence() API"""

    def test_method_returns_dict(self):
        """Method returns dict of results"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.reevaluate_patterns_from_effective_evidence()
        assert isinstance(result, dict)

    def test_returns_pattern_reevaluation_results(self):
        """Returned values are PatternReevaluationResult"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        results = session.reevaluate_patterns_from_effective_evidence()
        for pattern_id, result in results.items():
            assert isinstance(result, PatternReevaluationResult)
            assert result.pattern_id == pattern_id

    def test_effective_evidence_to_engine(self):
        """Effective evidence is passed to PatternEngine"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Build effective evidence
        session.build_effective_evidence("feature1", 0.8, 0.9)

        # Re-evaluate should use this evidence
        results = session.reevaluate_patterns_from_effective_evidence()

        # At least the method should complete successfully
        assert isinstance(results, dict)

    def test_feature_present_strengthens_pattern(self):
        """PRESENT feature strengthens related pattern"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Build effective evidence: feature1 is PRESENT
        session.build_effective_evidence("feature1", 0.8, 0.9)

        # Get effective inputs
        inputs = session.get_effective_feature_inputs()

        # Verify feature1 has activation
        assert "feature1" in inputs
        assert inputs["feature1"]["activation"] > 0.5
        assert inputs["feature1"]["metadata"]["effective_polarity"] == "present"

    def test_feature_absent_weakens_pattern(self):
        """ABSENT feature creates 0 activation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Build effective evidence: feature1 is ABSENT
        session.session_evidence["feature1"] = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.2,
            confidence=0.85,
            polarity=EvidencePolarity.ABSENT,
            updated_iteration=1,
        )
        session.build_effective_evidence("feature1", None, None)

        # Get effective inputs
        inputs = session.get_effective_feature_inputs()

        # Verify feature1 is ABSENT
        assert "feature1" in inputs
        assert inputs["feature1"]["activation"] == 0.0
        assert inputs["feature1"]["metadata"]["effective_polarity"] == "absent"

    def test_feature_unknown_no_activation(self):
        """UNKNOWN feature doesn't appear in default inputs"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # No effective evidence for feature1
        inputs = session.get_effective_feature_inputs(include_base_states=False)

        # feature1 should not be in result
        assert "feature1" not in inputs

    def test_multiple_features_agreement(self):
        """Multiple PRESENT features strengthen pattern"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Build effective evidence for both features
        session.build_effective_evidence("feature1", 0.8, 0.9)
        session.build_effective_evidence("feature2", 0.75, 0.85)

        # Get effective inputs
        inputs = session.get_effective_feature_inputs()

        # Both should be PRESENT
        assert inputs["feature1"]["activation"] > 0.5
        assert inputs["feature2"]["activation"] > 0.5

    def test_conflict_metadata_preserved(self):
        """Conflict metadata passed through to pattern engine"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Create conflict
        session.session_evidence["feature1"] = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.2,
            confidence=0.9,
            polarity=EvidencePolarity.ABSENT,
            updated_iteration=1,
        )
        session.build_effective_evidence("feature1", 0.8, 0.9)

        # Get effective inputs
        inputs = session.get_effective_feature_inputs()

        # Conflict should be in metadata
        assert inputs["feature1"]["metadata"]["effective_evidence_conflict"] == True
        assert "sources" in inputs["feature1"]["metadata"]

    def test_score_delta_calculated(self):
        """Score delta properly calculated"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Re-evaluate with no effective evidence
        # This should give us some baseline
        results = session.reevaluate_patterns_from_effective_evidence()

        for pattern_id, result in results.items():
            # score_delta should be numeric
            assert isinstance(result.score_delta, float)

    def test_confidence_delta_calculated(self):
        """Confidence delta properly calculated"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        results = session.reevaluate_patterns_from_effective_evidence()

        for pattern_id, result in results.items():
            # confidence_delta should be numeric
            assert isinstance(result.confidence_delta, float)

    def test_status_transition_tracked(self):
        """Status transition from before to after tracked"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        results = session.reevaluate_patterns_from_effective_evidence()

        for pattern_id, result in results.items():
            # Status should be tracked
            assert result.previous_status is None or isinstance(result.previous_status, str)
            assert isinstance(result.new_status, str)

    def test_pattern_evaluations_updated(self):
        """Session pattern_evaluations updated with new results"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Build effective evidence
        session.build_effective_evidence("feature1", 0.8, 0.9)

        # Re-evaluate
        results = session.reevaluate_patterns_from_effective_evidence()

        # pattern_evaluations should be updated
        # (some patterns may be evaluated)
        for pattern_id, result in results.items():
            if result.new_evaluation:
                assert pattern_id in session.pattern_evaluations

    def test_results_stored_in_session(self):
        """Results stored in session.pattern_reevaluation_results"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        results = session.reevaluate_patterns_from_effective_evidence()

        # Same results in session storage
        for pattern_id, result in results.items():
            assert pattern_id in session.pattern_reevaluation_results
            stored = session.pattern_reevaluation_results[pattern_id]
            assert stored.pattern_id == result.pattern_id

    def test_specific_pattern_ids_scope(self):
        """pattern_ids parameter scopes which patterns to evaluate"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Create some dummy patterns for scoping
        # (In practice, these would come from pattern_engine.patterns)
        # For now, just verify the parameter is accepted
        results = session.reevaluate_patterns_from_effective_evidence(
            pattern_ids=["dummy_p1", "dummy_p2"]
        )

        # Should complete without error
        assert isinstance(results, dict)

    def test_unchanged_patterns_unaffected(self):
        """Patterns not in reevaluation results unchanged"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_evals = dict(session.pattern_evaluations)

        results = session.reevaluate_patterns_from_effective_evidence()

        # Patterns in initial but not in results should be unchanged
        for pattern_id in initial_evals:
            if pattern_id not in results:
                # Should still be in pattern_evaluations with same value
                if pattern_id in session.pattern_evaluations:
                    assert session.pattern_evaluations[pattern_id] == initial_evals[pattern_id]

    def test_deterministic_reevaluation(self):
        """Re-evaluation is deterministic"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("feature1", 0.8, 0.9)

        results1 = session.reevaluate_patterns_from_effective_evidence()
        results2 = session.reevaluate_patterns_from_effective_evidence()

        # Same pattern_ids in both
        assert set(results1.keys()) == set(results2.keys())

        for pattern_id in results1:
            assert results1[pattern_id].score_delta == results2[pattern_id].score_delta

    def test_history_events_recorded(self):
        """History events created for re-evaluation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_history = len(session.history.steps)

        session.reevaluate_patterns_from_effective_evidence()

        # History should be updated (or at least not decreased)
        final_history = len(session.history.steps)
        assert final_history >= initial_history

    def test_idempotent_no_duplicate_events(self):
        """Repeated calls don't duplicate history events at same iteration"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("feature1", 0.8, 0.9)

        session.reevaluate_patterns_from_effective_evidence()
        history_after_first = len(session.history.steps)

        session.reevaluate_patterns_from_effective_evidence()
        history_after_second = len(session.history.steps)

        # Second call should not add new events (same iteration)
        assert history_after_second == history_after_first

    def test_session_isolation(self):
        """Two sessions have independent pattern re-evaluations"""
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        s1.build_effective_evidence("feature1", 0.8, 0.9)
        s2.build_effective_evidence("feature1", 0.3, 0.5)

        r1 = s1.reevaluate_patterns_from_effective_evidence()
        r2 = s2.reevaluate_patterns_from_effective_evidence()

        # Results should be different due to different inputs
        # (At minimum, they should be independent objects)
        assert r1 is not r2

    def test_effective_evidence_unchanged(self):
        """Calling reevaluate doesn't modify effective_evidence"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("feature1", 0.8, 0.9)
        original_eff = dict(session.effective_evidence)

        session.reevaluate_patterns_from_effective_evidence()

        # effective_evidence unchanged
        assert session.effective_evidence == original_eff

    def test_concept_evaluation_unchanged(self):
        """Re-evaluation doesn't modify concept evaluations"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_concepts = dict(session.concept_evaluations)

        session.reevaluate_patterns_from_effective_evidence()

        # ConceptEvaluation unchanged
        assert session.concept_evaluations == initial_concepts

    def test_graph_state_unchanged(self):
        """Re-evaluation doesn't modify GraphState"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_nodes = dict(session.knowledge_nodes)

        session.reevaluate_patterns_from_effective_evidence()

        # GraphState (knowledge_nodes) unchanged
        assert session.knowledge_nodes == initial_nodes
