"""
Phase 3A-B Core: Evidence Group Tests

Tests for ANY/ALL/AT_LEAST semantics with group-based concept evaluation.
20+ tests covering:
  - ANY group logic (at least 1 match required)
  - ALL group logic (all matches required)
  - AT_LEAST group logic (N matches required)
  - Mixed group scenarios
  - Polarity handling (PRESENT/ABSENT)
  - Confidence calculation
  - Backward compatibility (flat evidence)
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
    EvidencePolarity,
    ConceptStatus,
    PatternEvaluation,
    PatternStatus,
    NodeActivationState,
    ContextFact,
)


def make_pattern_eval(pattern_id: str, status: PatternStatus, activation: float) -> PatternEvaluation:
    """Helper to create PatternEvaluation with defaults"""
    return PatternEvaluation(
        pattern_id=pattern_id,
        status=status,
        activation=activation,
        confidence=1.0 if activation > 0 else 0.0,
        required_score=activation,
        supporting_score=0.0,
        context_score=1.0,
        conflict_penalty=0.0,
        required_ratio=1.0 if activation > 0 else 0.0,
        matched_required_features=(),
        missing_required_features=(),
        matched_supporting_features=(),
        matched_conflicting_features=(),
    )


class TestANYGroupSemantics:
    """ANY group requires at least 1 match"""

    def test_any_group_first_option_active(self):
        """Test ANY: first option active satisfies group"""
        engine = ConceptEngine(ConceptEngineConfig())

        # Define concept with ANY group
        concept = ConceptDefinition(
            id="test_any_first",
            label="Test ANY First",
            description="Test",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="options",
                    mode=EvidenceGroupMode.ANY,
                    minimum_matches=1,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="pattern_a",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                            critical=True,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="pattern_b",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                    ),
                ),
            ),
        )

        engine.add_concept(concept)

        pattern_evals = {
            "pattern_a": make_pattern_eval("pattern_a", PatternStatus.ACTIVE, 0.9),
            "pattern_b": make_pattern_eval("pattern_b", PatternStatus.INACTIVE, 0.0),
        }

        result = engine.evaluate_concept(
            "test_any_first",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert result is not None
        assert result.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)
        assert result.required_ratio == 1.0  # ANY satisfied

    def test_any_group_second_option_active(self):
        """Test ANY: second option active satisfies group"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_any_second",
            label="Test ANY Second",
            description="Test",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="options",
                    mode=EvidenceGroupMode.ANY,
                    minimum_matches=1,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="pattern_a",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="pattern_b",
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

        pattern_evals = {
            "pattern_a": PatternEvaluation(
                id="pattern_a",
                status=PatternStatus.INACTIVE,
                activation=0.0,
                matched_features=(),
            ),
            "pattern_b": PatternEvaluation(
                id="pattern_b",
                status=PatternStatus.ACTIVE,
                activation=0.85,
                matched_features=(),
            ),
        }

        result = engine.evaluate_concept(
            "test_any_second",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert result is not None
        assert result.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)
        assert result.required_ratio == 1.0

    def test_any_group_none_active(self):
        """Test ANY: no options active fails group"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_any_none",
            label="Test ANY None",
            description="Test",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="options",
                    mode=EvidenceGroupMode.ANY,
                    minimum_matches=1,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="pattern_a",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                            critical=True,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="pattern_b",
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

        pattern_evals = {
            "pattern_a": PatternEvaluation(
                id="pattern_a",
                status=PatternStatus.INACTIVE,
                activation=0.0,
                matched_features=(),
            ),
            "pattern_b": PatternEvaluation(
                id="pattern_b",
                status=PatternStatus.INACTIVE,
                activation=0.0,
                matched_features=(),
            ),
        }

        result = engine.evaluate_concept(
            "test_any_none",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert result is not None
        assert result.status == ConceptStatus.INSUFFICIENT_DATA
        assert result.required_ratio == 0.0


class TestALLGroupSemantics:
    """ALL group requires all matches"""

    def test_all_group_both_active(self):
        """Test ALL: both options active satisfies group"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_all_both",
            label="Test ALL Both",
            description="Test",
            category=ConceptCategory.INTERSTITIAL_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="both_required",
                    mode=EvidenceGroupMode.ALL,
                    minimum_matches=2,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="feature_a",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                            critical=True,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="feature_b",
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

        node_states = {
            "feature_a": NodeActivationState(id="feature_a", activation=0.8, evidence=[]),
            "feature_b": NodeActivationState(id="feature_b", activation=0.7, evidence=[]),
        }

        result = engine.evaluate_concept(
            "test_all_both",
            pattern_evaluations={},
            node_states=node_states,
            context_facts=[],
        )

        assert result is not None
        assert result.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)
        # ALL group: 2 matched / 2 total = 1.0 ratio
        assert result.required_ratio == 1.0

    def test_all_group_one_missing(self):
        """Test ALL: one missing fails group"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_all_partial",
            label="Test ALL Partial",
            description="Test",
            category=ConceptCategory.INTERSTITIAL_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="both_required",
                    mode=EvidenceGroupMode.ALL,
                    minimum_matches=2,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="feature_a",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                            critical=True,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="feature_b",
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

        node_states = {
            "feature_a": NodeActivationState(id="feature_a", activation=0.8, evidence=[]),
            "feature_b": NodeActivationState(id="feature_b", activation=0.0, evidence=[]),
        }

        result = engine.evaluate_concept(
            "test_all_partial",
            pattern_evaluations={},
            node_states=node_states,
            context_facts=[],
        )

        assert result is not None
        assert result.status == ConceptStatus.INSUFFICIENT_DATA
        # ALL group: 1 matched / 2 total = 0.5 ratio
        assert result.required_ratio == 0.5


class TestATLEASTGroupSemantics:
    """AT_LEAST group requires N matches"""

    def test_at_least_meets_minimum(self):
        """Test AT_LEAST: matches equal minimum"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_atleast_min",
            label="Test AT_LEAST Min",
            description="Test",
            category=ConceptCategory.DISSEMINATION_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="at_least_two",
                    mode=EvidenceGroupMode.AT_LEAST,
                    minimum_matches=2,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="feature_a",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="feature_b",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="feature_c",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                    ),
                ),
            ),
        )

        engine.add_concept(concept)

        node_states = {
            "feature_a": NodeActivationState(id="feature_a", activation=0.8, evidence=[]),
            "feature_b": NodeActivationState(id="feature_b", activation=0.7, evidence=[]),
            "feature_c": NodeActivationState(id="feature_c", activation=0.0, evidence=[]),
        }

        result = engine.evaluate_concept(
            "test_atleast_min",
            pattern_evaluations={},
            node_states=node_states,
            context_facts=[],
        )

        assert result is not None
        assert result.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)
        # AT_LEAST: min(2/2, 1.0) = 1.0
        assert result.required_ratio == 1.0

    def test_at_least_below_minimum(self):
        """Test AT_LEAST: matches below minimum"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_atleast_below",
            label="Test AT_LEAST Below",
            description="Test",
            category=ConceptCategory.DISSEMINATION_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="at_least_two",
                    mode=EvidenceGroupMode.AT_LEAST,
                    minimum_matches=2,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="feature_a",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="feature_b",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="feature_c",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                    ),
                ),
            ),
        )

        engine.add_concept(concept)

        node_states = {
            "feature_a": NodeActivationState(id="feature_a", activation=0.8, evidence=[]),
            "feature_b": NodeActivationState(id="feature_b", activation=0.0, evidence=[]),
            "feature_c": NodeActivationState(id="feature_c", activation=0.0, evidence=[]),
        }

        result = engine.evaluate_concept(
            "test_atleast_below",
            pattern_evaluations={},
            node_states=node_states,
            context_facts=[],
        )

        assert result is not None
        assert result.status == ConceptStatus.INSUFFICIENT_DATA
        # AT_LEAST: min(1/2, 1.0) = 0.5
        assert result.required_ratio == 0.5


class TestPatternStatusMultipliers:
    """Pattern status affects evidence activation"""

    def test_active_pattern_full_contribution(self):
        """Test ACTIVE pattern: 1.0 multiplier"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_active_pattern",
            label="Test Active Pattern",
            description="Test",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="pattern_req",
                    mode=EvidenceGroupMode.ANY,
                    minimum_matches=1,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="test_pattern",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.8,  # Threshold
                            critical=True,
                        ),
                    ),
                ),
            ),
        )

        engine.add_concept(concept)

        # ACTIVE pattern: 0.93 × 1.0 = 0.93 (meets threshold 0.8)
        pattern_evals = {
            "test_pattern": PatternEvaluation(
                id="test_pattern",
                status=PatternStatus.ACTIVE,
                activation=0.93,
                matched_features=(),
            ),
        }

        result = engine.evaluate_concept(
            "test_active_pattern",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert result is not None
        assert result.status != ConceptStatus.INSUFFICIENT_DATA

    def test_probable_pattern_reduced_contribution(self):
        """Test PROBABLE pattern: 0.8 multiplier"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_probable_pattern",
            label="Test Probable Pattern",
            description="Test",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="pattern_req",
                    mode=EvidenceGroupMode.ANY,
                    minimum_matches=1,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="test_pattern",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.8,  # Threshold
                            critical=True,
                        ),
                    ),
                ),
            ),
        )

        engine.add_concept(concept)

        # PROBABLE pattern: 0.93 × 0.8 = 0.744 (below threshold 0.8)
        pattern_evals = {
            "test_pattern": PatternEvaluation(
                id="test_pattern",
                status=PatternStatus.PROBABLE,
                activation=0.93,
                matched_features=(),
            ),
        }

        result = engine.evaluate_concept(
            "test_probable_pattern",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert result is not None
        assert result.status == ConceptStatus.INSUFFICIENT_DATA


class TestPolarityHandling:
    """PRESENT/ABSENT polarity semantics"""

    def test_present_polarity_matches(self):
        """Test PRESENT: activation > 0 matches"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_present",
            label="Test Present",
            description="Test",
            category=ConceptCategory.ALVEOLAR_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="present_req",
                    mode=EvidenceGroupMode.ALL,
                    minimum_matches=1,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="feature_a",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.1,
                            polarity=EvidencePolarity.PRESENT,
                            critical=True,
                        ),
                    ),
                ),
            ),
        )

        engine.add_concept(concept)

        node_states = {
            "feature_a": NodeActivationState(id="feature_a", activation=0.5, evidence=[]),
        }

        result = engine.evaluate_concept(
            "test_present",
            pattern_evaluations={},
            node_states=node_states,
            context_facts=[],
        )

        assert result is not None
        assert result.status != ConceptStatus.INSUFFICIENT_DATA

    def test_absent_polarity_matches(self):
        """Test ABSENT: activation < 0.1 matches"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_absent",
            label="Test Absent",
            description="Test",
            category=ConceptCategory.ALVEOLAR_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="absent_req",
                    mode=EvidenceGroupMode.ALL,
                    minimum_matches=1,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="feature_a",
                            source_type="FEATURE",
                            weight=1.0,
                            minimum_activation=0.0,
                            polarity=EvidencePolarity.ABSENT,
                            critical=True,
                        ),
                    ),
                ),
            ),
        )

        engine.add_concept(concept)

        node_states = {
            "feature_a": NodeActivationState(id="feature_a", activation=0.0, evidence=[]),
        }

        result = engine.evaluate_concept(
            "test_absent",
            pattern_evaluations={},
            node_states=node_states,
            context_facts=[],
        )

        assert result is not None
        assert result.status != ConceptStatus.INSUFFICIENT_DATA


class TestConfidenceCalculation:
    """Confidence vs activation separation"""

    def test_high_activation_low_confidence(self):
        """High activation + incomplete evidence = lower confidence"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_conf_high_act_low_conf",
            label="Test High Activation Low Confidence",
            description="Test",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="markers",
                    mode=EvidenceGroupMode.ANY,
                    minimum_matches=1,
                    critical=True,
                    weight=1.0,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="pattern_a",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="pattern_b",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                    ),
                ),
            ),
            supporting_evidence=(
                ConceptEvidenceRequirement(
                    source_id="feature_1",
                    source_type="FEATURE",
                    weight=0.5,
                    minimum_activation=0.3,
                ),
                ConceptEvidenceRequirement(
                    source_id="feature_2",
                    source_type="FEATURE",
                    weight=0.5,
                    minimum_activation=0.3,
                ),
            ),
        )

        engine.add_concept(concept)

        pattern_evals = {
            "pattern_a": PatternEvaluation(
                id="pattern_a",
                status=PatternStatus.ACTIVE,
                activation=0.95,
                matched_features=(),
            ),
            "pattern_b": PatternEvaluation(
                id="pattern_b",
                status=PatternStatus.INACTIVE,
                activation=0.0,
                matched_features=(),
            ),
        }

        node_states = {
            "feature_1": NodeActivationState(id="feature_1", activation=0.0, evidence=[]),
            # feature_2 not in node_states - simulates missing evidence
        }

        result = engine.evaluate_concept(
            "test_conf_high_act_low_conf",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        assert result is not None
        # Activation should be relatively high (pattern matched)
        assert result.activation > 0.5
        # Confidence should be lower (missing supporting evidence)
        assert result.confidence < 1.0


class TestBackwardCompatibility:
    """Legacy flat evidence still works"""

    def test_legacy_flat_evidence_evaluated(self):
        """Test that old flat evidence lists are still evaluated"""
        engine = ConceptEngine(ConceptEngineConfig())

        # Old-style concept without groups
        concept = ConceptDefinition(
            id="test_legacy",
            label="Test Legacy",
            description="Test",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(
                ConceptEvidenceRequirement(
                    source_id="pattern_a",
                    source_type="PATTERN",
                    weight=1.0,
                    minimum_activation=0.5,
                    critical=True,
                ),
            ),
            required_groups=(),  # No groups
        )

        engine.add_concept(concept)

        pattern_evals = {
            "pattern_a": PatternEvaluation(
                id="pattern_a",
                status=PatternStatus.ACTIVE,
                activation=0.8,
                matched_features=(),
            ),
        }

        result = engine.evaluate_concept(
            "test_legacy",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert result is not None
        assert result.status != ConceptStatus.INSUFFICIENT_DATA


class TestGraphStateImmutability:
    """ConceptEngine doesn't mutate GraphState"""

    def test_no_side_effects_on_evaluation(self):
        """Evaluation doesn't modify input state"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_immut",
            label="Test Immutable",
            description="Test",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="test",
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

        pattern_evals = {
            "p1": PatternEvaluation(
                id="p1",
                status=PatternStatus.ACTIVE,
                activation=0.8,
                matched_features=(),
            ),
        }

        pattern_evals_copy = dict(pattern_evals)

        # Evaluate
        engine.evaluate_concept(
            "test_immut",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        # Verify not mutated
        assert pattern_evals == pattern_evals_copy


class TestMultipleGroups:
    """Multiple required groups (ALL satisfied = full ratio)"""

    def test_two_required_groups_both_satisfied(self):
        """Test two required groups both satisfied"""
        engine = ConceptEngine(ConceptEngineConfig())

        concept = ConceptDefinition(
            id="test_two_groups",
            label="Test Two Groups",
            description="Test",
            category=ConceptCategory.INTERSTITIAL_PROCESS,
            required_evidence=(),
            required_groups=(
                ConceptEvidenceGroup(
                    id="group_a",
                    mode=EvidenceGroupMode.ANY,
                    minimum_matches=1,
                    critical=False,
                    weight=0.5,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="p1",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                    ),
                ),
                ConceptEvidenceGroup(
                    id="group_b",
                    mode=EvidenceGroupMode.ANY,
                    minimum_matches=1,
                    critical=False,
                    weight=0.5,
                    evidence=(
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

        pattern_evals = {
            "p1": PatternEvaluation(
                id="p1",
                status=PatternStatus.ACTIVE,
                activation=0.8,
                matched_features=(),
            ),
            "p2": PatternEvaluation(
                id="p2",
                status=PatternStatus.ACTIVE,
                activation=0.75,
                matched_features=(),
            ),
        }

        result = engine.evaluate_concept(
            "test_two_groups",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert result is not None
        # Both groups satisfied: 2/2 = 1.0
        assert result.required_ratio == 1.0
        assert result.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)
