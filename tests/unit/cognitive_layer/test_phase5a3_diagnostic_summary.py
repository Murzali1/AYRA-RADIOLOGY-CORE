"""Phase 5A Part 3 Tests: Diagnostic Reasoning Summary"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode, NodeType, DiagnosticSummaryStatus, DiagnosticRecommendedAction,
    DiagnosticSummaryConfig, DiagnosticReasoningSummary,
    DifferentialCandidate, DifferentialEvaluation,
    HypothesisStatus, HypothesisEvaluation,
    ContradictionStatus, DetectedContradiction, ContradictionType, ContradictionSeverity,
    ReasoningDecisionType, ReasoningDecision,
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


def make_candidate(
    hypothesis_id: str,
    rank: int = 1,
    activation: float = 0.8,
    confidence: float = 0.8,
) -> DifferentialCandidate:
    """Create differential candidate"""
    return DifferentialCandidate(
        hypothesis_id=hypothesis_id,
        rank=rank,
        activation=activation,
        confidence=confidence,
        status=HypothesisStatus.PROBABLE,
        combined_score=0.8,
        supporting_feature_ids=("f1",),
    )


def make_differential(
    leading_id: str = "h1",
    competing_ids: tuple = (),
    ranking_is_stable: bool = True,
    ready_for_summary: bool = True,
) -> DifferentialEvaluation:
    """Create differential evaluation"""
    return DifferentialEvaluation(
        candidates=(
            make_candidate("h1", 1, 0.9, 0.9),
            make_candidate("h2", 2, 0.3, 0.3),
        ),
        leading_hypothesis_id=leading_id,
        competing_hypothesis_ids=competing_ids,
        confidence_in_ranking=0.85,
        ranking_is_stable=ranking_is_stable,
        ready_for_summary=ready_for_summary,
    )


class TestDiagnosticSummaryStorage:
    """Test storage and retrieval"""

    def test_storage_initialized(self):
        """Storage initialized empty"""
        session = CognitiveSession(case_id="test")
        assert session.diagnostic_reasoning_summary is None

    def test_get_summary(self):
        """Getter returns summary"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        summary = DiagnosticReasoningSummary(
            summary_status=DiagnosticSummaryStatus.LEADING_HYPOTHESIS_AVAILABLE,
            recommended_action=DiagnosticRecommendedAction.PRESENT_LEADING_HYPOTHESIS,
            leading_hypothesis_id="h1",
            alternative_hypothesis_ids=(),
            competing_hypothesis_ids=(),
            leading_confidence=0.9,
            ranking_confidence=0.85,
            ranking_is_stable=True,
            key_supporting_evidence=(),
            key_conflicting_evidence=(),
            missing_critical_evidence=(),
            unresolved_contradiction_ids=(),
            residual_uncertainty=(),
            recommended_next_check_id=None,
        )
        session.diagnostic_reasoning_summary = summary

        result = session.get_diagnostic_reasoning_summary()
        assert result == summary

    def test_reset_clears(self):
        """reset() clears summary"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        summary = DiagnosticReasoningSummary(
            summary_status=DiagnosticSummaryStatus.LEADING_HYPOTHESIS_AVAILABLE,
            recommended_action=DiagnosticRecommendedAction.PRESENT_LEADING_HYPOTHESIS,
            leading_hypothesis_id="h1",
            alternative_hypothesis_ids=(),
            competing_hypothesis_ids=(),
            leading_confidence=0.9,
            ranking_confidence=0.85,
            ranking_is_stable=True,
            key_supporting_evidence=(),
            key_conflicting_evidence=(),
            missing_critical_evidence=(),
            unresolved_contradiction_ids=(),
            residual_uncertainty=(),
            recommended_next_check_id=None,
        )
        session.diagnostic_reasoning_summary = summary

        session.reset()
        assert session.diagnostic_reasoning_summary is None


class TestDiagnosticSummaryConfig:
    """Test DiagnosticSummaryConfig"""

    def test_default_config(self):
        """Config has defaults"""
        cfg = DiagnosticSummaryConfig()

        assert cfg.maximum_alternatives == 5
        assert cfg.minimum_candidate_score == 0.15
        assert cfg.minimum_ranking_confidence == 0.5


class TestBuildDiagnosticSummary:
    """Test build_diagnostic_reasoning_summary() method"""

    def test_empty_differential_error(self):
        """Empty differential raises error"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        with pytest.raises(ValueError, match="differential_evaluation not available"):
            session.build_diagnostic_reasoning_summary()

    def test_builds_summary(self):
        """build_diagnostic_reasoning_summary returns summary"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential()

        result = session.build_diagnostic_reasoning_summary()

        assert isinstance(result, DiagnosticReasoningSummary)
        assert result.summary_status is not None

    def test_leading_status_stable(self):
        """Leading status when stable and ready"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential(
            leading_id="h1",
            ranking_is_stable=True,
            ready_for_summary=True,
        )

        result = session.build_diagnostic_reasoning_summary()

        assert result.summary_status == DiagnosticSummaryStatus.LEADING_HYPOTHESIS_AVAILABLE

    def test_competing_status(self):
        """Competing status when candidates close"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential(
            leading_id=None,
            competing_ids=("h1", "h2"),
            ranking_is_stable=False,
        )

        result = session.build_diagnostic_reasoning_summary()

        assert result.summary_status == DiagnosticSummaryStatus.COMPETING_HYPOTHESES

    def test_differential_only_status(self):
        """Differential only status"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential(
            leading_id=None,
            competing_ids=(),
            ranking_is_stable=False,
        )

        result = session.build_diagnostic_reasoning_summary()

        assert result.summary_status == DiagnosticSummaryStatus.DIFFERENTIAL_ONLY

    def test_insufficient_data_status(self):
        """Insufficient data status"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = DifferentialEvaluation(
            candidates=(
                make_candidate("h1", 1, 0.9, 0.9),
                make_candidate("h2", 2, 0.3, 0.3),
            ),
            leading_hypothesis_id=None,
            competing_hypothesis_ids=(),
            confidence_in_ranking=0.2,
            ranking_is_stable=False,
            ready_for_summary=False,
        )

        result = session.build_diagnostic_reasoning_summary()

        assert result.summary_status == DiagnosticSummaryStatus.INSUFFICIENT_DATA

    def test_blocked_by_contradiction_status(self):
        """Blocked by contradiction status"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential()

        # Add critical contradiction
        critical_contradiction = DetectedContradiction(
            id="c1",
            contradiction_type=ContradictionType.HYPOTHESIS_EVIDENCE_CONFLICT,
            severity=ContradictionSeverity.CRITICAL,
            left_entity_id="h1",
            right_entity_id="f1",
            status=ContradictionStatus.ACTIVE,
        )
        session.concept_contradictions["c1"] = critical_contradiction

        result = session.build_diagnostic_reasoning_summary()

        assert result.summary_status == DiagnosticSummaryStatus.BLOCKED_BY_CONTRADICTION

    def test_leading_action(self):
        """Action is PRESENT_LEADING when status LEADING_HYPOTHESIS_AVAILABLE"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential(
            leading_id="h1",
            ranking_is_stable=True,
            ready_for_summary=True,
        )

        result = session.build_diagnostic_reasoning_summary()

        assert result.recommended_action == DiagnosticRecommendedAction.PRESENT_LEADING_HYPOTHESIS

    def test_differential_action(self):
        """Action is PRESENT_DIFFERENTIAL when status DIFFERENTIAL_ONLY"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential(
            leading_id=None,
            competing_ids=(),
            ranking_is_stable=False,
        )

        result = session.build_diagnostic_reasoning_summary()

        assert result.recommended_action == DiagnosticRecommendedAction.PRESENT_DIFFERENTIAL

    def test_ask_question_action(self):
        """Action is ASK_NEXT_QUESTION when competing with focus"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential(
            leading_id=None,
            competing_ids=("h1", "h2"),
            ranking_is_stable=False,
        )

        # Set current focus
        session.working_memory.set_current_focus(focus_id="check1", focus_type="CHECK")

        result = session.build_diagnostic_reasoning_summary()

        assert result.recommended_action == DiagnosticRecommendedAction.ASK_NEXT_QUESTION

    def test_insufficient_data_action(self):
        """Action is REQUEST_ADDITIONAL_DATA when insufficient"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = DifferentialEvaluation(
            candidates=(
                make_candidate("h1", 1, 0.9, 0.9),
                make_candidate("h2", 2, 0.3, 0.3),
            ),
            leading_hypothesis_id=None,
            competing_hypothesis_ids=(),
            confidence_in_ranking=0.2,
            ranking_is_stable=False,
            ready_for_summary=False,
        )

        result = session.build_diagnostic_reasoning_summary()

        assert result.recommended_action == DiagnosticRecommendedAction.REQUEST_ADDITIONAL_DATA

    def test_review_contradiction_action(self):
        """Action is REVIEW_CONTRADICTION when blocked"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential()

        # Add critical contradiction
        critical_contradiction = DetectedContradiction(
            id="c1",
            contradiction_type=ContradictionType.HYPOTHESIS_EVIDENCE_CONFLICT,
            severity=ContradictionSeverity.CRITICAL,
            left_entity_id="h1",
            right_entity_id="f1",
            status=ContradictionStatus.ACTIVE,
        )
        session.concept_contradictions["c1"] = critical_contradiction

        result = session.build_diagnostic_reasoning_summary()

        assert result.recommended_action == DiagnosticRecommendedAction.REVIEW_CONTRADICTION

    def test_supporting_evidence_aggregated(self):
        """Supporting evidence aggregated from candidate"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        candidate = DifferentialCandidate(
            hypothesis_id="h1",
            rank=1,
            activation=0.8,
            confidence=0.8,
            status=HypothesisStatus.PROBABLE,
            combined_score=0.8,
            supporting_feature_ids=("f1", "f2"),
            supporting_concept_ids=("c1",),
        )
        session.differential_evaluation = DifferentialEvaluation(
            candidates=(candidate,),
            leading_hypothesis_id="h1",
            competing_hypothesis_ids=(),
            confidence_in_ranking=0.85,
            ranking_is_stable=True,
            ready_for_summary=True,
        )

        result = session.build_diagnostic_reasoning_summary()

        assert len(result.key_supporting_evidence) > 0

    def test_alternatives_extracted(self):
        """Alternative hypothesis IDs extracted"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = DifferentialEvaluation(
            candidates=(
                make_candidate("h1", 1, 0.9, 0.9),
                make_candidate("h2", 2, 0.7, 0.7),
                make_candidate("h3", 3, 0.5, 0.5),
            ),
            leading_hypothesis_id="h1",
            competing_hypothesis_ids=(),
            confidence_in_ranking=0.85,
            ranking_is_stable=True,
            ready_for_summary=True,
        )

        result = session.build_diagnostic_reasoning_summary()

        # Should have alternatives
        assert len(result.alternative_hypothesis_ids) > 0

    def test_max_alternatives_respected(self):
        """maximum_alternatives threshold respected"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        # Create many candidates
        candidates = [make_candidate(f"h{i}", i, 0.8 - i*0.1, 0.8 - i*0.1) for i in range(1, 8)]

        session.differential_evaluation = DifferentialEvaluation(
            candidates=tuple(candidates),
            leading_hypothesis_id="h1",
            competing_hypothesis_ids=(),
            confidence_in_ranking=0.85,
            ranking_is_stable=True,
            ready_for_summary=True,
        )

        session.diagnostic_summary_config.maximum_alternatives = 2

        result = session.build_diagnostic_reasoning_summary()

        # Should respect maximum_alternatives
        assert len(result.alternative_hypothesis_ids) <= 2

    def test_next_check_from_focus(self):
        """recommended_next_check_id from current focus"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential(
            leading_id=None,
            competing_ids=("h1", "h2"),
            ranking_is_stable=False,
        )

        # Set current focus
        session.working_memory.set_current_focus(focus_id="check1", focus_type="CHECK")

        result = session.build_diagnostic_reasoning_summary()

        assert result.recommended_next_check_id == "check1"

    def test_no_new_check_selection(self):
        """Method does NOT select new checks"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential(
            leading_id=None,
            competing_ids=("h1", "h2"),
            ranking_is_stable=False,
        )

        # No focus set
        result = session.build_diagnostic_reasoning_summary()

        assert result.recommended_next_check_id is None

    def test_stored_in_session(self):
        """Summary stored in session"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential()

        result = session.build_diagnostic_reasoning_summary()

        assert session.diagnostic_reasoning_summary == result

    def test_immutable_result(self):
        """Result is immutable"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential()

        result = session.build_diagnostic_reasoning_summary()

        with pytest.raises(AttributeError):
            result.summary_status = DiagnosticSummaryStatus.DIFFERENTIAL_ONLY

    def test_has_explanation(self):
        """Summary has explanation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential()

        result = session.build_diagnostic_reasoning_summary()

        assert len(result.explanation) > 0

    def test_differential_unchanged(self):
        """build_diagnostic_reasoning_summary doesn't modify differential"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        original = make_differential()
        session.differential_evaluation = original
        initial_status = original.ready_for_summary

        session.build_diagnostic_reasoning_summary()

        assert session.differential_evaluation.ready_for_summary == initial_status


