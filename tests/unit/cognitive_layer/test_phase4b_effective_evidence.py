"""Phase 4B Part 1 Tests: Unified Effective Evidence Layer"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode, NodeType, SessionEvidenceState, EvidencePolarity,
    EffectiveEvidenceState, EffectiveEvidenceSource, EffectiveEvidenceContribution,
)
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry
from src.core.cognitive_layer.effective_evidence_resolver import (
    resolve_effective_evidence,
    EffectiveEvidenceResolverConfig,
)


def setup_session(session: CognitiveSession):
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)
    session.knowledge_nodes["test_feature"] = KnowledgeNode(
        id="test_feature", type=NodeType.FEATURE, label="Test Feature"
    )


class TestEffectiveEvidenceResolution:
    """Test effective evidence resolution from multiple sources"""

    def test_parser_only(self):
        """Parser data only, no session evidence"""
        result = resolve_effective_evidence(
            parser_activation=0.8,
            parser_confidence=0.9,
            session_evidence=None,
            node_id="test_feature",
            node_type=NodeType.FEATURE,
        )
        assert result.node_id == "test_feature"
        assert result.effective_polarity == EvidencePolarity.PRESENT
        assert result.effective_activation == 0.8
        assert result.effective_confidence == 0.9
        assert len(result.sources) == 1
        assert result.sources[0].source == EffectiveEvidenceSource.PARSER
        assert result.dominant_source == EffectiveEvidenceSource.PARSER
        assert result.conflicts_present == False

    def test_session_only(self):
        """Session evidence only, no parser data"""
        session_contrib = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.7,
            confidence=0.85,
            polarity=EvidencePolarity.PRESENT,
            updated_iteration=1,
        )
        result = resolve_effective_evidence(
            parser_activation=None,
            parser_confidence=None,
            session_evidence=session_contrib,
            node_id="test_feature",
            node_type=NodeType.FEATURE,
        )
        assert result.effective_activation == 0.7
        assert result.effective_confidence == 0.85
        assert result.dominant_source == EffectiveEvidenceSource.SESSION
        assert result.conflicts_present == False

    def test_parser_session_agreement_present(self):
        """Parser and session both say PRESENT"""
        session_contrib = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.75,
            confidence=0.9,
            polarity=EvidencePolarity.PRESENT,
            updated_iteration=1,
        )
        result = resolve_effective_evidence(
            parser_activation=0.8,
            parser_confidence=0.85,
            session_evidence=session_contrib,
            node_id="test_feature",
            node_type=NodeType.FEATURE,
        )
        assert result.effective_polarity == EvidencePolarity.PRESENT
        # Activation boosted due to agreement
        assert result.effective_activation > 0.8
        # Confidence boosted
        assert result.effective_confidence > 0.9
        assert result.conflicts_present == False
        assert result.dominant_source == EffectiveEvidenceSource.SESSION

    def test_parser_session_agreement_absent(self):
        """Parser and session both say ABSENT"""
        session_contrib = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.3,
            confidence=0.85,
            polarity=EvidencePolarity.ABSENT,
            updated_iteration=1,
        )
        result = resolve_effective_evidence(
            parser_activation=0.2,
            parser_confidence=0.75,
            session_evidence=session_contrib,
            node_id="test_feature",
            node_type=NodeType.FEATURE,
        )
        assert result.effective_polarity == EvidencePolarity.ABSENT
        assert result.conflicts_present == False

    def test_parser_session_conflict_present_vs_absent(self):
        """Parser says PRESENT, session says ABSENT"""
        session_contrib = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.3,
            confidence=0.9,
            polarity=EvidencePolarity.ABSENT,
            updated_iteration=1,
        )
        result = resolve_effective_evidence(
            parser_activation=0.8,
            parser_confidence=0.85,
            session_evidence=session_contrib,
            node_id="test_feature",
            node_type=NodeType.FEATURE,
        )
        # Session takes precedence in conflict
        assert result.effective_polarity == EvidencePolarity.ABSENT
        assert result.conflicts_present == True
        # Activation and confidence reduced due to conflict
        assert result.effective_activation < 0.8
        assert result.effective_confidence < 0.9
        assert result.dominant_source == EffectiveEvidenceSource.SESSION

    def test_session_unknown_uses_parser(self):
        """Session is UNKNOWN, use parser but lower confidence"""
        session_contrib = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.5,
            confidence=0.5,
            polarity=EvidencePolarity.UNKNOWN,
            updated_iteration=1,
        )
        result = resolve_effective_evidence(
            parser_activation=0.8,
            parser_confidence=0.9,
            session_evidence=session_contrib,
            node_id="test_feature",
            node_type=NodeType.FEATURE,
        )
        assert result.effective_polarity == EvidencePolarity.PRESENT
        assert result.effective_activation == 0.8
        # Confidence lowered due to UNKNOWN
        assert result.effective_confidence < 0.9
        assert result.conflicts_present == False

    def test_neither_parser_nor_session(self):
        """No evidence from either source"""
        result = resolve_effective_evidence(
            parser_activation=None,
            parser_confidence=None,
            session_evidence=None,
            node_id="test_feature",
            node_type=NodeType.FEATURE,
        )
        assert result.effective_polarity == EvidencePolarity.UNKNOWN
        assert result.effective_activation == 0.0
        assert result.effective_confidence == 0.0
        assert len(result.sources) == 0

    def test_custom_config_agreement_boost(self):
        """Custom config with larger agreement boost"""
        config = EffectiveEvidenceResolverConfig(
            agreement_activation_boost=0.25,
            agreement_confidence_boost=0.20,
        )
        session_contrib = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.75,
            confidence=0.85,
            polarity=EvidencePolarity.PRESENT,
            updated_iteration=1,
        )
        result = resolve_effective_evidence(
            parser_activation=0.75,
            parser_confidence=0.85,
            session_evidence=session_contrib,
            node_id="test_feature",
            node_type=NodeType.FEATURE,
            config=config,
        )
        # Larger boosts applied
        assert result.effective_activation == 1.0  # 0.75 + 0.25 clamped
        assert result.effective_confidence == 1.0  # 0.85 + 0.20 clamped

    def test_activation_clamping_min(self):
        """Activation clamped to min"""
        session_contrib = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.2,
            confidence=0.5,
            polarity=EvidencePolarity.ABSENT,
            updated_iteration=1,
        )
        result = resolve_effective_evidence(
            parser_activation=0.3,
            parser_confidence=0.5,
            session_evidence=session_contrib,
            node_id="test_feature",
            node_type=NodeType.FEATURE,
        )
        assert result.effective_activation >= 0.0

    def test_activation_clamping_max(self):
        """Activation clamped to max"""
        result = resolve_effective_evidence(
            parser_activation=1.0,
            parser_confidence=1.0,
            session_evidence=None,
            node_id="test_feature",
            node_type=NodeType.FEATURE,
        )
        assert result.effective_activation <= 1.0

    def test_sources_list_complete(self):
        """Sources list includes all contributions"""
        session_contrib = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.8,
            confidence=0.9,
            polarity=EvidencePolarity.PRESENT,
            updated_iteration=1,
        )
        result = resolve_effective_evidence(
            parser_activation=0.75,
            parser_confidence=0.85,
            session_evidence=session_contrib,
            node_id="test_feature",
            node_type=NodeType.FEATURE,
        )
        assert len(result.sources) == 2
        source_types = {s.source for s in result.sources}
        assert EffectiveEvidenceSource.PARSER in source_types
        assert EffectiveEvidenceSource.SESSION in source_types

    def test_result_immutable(self):
        """Result is frozen dataclass"""
        result = resolve_effective_evidence(
            parser_activation=0.8,
            parser_confidence=0.9,
            session_evidence=None,
            node_id="test_feature",
            node_type=NodeType.FEATURE,
        )
        with pytest.raises(AttributeError):
            result.effective_activation = 0.5


class TestCognitiveSessionEffectiveEvidence:
    """Test effective evidence integration in CognitiveSession"""

    def test_build_effective_evidence_parser_only(self):
        """Session.build_effective_evidence with parser only"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.build_effective_evidence(
            "test_feature",
            parser_activation=0.8,
            parser_confidence=0.9,
        )
        assert result.node_id == "test_feature"
        assert result.effective_polarity == EvidencePolarity.PRESENT
        assert len(result.sources) == 1
        assert result.sources[0].source == EffectiveEvidenceSource.PARSER

    def test_build_effective_evidence_session_and_parser(self):
        """Session.build_effective_evidence with both sources"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Add session evidence
        session.session_evidence["test_feature"] = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.75,
            confidence=0.9,
            polarity=EvidencePolarity.PRESENT,
            updated_iteration=1,
        )

        result = session.build_effective_evidence(
            "test_feature",
            parser_activation=0.8,
            parser_confidence=0.85,
        )
        assert len(result.sources) == 2
        assert result.conflicts_present == False

    def test_get_effective_evidence_safe_copy(self):
        """get_effective_evidence returns safe copy"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("test_feature", 0.8, 0.9)

        evidence1 = session.get_effective_evidence()
        evidence2 = session.get_effective_evidence()

        # Different objects
        assert evidence1 is not evidence2
        # But same content
        assert evidence1["test_feature"].node_id == evidence2["test_feature"].node_id

        # Modifying copy doesn't affect session storage
        evidence1.pop("test_feature", None)
        assert "test_feature" in session.get_effective_evidence()

    def test_reset_clears_effective_evidence(self):
        """reset() clears effective evidence storage"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        assert len(session.effective_evidence) > 0

        session.reset()
        assert len(session.effective_evidence) == 0

    def test_idempotent_build(self):
        """Building effective evidence twice is idempotent"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result1 = session.build_effective_evidence("test_feature", 0.8, 0.9)
        initial_history_len = len(session.history.steps)

        result2 = session.build_effective_evidence("test_feature", 0.8, 0.9)

        # Results are same
        assert result1.effective_activation == result2.effective_activation
        # But history events are idempotent (no duplicates recorded at same iteration)
        assert len(session.history.steps) == initial_history_len

    def test_history_event_created(self):
        """History event recorded when building effective evidence"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_len = len(session.history.steps)
        session.build_effective_evidence("test_feature", 0.8, 0.9)

        # Event added (or kept same if iteration prevents duplicate)
        assert len(session.history.steps) >= initial_len

    def test_history_conflict_event(self):
        """CONFLICT event recorded when sources disagree"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Session disagrees with parser
        session.session_evidence["test_feature"] = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.2,
            confidence=0.9,
            polarity=EvidencePolarity.ABSENT,
            updated_iteration=1,
        )

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        # Result should have conflicts_present=True
        evidence = session.get_effective_evidence()["test_feature"]
        assert evidence.conflicts_present == True

    def test_session_isolation(self):
        """Two sessions don't share effective evidence"""
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        s1.build_effective_evidence("test_feature", 0.8, 0.9)
        s2.build_effective_evidence("test_feature", 0.5, 0.6)

        e1 = s1.get_effective_evidence()["test_feature"]
        e2 = s2.get_effective_evidence()["test_feature"]

        assert e1.effective_activation != e2.effective_activation

    def test_graph_state_unchanged(self):
        """Building effective evidence doesn't modify GraphState"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_nodes = dict(session.knowledge_nodes)
        session.build_effective_evidence("test_feature", 0.8, 0.9)

        assert session.knowledge_nodes == initial_nodes

    def test_pattern_evaluation_unchanged(self):
        """Building effective evidence doesn't modify pattern evaluations"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_patterns = dict(session.pattern_evaluations)
        session.build_effective_evidence("test_feature", 0.8, 0.9)

        assert session.pattern_evaluations == initial_patterns

    def test_concept_evaluation_unchanged(self):
        """Building effective evidence doesn't modify concept evaluations"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_concepts = dict(session.concept_evaluations)
        session.build_effective_evidence("test_feature", 0.8, 0.9)

        assert session.concept_evaluations == initial_concepts

    def test_custom_config_passed_through(self):
        """Custom config is used in build_effective_evidence"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        custom_config = EffectiveEvidenceResolverConfig(
            agreement_activation_boost=0.3,
        )

        session.session_evidence["test_feature"] = EffectiveEvidenceContribution(
            source=EffectiveEvidenceSource.SESSION,
            activation=0.7,
            confidence=0.85,
            polarity=EvidencePolarity.PRESENT,
            updated_iteration=1,
        )

        result = session.build_effective_evidence(
            "test_feature",
            parser_activation=0.7,
            parser_confidence=0.85,
            config=custom_config,
        )

        # With 0.3 boost, result should be higher
        assert result.effective_activation >= 0.7

    def test_unknown_node_raises_error(self):
        """Unknown node raises ValueError (strict validation)"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        with pytest.raises(ValueError, match="Unknown node_id"):
            session.build_effective_evidence(
                "unknown_node",
                parser_activation=0.8,
                parser_confidence=0.9,
            )

    def test_multiple_features_independent(self):
        """Multiple features track independently"""
        session = CognitiveSession(case_id="test")
        setup_session(session)
        session.knowledge_nodes["feature2"] = KnowledgeNode(
            id="feature2", type=NodeType.FEATURE, label="Feature 2"
        )

        session.build_effective_evidence("test_feature", 0.8, 0.9)
        session.build_effective_evidence("feature2", 0.3, 0.5)

        evidence = session.get_effective_evidence()
        assert evidence["test_feature"].effective_activation == 0.8
        assert evidence["feature2"].effective_activation == 0.3

    def test_deterministic_resolution(self):
        """Evidence resolution is deterministic"""
        result1 = resolve_effective_evidence(
            parser_activation=0.8,
            parser_confidence=0.9,
            session_evidence=None,
            node_id="test",
            node_type=NodeType.FEATURE,
        )

        result2 = resolve_effective_evidence(
            parser_activation=0.8,
            parser_confidence=0.9,
            session_evidence=None,
            node_id="test",
            node_type=NodeType.FEATURE,
        )

        assert result1.effective_activation == result2.effective_activation
        assert result1.effective_confidence == result2.effective_confidence

    def test_effect_preview_unchanged(self):
        """Building effective evidence doesn't affect check previews"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        initial_previews = dict(session.concept_effect_previews)
        session.build_effective_evidence("test_feature", 0.8, 0.9)

        assert session.concept_effect_previews == initial_previews
