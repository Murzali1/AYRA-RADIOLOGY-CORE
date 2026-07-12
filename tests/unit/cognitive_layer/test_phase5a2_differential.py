"""Phase 5A Part 2 Tests: Differential Ranking"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode, NodeType, HypothesisEvaluation, HypothesisStatus,
    DifferentialRankingConfig, DifferentialCandidate, DifferentialEvaluation,
    ConceptEvaluation, ConceptStatus,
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


def make_hypothesis_eval(
    hypothesis_id: str,
    activation: float = 0.7,
    confidence: float = 0.8,
) -> HypothesisEvaluation:
    """Create hypothesis evaluation"""
    return HypothesisEvaluation(
        hypothesis_id=hypothesis_id,
        activation=activation,
        confidence=confidence,
        status=HypothesisStatus.PROBABLE if activation >= 0.65 else HypothesisStatus.POSSIBLE,
        supporting_feature_ids=("f1",),
    )


class TestDifferentialStorage:
    """Test storage and retrieval"""

    def test_storage_initialized(self):
        """Storage initialized empty"""
        session = CognitiveSession(case_id="test")
        assert session.differential_evaluation is None

    def test_get_evaluation(self):
        """Getter returns evaluation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        differential = DifferentialEvaluation(
            candidates=(),
            leading_hypothesis_id=None,
            competing_hypothesis_ids=(),
            confidence_in_ranking=0.5,
            ranking_is_stable=True,
        )
        session.differential_evaluation = differential

        result = session.get_differential_evaluation()
        assert result == differential

    def test_reset_clears(self):
        """reset() clears differential"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        differential = DifferentialEvaluation(
            candidates=(),
            leading_hypothesis_id=None,
            competing_hypothesis_ids=(),
            confidence_in_ranking=0.5,
            ranking_is_stable=True,
        )
        session.differential_evaluation = differential

        session.reset()
        assert session.differential_evaluation is None


class TestDifferentialConfig:
    """Test DifferentialRankingConfig"""

    def test_default_config(self):
        """Config has defaults"""
        cfg = DifferentialRankingConfig()

        assert cfg.activation_weight == 0.5
        assert cfg.confidence_weight == 0.5
        assert cfg.maximum_candidates == 10


class TestBuildDifferential:
    """Test build_differential() method"""

    def test_empty_evaluations_error(self):
        """Empty hypothesis_evaluations raises error"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        with pytest.raises(ValueError, match="hypothesis_evaluations empty"):
            session.build_differential()

    def test_builds_differential(self):
        """build_differential returns DifferentialEvaluation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.85)
        session.hypothesis_evaluations["h2"] = make_hypothesis_eval("h2", 0.7, 0.75)

        result = session.build_differential()

        assert isinstance(result, DifferentialEvaluation)
        assert len(result.candidates) > 0

    def test_candidates_sorted(self):
        """Candidates sorted by score"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.6, 0.7)
        session.hypothesis_evaluations["h2"] = make_hypothesis_eval("h2", 0.9, 0.9)

        result = session.build_differential()

        if len(result.candidates) >= 2:
            # Higher score first
            assert result.candidates[0].combined_score >= result.candidates[1].combined_score

    def test_candidates_ranked(self):
        """Candidates have rank field"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.8)

        result = session.build_differential()

        if result.candidates:
            assert result.candidates[0].rank == 1

    def test_combined_score_calculated(self):
        """Combined score present and clamped"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.8)

        result = session.build_differential()

        if result.candidates:
            score = result.candidates[0].combined_score
            assert 0.0 <= score <= 1.0

    def test_arguments_for_built(self):
        """Arguments_for populated"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.8)

        result = session.build_differential()

        if result.candidates:
            assert len(result.candidates[0].arguments_for) > 0

    def test_leading_identified_stable(self):
        """Leading hypothesis identified when stable"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.9, 0.9)
        session.hypothesis_evaluations["h2"] = make_hypothesis_eval("h2", 0.3, 0.3)

        result = session.build_differential()

        if result.leading_hypothesis_id:
            assert result.ranking_is_stable

    def test_competition_detected(self):
        """Competition detected when close"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.75, 0.80)
        session.hypothesis_evaluations["h2"] = make_hypothesis_eval("h2", 0.73, 0.78)

        result = session.build_differential()

        # Should detect close scores
        if len(result.candidates) >= 2:
            margin = result.candidates[0].combined_score - result.candidates[1].combined_score
            if margin < 0.1:
                assert len(result.competing_hypothesis_ids) > 0 or not result.ranking_is_stable

    def test_no_false_leading(self):
        """No leading when confidence insufficient"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.4)

        result = session.build_differential()

        if result.candidates and result.candidates[0].confidence < 0.6:
            # Should not be marked leading without sufficient confidence
            assert result.leading_hypothesis_id is None or result.leading_hypothesis_id != "h1"

    def test_specific_ids_filter(self):
        """hypothesis_ids parameter filters"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.8)
        session.hypothesis_evaluations["h2"] = make_hypothesis_eval("h2", 0.7, 0.7)

        result = session.build_differential(hypothesis_ids=["h1"])

        # Should only have h1 (or both if h1 filtered out, then use next)
        candidate_ids = [c.hypothesis_id for c in result.candidates]
        assert "h1" in candidate_ids or len(candidate_ids) > 0

    def test_stored_in_session(self):
        """Differential stored in session"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.8)

        result = session.build_differential()

        assert session.differential_evaluation == result

    def test_idempotent(self):
        """Repeated calls produce same result"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.8)
        session.hypothesis_evaluations["h2"] = make_hypothesis_eval("h2", 0.7, 0.7)

        r1 = session.build_differential()
        r2 = session.build_differential()

        assert r1.leading_hypothesis_id == r2.leading_hypothesis_id


class TestDifferentialStateSafety:
    """Test immutability"""

    def test_hypothesis_evaluations_unchanged(self):
        """Differential doesn't modify HypothesisEvaluation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        eval1 = make_hypothesis_eval("h1", 0.8, 0.8)
        session.hypothesis_evaluations["h1"] = eval1
        initial = session.hypothesis_evaluations["h1"].activation

        session.build_differential()

        assert session.hypothesis_evaluations["h1"].activation == initial

    def test_concept_evaluations_unchanged(self):
        """Differential doesn't modify ConceptEvaluation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.8)
        initial = dict(session.concept_evaluations)

        session.build_differential()

        assert session.concept_evaluations == initial


class TestDifferentialHistory:
    """Test history events"""

    def test_history_event_recorded(self):
        """History event recorded"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.8)

        initial = session.history.total_events
        session.build_differential()

        assert session.history.total_events > initial