class TestDiagnosticSummaryHistory:
    """Test history events"""

    def test_history_event_recorded(self):
        """History event recorded"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential()

        initial = session.history.total_events
        session.build_diagnostic_reasoning_summary()

        assert session.history.total_events > initial

    def test_status_specific_event(self):
        """Status-specific event recorded"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential(
            leading_id="h1",
            ranking_is_stable=True,
            ready_for_summary=True,
        )

        initial = session.history.total_events
        session.build_diagnostic_reasoning_summary()

        # Should record base event + leading event
        assert session.history.total_events > initial


class TestDiagnosticSummarySessionIsolation:
    """Test isolation"""

    def test_session_isolation(self):
        """Sessions have independent summaries"""
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        s1.differential_evaluation = make_differential(
            leading_id="h1",
            ranking_is_stable=True,
            ready_for_summary=True,
        )

        s2.differential_evaluation = make_differential(
            leading_id=None,
            competing_ids=("h1", "h2"),
            ranking_is_stable=False,
        )

        r1 = s1.build_diagnostic_reasoning_summary()
        r2 = s2.build_diagnostic_reasoning_summary()

        # Different statuses
        assert r1.summary_status != r2.summary_status


class TestDiagnosticSummaryMetadata:
    """Test metadata"""

    def test_has_explanation(self):
        """Summary has explanation"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential()

        result = session.build_diagnostic_reasoning_summary()

        assert len(result.explanation) > 0

    def test_leading_confidence_set(self):
        """leading_confidence set correctly"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential(
            leading_id="h1",
            ranking_is_stable=True,
            ready_for_summary=True,
        )

        result = session.build_diagnostic_reasoning_summary()

        assert result.leading_confidence > 0.0

    def test_ranking_confidence_set(self):
        """ranking_confidence set correctly"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        session.differential_evaluation = make_differential()

        result = session.build_diagnostic_reasoning_summary()

        assert result.ranking_confidence > 0.0
