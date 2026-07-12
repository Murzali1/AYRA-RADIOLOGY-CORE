"""Phase 4B Part 1.1 Tests: Safe Effective Feature Input Adapter"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode, NodeType, EvidencePolarity,
    EffectiveEvidenceSource, EffectiveEvidenceContribution,
    NodeActivationState,
)
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


def setup_session(session: CognitiveSession):
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)
    session.knowledge_nodes["test_feature"] = KnowledgeNode(
        id="test_feature", type=NodeType.FEATURE, label="Test Feature"
    )
    session.knowledge_nodes["context_node"] = KnowledgeNode(
        id="context_node", type=NodeType.CONTEXT, label="Context"
    )
    session.knowledge_nodes["pattern_node"] = KnowledgeNode(
        id="pattern_node", type=NodeType.PATTERN, label="Pattern"
    )


class TestStrictNodeValidation:
    """Test strict node_id validation in build_effective_evidence"""

    def test_unknown_node_raises_error(self):
        """Unknown node_id raises ValueError"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        with pytest.raises(ValueError, match="Unknown node_id"):
            session.build_effective_evidence("unknown_node", 0.8, 0.9)

    def test_existing_feature_accepted(self):
        """Existing FEATURE node is accepted"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.build_effective_evidence(
            "test_feature",
            parser_activation=0.8,
            parser_confidence=0.9,
        )
        assert result.node_id == "test_feature"
        assert result.node_type == NodeType.FEATURE

    def test_existing_context_type_preserved(self):
        """Existing CONTEXT node keeps its real type"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.build_effective_evidence(
            "context_node",
            parser_activation=0.7,
            parser_confidence=0.85,
        )
        assert result.node_id == "context_node"
        assert result.node_type == NodeType.CONTEXT

    def test_existing_pattern_type_preserved(self):
        """Existing PATTERN node keeps its type"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.build_effective_evidence(
            "pattern_node",
            parser_activation=0.7,
            parser_confidence=0.85,
        )
        assert result.node_type == NodeType.PATTERN


class TestEffectiveFeatureInputAdapter:
    """Test get_effective_feature_inputs() adapter"""

    def test_returns_dict_of_feature_states(self):
        """Returns Dict[node_id → state_dict]"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        result = session.get_effective_feature_inputs()

        assert isinstance(result, dict)
        assert "test_feature" in result
        assert isinstance(result["test_feature"], dict)
        assert result["test_feature"]["node_id"] == "test_feature"

    def test_feature_only_returned(self):
        """Only FEATURE node types included in result"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        session.build_effective_evidence("context_node", 0.7, 0.85)
        session.build_effective_evidence("pattern_node", 0.6, 0.75)

        result = session.get_effective_feature_inputs()

        # Only test_feature should be in result
        assert "test_feature" in result
        assert "context_node" not in result
        assert "pattern_node" not in result

    def test_present_polarity_semantics(self):
        """PRESENT polarity: activation = effective_activation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        result = session.get_effective_feature_inputs()

        state = result["test_feature"]
        assert state["activation"] == 0.8  # Preserves effective activation
        assert state["confidence"] == 0.9  # Preserves effective confidence
        assert state["metadata"]["effective_polarity"] == "present"

    def test_absent_polarity_semantics(self):
        """ABSENT polarity: activation = 0.0 (confirmed absence)"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Create ABSENT evidence
        session.session_evidence["test_feature"] = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.2,
            confidence=0.85,
            polarity=EvidencePolarity.ABSENT,
            updated_iteration=1,
        )
        session.build_effective_evidence("test_feature", None, None)

        result = session.get_effective_feature_inputs()
        state = result["test_feature"]

        # ABSENT means 0 activation (confirmed), but keep confidence
        assert state["activation"] == 0.0
        assert state["confidence"] == 0.85
        assert state["metadata"]["effective_polarity"] == "absent"

    def test_unknown_polarity_semantics(self):
        """UNKNOWN polarity: activation = 0.0, confidence = 0.0"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # No evidence at all
        result = session.get_effective_feature_inputs()

        # test_feature not in result (no effective evidence)
        assert "test_feature" not in result

    def test_conflict_metadata_preserved(self):
        """Conflict metadata preserved in output"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Create conflict: parser PRESENT, session ABSENT
        session.session_evidence["test_feature"] = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.2,
            confidence=0.9,
            polarity=EvidencePolarity.ABSENT,
            updated_iteration=1,
        )
        session.build_effective_evidence("test_feature", 0.8, 0.9)

        result = session.get_effective_feature_inputs()
        state = result["test_feature"]

        assert state["metadata"]["effective_evidence_conflict"] == True
        assert "sources" in state["metadata"]

    def test_dominant_source_in_metadata(self):
        """Dominant source preserved in metadata"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        result = session.get_effective_feature_inputs()

        state = result["test_feature"]
        assert state["metadata"]["dominant_source"] == "parser"

    def test_include_base_states_true_overlays_effective(self):
        """include_base_states=True: effective evidence overlays base state"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Initialize base state
        session.initialize_node("test_feature")
        base_state = session.activations["test_feature"]
        base_state.activation = 0.5
        base_state.confidence = 0.6

        # Add effective evidence
        session.build_effective_evidence("test_feature", 0.8, 0.9)

        # With include_base_states=True, effective should override base
        result = session.get_effective_feature_inputs(include_base_states=True)
        state = result["test_feature"]

        assert state["activation"] == 0.8  # From effective, not base
        assert state["confidence"] == 0.9  # From effective, not base

    def test_include_base_states_false_only_effective(self):
        """include_base_states=False: return only nodes with effective evidence"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Add base state but no effective evidence
        session.initialize_node("test_feature")
        base_state = session.activations["test_feature"]
        base_state.activation = 0.5
        base_state.confidence = 0.6

        # Without effective evidence, should not appear with include_base_states=False
        result = session.get_effective_feature_inputs(include_base_states=False)
        assert "test_feature" not in result

        # Now add effective evidence
        session.build_effective_evidence("test_feature", 0.8, 0.9)
        result = session.get_effective_feature_inputs(include_base_states=False)

        assert "test_feature" in result
        assert result["test_feature"]["activation"] == 0.8

    def test_multiple_features_independent(self):
        """Multiple FEATURE nodes tracked independently"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.knowledge_nodes["feature2"] = KnowledgeNode(
            id="feature2", type=NodeType.FEATURE, label="Feature 2"
        )

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        session.build_effective_evidence("feature2", 0.7, 0.85)  # Higher to get PRESENT

        result = session.get_effective_feature_inputs()

        assert len(result) == 2
        assert result["test_feature"]["activation"] == 0.8
        assert result["feature2"]["activation"] == 0.7

    def test_result_is_safe_copy(self):
        """Result is safe copy - modifications don't affect session"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("test_feature", 0.8, 0.9)

        result1 = session.get_effective_feature_inputs()
        result2 = session.get_effective_feature_inputs()

        # Different dicts
        assert result1 is not result2
        # But same content
        assert result1["test_feature"]["activation"] == result2["test_feature"]["activation"]

        # Modifying result1 doesn't affect session
        result1.pop("test_feature")
        result_again = session.get_effective_feature_inputs()
        assert "test_feature" in result_again

    def test_base_states_copied_not_referenced(self):
        """Base states are copied, not referenced"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.initialize_node("test_feature")
        base_state = session.activations["test_feature"]
        base_state.activation = 0.5

        result = session.get_effective_feature_inputs(include_base_states=True)
        result_state = result["test_feature"]

        # Modifying result doesn't affect base
        result_state["activation"] = 0.1
        assert session.activations["test_feature"].activation == 0.5

    def test_original_effective_evidence_unchanged(self):
        """Calling adapter doesn't modify effective_evidence"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        original_eff = dict(session.effective_evidence)

        session.get_effective_feature_inputs()

        assert session.effective_evidence == original_eff

    def test_graph_state_unchanged(self):
        """Calling adapter doesn't modify GraphState"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        initial_nodes = dict(session.knowledge_nodes)

        session.get_effective_feature_inputs()

        assert session.knowledge_nodes == initial_nodes

    def test_pattern_evaluation_unchanged(self):
        """Calling adapter doesn't modify pattern evaluations"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        initial_patterns = dict(session.pattern_evaluations)

        session.get_effective_feature_inputs()

        assert session.pattern_evaluations == initial_patterns

    def test_session_isolation(self):
        """Two sessions have independent effective inputs"""
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        s1.build_effective_evidence("test_feature", 0.8, 0.9)
        s2.build_effective_evidence("test_feature", 0.3, 0.5)

        r1 = s1.get_effective_feature_inputs()
        r2 = s2.get_effective_feature_inputs()

        assert r1["test_feature"]["activation"] != r2["test_feature"]["activation"]

    def test_metadata_tracking_present(self):
        """Metadata correctly tracks effective evidence source"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        result = session.get_effective_feature_inputs()

        state = result["test_feature"]
        assert state["metadata"]["effective_evidence_source"] == True
        assert state["metadata"]["effective_polarity"] == "present"
        assert state["metadata"]["dominant_source"] == "parser"

    def test_reset_clears_inputs(self):
        """reset() clears effective inputs"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        assert len(session.get_effective_feature_inputs()) > 0

        session.reset()
        result = session.get_effective_feature_inputs()

        # After reset, no effective evidence
        assert "test_feature" not in result