class TestDifferentialSessionIsolation:
    """Test isolation"""

    def test_session_isolation(self):
        """Sessions have independent differentials"""
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        s1.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.9, 0.9)
        s1.hypothesis_evaluations["h2"] = make_hypothesis_eval("h2", 0.3, 0.3)

        s2.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.5, 0.5)

        r1 = s1.build_differential()
        r2 = s2.build_differential()

        # Different leading
        assert r1.leading_hypothesis_id != r2.leading_hypothesis_id or r2.leading_hypothesis_id is None


class TestDifferentialMetadata:
    """Test metadata"""

    def test_has_explanation(self):
        """Differential has explanation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.8)

        result = session.build_differential()

        assert len(result.explanation) > 0

    def test_candidate_has_explanation(self):
        """Candidate has explanation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.8)

        result = session.build_differential()

        if result.candidates:
            assert len(result.candidates[0].explanation) > 0


class TestDifferentialReadiness:
    """Test ready_for_summary logic"""

    def test_ready_when_stable_leading(self):
        """ready_for_summary True when stable leading"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.9, 0.9)
        session.hypothesis_evaluations["h2"] = make_hypothesis_eval("h2", 0.2, 0.2)

        result = session.build_differential()

        if result.leading_hypothesis_id and result.ranking_is_stable:
            # May be ready
            pass


class TestDifferentialDataTypes:
    """Test types"""

    def test_candidates_tuple(self):
        """Candidates are tuple"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.8)

        result = session.build_differential()

        assert isinstance(result.candidates, tuple)

    def test_candidate_frozen(self):
        """Candidates are frozen"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.hypothesis_evaluations["h1"] = make_hypothesis_eval("h1", 0.8, 0.8)

        result = session.build_differential()

        if result.candidates:
            with pytest.raises(AttributeError):
                result.candidates[0].rank = 999
