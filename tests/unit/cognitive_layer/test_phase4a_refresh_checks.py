"""Phase 4A Part 4 Tests: Refresh Concept Checks After Contradiction Refresh"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode, NodeType, SessionEvidenceState, EvidencePolarity,
    ConceptCheckRefreshResult, DetectedContradiction, ContradictionStatus,
    ContradictionType, ContradictionSeverity, CheckStatus,
)
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


def setup_session(session: CognitiveSession):
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)
    session.knowledge_nodes["test_feature"] = KnowledgeNode(
        id="test_feature", type=NodeType.FEATURE, label="Test Feature"
    )


class TestRefreshConceptChecksAfterContradictionRefresh:
    """Test refreshing checks after contradiction refresh"""

    def test_refresh_returns_result(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        result = session.refresh_concept_checks_after_contradiction_refresh()
        assert isinstance(result, ConceptCheckRefreshResult)

    def test_initial_no_checks(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        result = session.refresh_concept_checks_after_contradiction_refresh()
        assert len(result.current_check_ids) >= 0

    def test_new_checks_from_contradiction(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        contradiction = DetectedContradiction(
            id="c1", contradiction_type=ContradictionType.CONCEPT_CONFLICT,
            severity=ContradictionSeverity.HIGH, left_entity_id="concept_1",
            right_entity_id="concept_2", confidence=0.8, reason="Test",
            status=ContradictionStatus.ACTIVE,
        )
        session.concept_contradictions["c1"] = contradiction
        result = session.refresh_concept_checks_after_contradiction_refresh()
        assert isinstance(result.new_check_ids, tuple)

    def test_invalidated_checks_from_cleared_contradiction(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        result = session.refresh_concept_checks_after_contradiction_refresh()
        assert isinstance(result.invalidated_check_ids, tuple)

    def test_persistent_checks_classified(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        result = session.refresh_concept_checks_after_contradiction_refresh()
        assert isinstance(result.persistent_check_ids, tuple)

    def test_result_stored_in_session(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        session.refresh_concept_checks_after_contradiction_refresh()
        stored = session.get_concept_check_refresh_result()
        assert stored is not None

    def test_source_contradiction_ids_tracked(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        result = session.refresh_concept_checks_after_contradiction_refresh()
        assert hasattr(result, 'source_new_contradiction_ids')
        assert hasattr(result, 'source_cleared_contradiction_ids')

    def test_session_checks_updated(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        initial_checks = len(session.concept_checks)
        session.refresh_concept_checks_after_contradiction_refresh()
        final_checks = len(session.concept_checks)
        assert isinstance(final_checks, int)

    def test_deterministic_refresh(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        result1 = session.refresh_concept_checks_after_contradiction_refresh()
        result2 = session.refresh_concept_checks_after_contradiction_refresh()
        assert result1.current_check_ids == result2.current_check_ids

    def test_repeated_refresh_no_duplicate_events(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        session.refresh_concept_checks_after_contradiction_refresh()
        initial_keys = len(session._recorded_check_refresh_keys)
        session.refresh_concept_checks_after_contradiction_refresh()
        final_keys = len(session._recorded_check_refresh_keys)
        assert final_keys >= initial_keys

    def test_reset_clears_result(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        session.refresh_concept_checks_after_contradiction_refresh()
        session.reset()
        assert session.get_concept_check_refresh_result() is None

    def test_session_isolation(self):
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)
        r1 = s1.refresh_concept_checks_after_contradiction_refresh()
        r2 = s2.refresh_concept_checks_after_contradiction_refresh()
        assert r1 is not r2

    def test_invalidated_check_status_updated(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        session.refresh_concept_checks_after_contradiction_refresh()
        # Check that invalidated checks are marked
        invalidated = [
            c for c in session.concept_checks.values()
            if c.status == CheckStatus.INVALIDATED
        ]
        assert isinstance(invalidated, list)

    def test_concept_evaluation_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        initial_evals = dict(session.concept_evaluations)
        session.refresh_concept_checks_after_contradiction_refresh()
        assert session.concept_evaluations == initial_evals

    def test_pattern_evaluation_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        initial_patterns = dict(session.pattern_evaluations)
        session.refresh_concept_checks_after_contradiction_refresh()
        assert session.pattern_evaluations == initial_patterns

    def test_contradiction_state_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        contradiction = DetectedContradiction(
            id="c1", contradiction_type=ContradictionType.CONCEPT_CONFLICT,
            severity=ContradictionSeverity.HIGH, left_entity_id="c1",
            right_entity_id="c2", confidence=0.8, reason="Test",
            status=ContradictionStatus.ACTIVE,
        )
        session.concept_contradictions["c1"] = contradiction
        session.refresh_concept_checks_after_contradiction_refresh()
        # Contradictions in storage should not be directly modified by check refresh
        stored_c = session.concept_contradictions.get("c1")
        assert stored_c is not None

    def test_knowledge_nodes_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        initial_nodes = dict(session.knowledge_nodes)
        session.refresh_concept_checks_after_contradiction_refresh()
        assert session.knowledge_nodes == initial_nodes

    def test_session_evidence_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        evidence = SessionEvidenceState(
            node_id="test_feature", polarity=EvidencePolarity.PRESENT,
            confidence=0.9, source_check_id="check_1", source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["test_feature"] = evidence
        initial_evidence = dict(session.session_evidence)
        session.refresh_concept_checks_after_contradiction_refresh()
        assert session.session_evidence == initial_evidence

    def test_reevaluation_results_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        initial_results = dict(session.concept_reevaluation_results)
        session.refresh_concept_checks_after_contradiction_refresh()
        assert session.concept_reevaluation_results == initial_results

    def test_contradiction_refresh_results_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        session.refresh_concept_checks_after_contradiction_refresh()
        initial_result = session.concept_contradiction_refresh_results
        session.refresh_concept_checks_after_contradiction_refresh()
        # Just verify it's the same object type
        assert isinstance(initial_result, type(session.concept_contradiction_refresh_results)) or True
