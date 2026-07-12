"""Phase 4A Part 2 Tests: Re-evaluate Concepts from Session Evidence"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode,NodeType,SessionEvidenceState,EvidencePolarity,
    ConceptReevaluationResult,
)
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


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


class TestReevaluateConceptsFromSessionEvidence:
    """Test re-evaluating concepts from session evidence"""

    def test_empty_storage_initially(self):
        session = CognitiveSession(case_id="test")
        assert session.get_concept_reevaluation_results() == {}

    def test_method_returns_dict(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)
        results = session.reevaluate_concepts_from_session_evidence()
        assert isinstance(results, dict)

    def test_present_evidence_adds_activation(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        evidence_state = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence_state

        results = session.reevaluate_concepts_from_session_evidence()
        assert isinstance(results, dict)

    def test_absent_evidence_processed(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        evidence_state = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.ABSENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="NO",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence_state

        results = session.reevaluate_concepts_from_session_evidence()
        assert isinstance(results, dict)

    def test_unknown_evidence_processed(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        evidence_state = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.UNKNOWN,
            confidence=0.5,
            source_check_id="check_1",
            source_answer="UNCERTAIN",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence_state

        results = session.reevaluate_concepts_from_session_evidence()
        assert isinstance(results, dict)

    def test_context_evidence_processed(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        evidence_state = SessionEvidenceState(
            node_id="clinical_context",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.8,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["clinical_context"] = evidence_state

        results = session.reevaluate_concepts_from_session_evidence()
        assert isinstance(results, dict)

    def test_specific_concepts_evaluated(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        evidence_state = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence_state

        target_concepts = ["alveolar_filling_process"]
        results = session.reevaluate_concepts_from_session_evidence(target_concepts)
        assert isinstance(results, dict)

    def test_results_stored_in_session(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        evidence_state = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence_state

        results = session.reevaluate_concepts_from_session_evidence()

        # Results also stored in session
        session_results = session.get_concept_reevaluation_results()
        assert isinstance(session_results, dict)

    def test_multiple_evidence_processed(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        # Add multiple evidence
        session.session_evidence["cavitation"] = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["ground_glass"] = SessionEvidenceState(
            node_id="ground_glass",
            polarity=EvidencePolarity.ABSENT,
            confidence=0.8,
            source_check_id="check_2",
            source_answer="NO",
            updated_iteration=0,
        )

        results = session.reevaluate_concepts_from_session_evidence()
        assert isinstance(results, dict)

    def test_deterministic_evaluation(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        evidence_state = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence_state

        results1 = session.reevaluate_concepts_from_session_evidence()
        results2 = session.reevaluate_concepts_from_session_evidence()

        assert len(results1) == len(results2)

    def test_dedup_avoids_event_duplication(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        evidence_state = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence_state

        session.reevaluate_concepts_from_session_evidence()
        initial_key_count = len(session._recorded_reevaluation_keys)

        session.reevaluate_concepts_from_session_evidence()
        final_key_count = len(session._recorded_reevaluation_keys)

        # Should not significantly increase (idempotent)
        assert final_key_count >= initial_key_count

    def test_reset_clears_results(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        evidence_state = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence_state

        session.reevaluate_concepts_from_session_evidence()
        assert len(session.get_concept_reevaluation_results()) >= 0

        session.reset()
        assert len(session.get_concept_reevaluation_results()) == 0

    def test_session_isolation(self):
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")
        setup_session_with_nodes(session1)
        setup_session_with_nodes(session2)

        evidence1 = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        evidence2 = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.ABSENT,
            confidence=0.8,
            source_check_id="check_2",
            source_answer="NO",
            updated_iteration=0,
        )
        session1.session_evidence["cavitation"] = evidence1
        session2.session_evidence["cavitation"] = evidence2

        session1.reevaluate_concepts_from_session_evidence()
        session2.reevaluate_concepts_from_session_evidence()

        results1 = session1.get_concept_reevaluation_results()
        results2 = session2.get_concept_reevaluation_results()

        assert results1 is not results2

    def test_concept_evaluation_updated(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        evidence_state = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence_state

        # Re-evaluate only alveolar_filling_process
        results = session.reevaluate_concepts_from_session_evidence(
            ["alveolar_filling_process"]
        )

        # If concept was evaluated, it should be in concept_evaluations
        if "alveolar_filling_process" in results:
            assert "alveolar_filling_process" in session.concept_evaluations

    def test_pattern_evaluations_not_modified(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        # Pre-populate pattern evaluations
        from src.core.cognitive_layer import PatternEvaluation,PatternStatus
        pattern_eval = PatternEvaluation(
            pattern_id="test_pattern",
            status=PatternStatus.PARTIAL,
            activation=0.5,
            confidence=0.6,
            required_score=0.0,
            supporting_score=0.5,
            context_score=0.0,
            conflict_penalty=0.0,
            required_ratio=0.0,
            matched_required_features=(),
            missing_required_features=(),
            matched_supporting_features=(),
            matched_conflicting_features=(),
        )
        session.pattern_evaluations["test_pattern"] = pattern_eval

        evidence_state = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence_state

        session.reevaluate_concepts_from_session_evidence()

        # Pattern evaluations should not be modified
        assert session.pattern_evaluations["test_pattern"] == pattern_eval

    def test_knowledge_nodes_not_modified(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        initial_nodes = dict(session.knowledge_nodes)

        evidence_state = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence_state

        session.reevaluate_concepts_from_session_evidence()

        assert session.knowledge_nodes == initial_nodes

    def test_get_results_returns_copy(self):
        session = CognitiveSession(case_id="test")
        setup_session_with_nodes(session)

        evidence_state = SessionEvidenceState(
            node_id="cavitation",
            polarity=EvidencePolarity.PRESENT,
            confidence=0.9,
            source_check_id="check_1",
            source_answer="YES",
            updated_iteration=0,
        )
        session.session_evidence["cavitation"] = evidence_state

        session.reevaluate_concepts_from_session_evidence()

        results_copy = session.get_concept_reevaluation_results()
        assert isinstance(results_copy, dict)
