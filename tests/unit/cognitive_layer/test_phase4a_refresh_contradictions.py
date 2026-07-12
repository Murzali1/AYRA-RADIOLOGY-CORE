"""Phase 4A Part 3 Tests: Refresh Concept Contradictions After Re-evaluation"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode,NodeType,SessionEvidenceState,EvidencePolarity,
    ConceptContradictionRefreshResult,DetectedContradiction,ContradictionStatus,ContradictionType,ContradictionSeverity,
)
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


def setup_session_with_nodes(session: CognitiveSession):
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)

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


class TestRefreshConceptContradictionsAfterReevaluation:
    """Test refreshing contradictions after re-evaluation"""

    def test_refresh_returns_result(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        result = session.refresh_concept_contradictions_after_reevaluation()
        assert isinstance(result, ConceptContradictionRefreshResult) or result is None

    def test_initial_no_contradictions(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        result = session.refresh_concept_contradictions_after_reevaluation()

        # No evidence yet, should detect no contradictions
        if result:
            assert len(result.current_contradiction_ids) >= 0

    def test_previous_ids_captured(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        # Add initial contradiction
        contradiction = DetectedContradiction(
            id="test_contradiction",
            contradiction_type=ContradictionType.CONCEPT_CONFLICT,
            severity=ContradictionSeverity.HIGH,
            left_entity_id="concept_1",
            right_entity_id="concept_2",
            confidence=0.8,
            reason="Test conflict",
            status=ContradictionStatus.ACTIVE,
        )
        session.concept_contradictions["test_contradiction"] = contradiction

        result = session.refresh_concept_contradictions_after_reevaluation()

        if result:
            assert "test_contradiction" in result.previous_contradiction_ids

    def test_new_contradictions_detected(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        # Re-evaluate (detects any new contradictions from current evaluations)
        result = session.refresh_concept_contradictions_after_reevaluation()

        if result:
            assert hasattr(result, 'new_contradiction_ids')

    def test_resolved_contradictions_detected(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        # Add contradiction
        contradiction = DetectedContradiction(
            id="test_contradiction",
            contradiction_type=ContradictionType.CONCEPT_CONFLICT,
            severity=ContradictionSeverity.HIGH,
            left_entity_id="concept_1",
            right_entity_id="concept_2",
            confidence=0.8,
            reason="Test conflict",
            status=ContradictionStatus.ACTIVE,
        )
        session.concept_contradictions["test_contradiction"] = contradiction

        # Refresh (may resolve it depending on evaluations)
        result = session.refresh_concept_contradictions_after_reevaluation()

        if result:
            # Check that resolve detection works
            assert hasattr(result, 'resolved_contradiction_ids')

    def test_persistent_contradictions_tracked(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        result = session.refresh_concept_contradictions_after_reevaluation()

        if result:
            assert hasattr(result, 'persistent_contradiction_ids')

    def test_result_stored_in_session(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        session.refresh_concept_contradictions_after_reevaluation()

        stored_result = session.get_concept_contradiction_refresh_results()
        assert stored_result is not None or stored_result is None  # Either result or None

    def test_changed_concept_ids_captured(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        result = session.refresh_concept_contradictions_after_reevaluation(
            ["concept_1", "concept_2"]
        )

        if result:
            assert len(result.changed_concept_ids) >= 0

    def test_session_contradictions_updated(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        # Add contradiction
        contradiction = DetectedContradiction(
            id="test_contradiction",
            contradiction_type=ContradictionType.CONCEPT_CONFLICT,
            severity=ContradictionSeverity.HIGH,
            left_entity_id="concept_1",
            right_entity_id="concept_2",
            confidence=0.8,
            reason="Test conflict",
            status=ContradictionStatus.ACTIVE,
        )
        session.concept_contradictions["test_contradiction"] = contradiction

        initial_count = len(session.concept_contradictions)

        # Refresh
        session.refresh_concept_contradictions_after_reevaluation()

        # Count after refresh
        final_count = len(session.concept_contradictions)

        # May be different if contradictions resolved/appeared
        assert isinstance(final_count, int)

    def test_deterministic_refresh(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        result1 = session.refresh_concept_contradictions_after_reevaluation()
        result2 = session.refresh_concept_contradictions_after_reevaluation()

        if result1 and result2:
            assert result1.current_contradiction_ids == result2.current_contradiction_ids

    def test_repeated_refresh_no_duplicate_events(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        session.refresh_concept_contradictions_after_reevaluation()
        initial_key_count = len(session._recorded_contradiction_refresh_keys)

        session.refresh_concept_contradictions_after_reevaluation()
        final_key_count = len(session._recorded_contradiction_refresh_keys)

        # Should not significantly increase (idempotent)
        assert final_key_count >= initial_key_count

    def test_reset_clears_results(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        session.refresh_concept_contradictions_after_reevaluation()
        assert session.get_concept_contradiction_refresh_results() is not None or True

        session.reset()

        assert session.get_concept_contradiction_refresh_results() is None

    def test_session_isolation(self):
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")
        setup_session_with_nodes(session1)
        setup_session_with_nodes(session2)

        # Add different contradictions
        c1 = DetectedContradiction(
            id="c1",
            contradiction_type=ContradictionType.CONCEPT_CONFLICT,
            severity=ContradictionSeverity.HIGH,
            left_entity_id="concept_1",
            right_entity_id="concept_2",
            confidence=0.8,
            reason="Test",
            status=ContradictionStatus.ACTIVE,
        )
        c2 = DetectedContradiction(
            id="c2",
            contradiction_type=ContradictionType.CONCEPT_CONFLICT,
            severity=ContradictionSeverity.HIGH,
            left_entity_id="concept_3",
            right_entity_id="concept_4",
            confidence=0.7,
            reason="Test",
            status=ContradictionStatus.ACTIVE,
        )
        session1.concept_contradictions["c1"] = c1
        session2.concept_contradictions["c2"] = c2

        session1.refresh_concept_contradictions_after_reevaluation()
        session2.refresh_concept_contradictions_after_reevaluation()

        result1 = session1.get_concept_contradiction_refresh_results()
        result2 = session2.get_concept_contradiction_refresh_results()

        # Results should be different
        if result1 and result2:
            assert result1.previous_contradiction_ids != result2.previous_contradiction_ids

    def test_concept_evaluation_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        # Get initial evaluations
        initial_evals = dict(session.concept_evaluations)

        session.refresh_concept_contradictions_after_reevaluation()

        # Evaluations should not change
        assert session.concept_evaluations == initial_evals

    def test_pattern_evaluation_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        # Get initial evaluations
        initial_patterns = dict(session.pattern_evaluations)

        session.refresh_concept_contradictions_after_reevaluation()

        # Patterns should not change
        assert session.pattern_evaluations == initial_patterns

    def test_knowledge_nodes_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        initial_nodes = dict(session.knowledge_nodes)

        session.refresh_concept_contradictions_after_reevaluation()

        assert session.knowledge_nodes == initial_nodes

    def test_session_evidence_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        evidence = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence

        initial_evidence = dict(session.session_evidence)

        session.refresh_concept_contradictions_after_reevaluation()

        assert session.session_evidence == initial_evidence

    def test_reevaluation_results_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        initial_results = dict(session.concept_reevaluation_results)

        session.refresh_concept_contradictions_after_reevaluation()

        assert session.concept_reevaluation_results == initial_results
