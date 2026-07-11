"""
Phase 3A-B Core: Minimal Evidence Group Tests

Core tests for ANY/ALL/AT_LEAST semantics.
"""

import pytest
from src.core.cognitive_layer import (
    ConceptEngine,
    ConceptEngineConfig,
    ConceptDefinition,
    ConceptEvidenceRequirement,
    ConceptEvidenceGroup,
    ConceptCategory,
    EvidenceGroupMode,
    ConceptStatus,
    PatternEvaluation,
    PatternStatus,
    NodeActivationState,
)


def make_eval(p_id: str, status: PatternStatus, act: float) -> PatternEvaluation:
    """Helper: PatternEvaluation with defaults"""
    return PatternEvaluation(
        pattern_id=p_id,
        status=status,
        activation=act,
        confidence=1.0 if act > 0 else 0.0,
        required_score=act,
        supporting_score=0.0,
        context_score=1.0,
        conflict_penalty=0.0,
        required_ratio=1.0 if act > 0 else 0.0,
        matched_required_features=(),
        missing_required_features=(),
        matched_supporting_features=(),
        matched_conflicting_features=(),
    )


class TestANYGroupCore:
    """ANY group: at least 1 match required"""

    def test_any_first_active(self):
        """ANY: first option active → satisfied"""
        engine = ConceptEngine()
        concept = ConceptDefinition(
            id="test1",
            label="Test",
            description="",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="g1",
                    mode=EvidenceGroupMode.ANY,
                    minimum_matches=1,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="p1",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                            critical=True,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="p2",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                    ),
                ),
            ),
        )
        engine.add_concept(concept)

        result = engine.evaluate_concept(
            "test1",
            pattern_evaluations={
                "p1": make_eval("p1", PatternStatus.ACTIVE, 0.9),
                "p2": make_eval("p2", PatternStatus.INACTIVE, 0.0),
            },
            node_states={},
            context_facts=[],
        )

        assert result.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)
        assert result.required_ratio == 1.0

    def test_any_none_active(self):
        """ANY: no options active → not satisfied"""
        engine = ConceptEngine()
        concept = ConceptDefinition(
            id="test2",
            label="Test",
            description="",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="g1",
                    mode=EvidenceGroupMode.ANY,
                    minimum_matches=1,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="p1",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                            critical=True,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="p2",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                            critical=True,
                        ),
                    ),
                ),
            ),
        )
        engine.add_concept(concept)

        result = engine.evaluate_concept(
            "test2",
            pattern_evaluations={
                "p1": make_eval("p1", PatternStatus.INACTIVE, 0.0),
                "p2": make_eval("p2", PatternStatus.INACTIVE, 0.0),
            },
            node_states={},
            context_facts=[],
        )

        assert result.status == ConceptStatus.INSUFFICIENT_DATA
        assert result.required_ratio == 0.0


class TestALLGroupCore:
    """ALL group: all matches required"""

    def test_all_both_active(self):
        """ALL: both active → satisfied"""
        engine = ConceptEngine()
        concept = ConceptDefinition(
            id="test3",
            label="Test",
            description="",
            category=ConceptCategory.INTERSTITIAL_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="g1",
                    mode=EvidenceGroupMode.ALL,
                    minimum_matches=2,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="f1",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                            critical=True,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="f2",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                            critical=True,
                        ),
                    ),
                ),
            ),
        )
        engine.add_concept(concept)

        result = engine.evaluate_concept(
            "test3",
            pattern_evaluations={},
            node_states={
                "f1": NodeActivationState(node_id="f1", activation=0.8),
                "f2": NodeActivationState(node_id="f2", activation=0.7),
            },
            context_facts=[],
        )

        assert result.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)
        assert result.required_ratio == 1.0

    def test_all_one_missing(self):
        """ALL: one missing → not satisfied"""
        engine = ConceptEngine()
        concept = ConceptDefinition(
            id="test4",
            label="Test",
            description="",
            category=ConceptCategory.INTERSTITIAL_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="g1",
                    mode=EvidenceGroupMode.ALL,
                    minimum_matches=2,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="f1",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                            critical=True,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="f2",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                            critical=True,
                        ),
                    ),
                ),
            ),
        )
        engine.add_concept(concept)

        result = engine.evaluate_concept(
            "test4",
            pattern_evaluations={},
            node_states={
                "f1": NodeActivationState(node_id="f1", activation=0.8),
                "f2": NodeActivationState(node_id="f2", activation=0.0),
            },
            context_facts=[],
        )

        assert result.status == ConceptStatus.INSUFFICIENT_DATA
        # ALL group not satisfied (1/2 matched) → ratio 0.0
        assert result.required_ratio == 0.0


class TestATLEASTGroupCore:
    """AT_LEAST group: N matches required"""

    def test_atleast_meets(self):
        """AT_LEAST: matches >= minimum"""
        engine = ConceptEngine()
        concept = ConceptDefinition(
            id="test5",
            label="Test",
            description="",
            category=ConceptCategory.DISSEMINATION_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="g1",
                    mode=EvidenceGroupMode.AT_LEAST,
                    minimum_matches=2,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="f1",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="f2",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="f3",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                    ),
                ),
            ),
        )
        engine.add_concept(concept)

        result = engine.evaluate_concept(
            "test5",
            pattern_evaluations={},
            node_states={
                "f1": NodeActivationState(node_id="f1", activation=0.8),
                "f2": NodeActivationState(node_id="f2", activation=0.7),
                "f3": NodeActivationState(node_id="f3", activation=0.0),
            },
            context_facts=[],
        )

        assert result.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)
        assert result.required_ratio == 1.0


class TestBackwardCompat:
    """Legacy flat evidence still works"""

    def test_legacy_flat(self):
        """Old-style flat evidence still evaluated"""
        engine = ConceptEngine()
        concept = ConceptDefinition(
            id="test6",
            label="Test",
            description="",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(
                ConceptEvidenceRequirement(
                    source_id="p1",
                    source_type="PATTERN",
                    weight=1.0,
                    minimum_activation=0.5,
                    critical=True,
                ),
            ),
            required_groups=(),  # No groups
        )
        engine.add_concept(concept)

        result = engine.evaluate_concept(
            "test6",
            pattern_evaluations={
                "p1": make_eval("p1", PatternStatus.ACTIVE, 0.8),
            },
            node_states={},
            context_facts=[],
        )

        assert result.status != ConceptStatus.INSUFFICIENT_DATA


class TestImmutability:
    """ConceptEngine doesn't mutate input"""

    def test_no_mutations(self):
        """Evaluation doesn't mutate state"""
        engine = ConceptEngine()
        concept = ConceptDefinition(
            id="test7",
            label="Test",
            description="",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="g1",
                    mode=EvidenceGroupMode.ANY,
                    minimum_matches=1,
                    critical=False,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="p1",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                    ),
                ),
            ),
        )
        engine.add_concept(concept)

        evals = {"p1": make_eval("p1", PatternStatus.ACTIVE, 0.8)}
        evals_copy = dict(evals)

        engine.evaluate_concept(
            "test7",
            pattern_evaluations=evals,
            node_states={},
            context_facts=[],
        )

        assert evals == evals_copy
