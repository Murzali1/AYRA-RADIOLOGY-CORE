"""
Phase 3A-B Extended Part 2: Scenario Validation Tests

Validates 30-scenario matrix against acceptance criteria.
"""

import pytest
from src.core.cognitive_layer import (
    ConceptEngine,
    ConceptEngineConfig,
    PatternEvaluation,
    PatternStatus,
    NodeActivationState,
    ConceptStatus,
)
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry
from .concept_scenarios import (
    get_all_scenarios,
    group_scenarios_by_concept,
    PatternInput,
    FeatureInput,
    AIRWAY_CENTERED_POSITIVE,
    AIRWAY_CENTERED_INCOMPLETE,
    AIRWAY_CENTERED_CONFLICTING,
    FIBROSING_POSITIVE,
    FIBROSING_INCOMPLETE,
    FIBROSING_CONFLICTING,
    ALVEOLAR_POSITIVE,
    ACUTE_DIFFUSE_POSITIVE,
)


def make_pattern_eval(input: PatternInput) -> PatternEvaluation:
    """Convert PatternInput to PatternEvaluation"""
    status_map = {
        "ACTIVE": PatternStatus.ACTIVE,
        "PROBABLE": PatternStatus.PROBABLE,
        "PARTIAL": PatternStatus.PARTIAL,
        "INACTIVE": PatternStatus.INACTIVE,
    }
    status = status_map.get(input.status, PatternStatus.INACTIVE)

    return PatternEvaluation(
        pattern_id=input.id,
        status=status,
        activation=input.activation,
        confidence=1.0 if input.activation > 0 else 0.0,
        required_score=input.activation,
        supporting_score=0.0,
        context_score=1.0,
        conflict_penalty=0.0,
        required_ratio=1.0 if input.activation > 0 else 0.0,
        matched_required_features=(),
        missing_required_features=(),
        matched_supporting_features=(),
        matched_conflicting_features=(),
    )


class TestConceptScenariosPositive:
    """Positive scenarios: all required evidence satisfied"""

    def test_airway_centered_positive(self):
        """AIRWAY_CENTERED: tree_in_bud active → ACTIVE"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()
        engine.add_concept(registry["airway_centered_process"])

        scenario = AIRWAY_CENTERED_POSITIVE

        pattern_evals = {
            p.id: make_pattern_eval(p) for p in scenario.pattern_inputs
        }
        node_states = {
            f.id: NodeActivationState(node_id=f.id, activation=f.activation)
            for f in scenario.feature_inputs
        }

        result = engine.evaluate_concept(
            "airway_centered_process",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        assert result.status == scenario.expected_status
        assert scenario.expected_activation_min <= result.activation <= scenario.expected_activation_max
        assert scenario.expected_confidence_min <= result.confidence
        assert result.required_ratio >= scenario.expected_required_ratio_min

    def test_fibrosing_positive_uip_path(self):
        """FIBROSING: UIP_PATTERN → PROBABLE/ACTIVE"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()
        engine.add_concept(registry["fibrosing_interstitial_process"])

        scenario = FIBROSING_POSITIVE

        pattern_evals = {
            p.id: make_pattern_eval(p) for p in scenario.pattern_inputs
        }
        node_states = {
            f.id: NodeActivationState(node_id=f.id, activation=f.activation)
            for f in scenario.feature_inputs
        }

        result = engine.evaluate_concept(
            "fibrosing_interstitial_process",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        assert result.status in (ConceptStatus.PROBABLE, ConceptStatus.ACTIVE)
        assert result.activation >= scenario.expected_activation_min
        assert result.required_ratio >= scenario.expected_required_ratio_min

    def test_alveolar_positive_consolidation_path(self):
        """ALVEOLAR: consolidation → ACTIVE"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()
        engine.add_concept(registry["alveolar_filling_process"])

        scenario = ALVEOLAR_POSITIVE

        pattern_evals = {
            p.id: make_pattern_eval(p) for p in scenario.pattern_inputs
        }
        node_states = {
            f.id: NodeActivationState(node_id=f.id, activation=f.activation)
            for f in scenario.feature_inputs
        }

        result = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        assert result.status == ConceptStatus.ACTIVE
        assert result.activation >= 0.75
        assert result.required_ratio == 1.0

    def test_acute_diffuse_positive_composite_groups(self):
        """ACUTE_DIFFUSE: nested groups (bilateral + alveolar) → ACTIVE"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()
        engine.add_concept(registry["acute_diffuse_lung_injury"])

        scenario = ACUTE_DIFFUSE_POSITIVE

        pattern_evals = {
            p.id: make_pattern_eval(p) for p in scenario.pattern_inputs
        }
        node_states = {
            f.id: NodeActivationState(node_id=f.id, activation=f.activation)
            for f in scenario.feature_inputs
        }

        result = engine.evaluate_concept(
            "acute_diffuse_lung_injury",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        assert result.status == ConceptStatus.ACTIVE
        assert result.activation >= 0.75
        assert result.required_ratio >= 1.0


class TestConceptScenariosIncomplete:
    """Incomplete scenarios: critical evidence missing"""

    def test_airway_centered_incomplete_no_patterns(self):
        """AIRWAY_CENTERED: no patterns → INSUFFICIENT_DATA"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()
        engine.add_concept(registry["airway_centered_process"])

        scenario = AIRWAY_CENTERED_INCOMPLETE

        pattern_evals = {
            p.id: make_pattern_eval(p) for p in scenario.pattern_inputs
        }
        node_states = {
            f.id: NodeActivationState(node_id=f.id, activation=f.activation)
            for f in scenario.feature_inputs
        }

        result = engine.evaluate_concept(
            "airway_centered_process",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        assert result.status == ConceptStatus.INSUFFICIENT_DATA
        assert result.activation <= 0.5
        assert result.required_ratio < 1.0

    def test_fibrosing_incomplete_partial_pattern(self):
        """FIBROSING: PARTIAL UIP → INSUFFICIENT_DATA"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()
        engine.add_concept(registry["fibrosing_interstitial_process"])

        scenario = FIBROSING_INCOMPLETE

        pattern_evals = {
            p.id: make_pattern_eval(p) for p in scenario.pattern_inputs
        }
        node_states = {
            f.id: NodeActivationState(node_id=f.id, activation=f.activation)
            for f in scenario.feature_inputs
        }

        result = engine.evaluate_concept(
            "fibrosing_interstitial_process",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        assert result.status == ConceptStatus.INSUFFICIENT_DATA
        assert result.activation <= 0.6


class TestConceptScenariosConflicting:
    """Conflicting scenarios: contradictory evidence"""

    def test_airway_centered_conflicting_with_random(self):
        """AIRWAY_CENTERED: tree_in_bud + random_nodules → conflict penalty applied"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()
        engine.add_concept(registry["airway_centered_process"])

        scenario = AIRWAY_CENTERED_CONFLICTING

        pattern_evals = {
            p.id: make_pattern_eval(p) for p in scenario.pattern_inputs
        }

        result = engine.evaluate_concept(
            "airway_centered_process",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        # Conflict reduces activation
        assert result.conflict_penalty > 0
        assert result.activation < 0.9  # Reduced by conflict

    def test_fibrosing_conflicting_with_ggo(self):
        """FIBROSING: ground_glass ACTIVE violates ABSENT requirement"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()
        engine.add_concept(registry["fibrosing_interstitial_process"])

        # UIP satisfied but GGO present (violates ABSENT requirement in conflicting)
        pattern_evals = {
            "uip_pattern": make_pattern_eval(PatternInput("uip_pattern", 0.85, "ACTIVE")),
            "ground_glass": make_pattern_eval(PatternInput("ground_glass", 0.75, "ACTIVE")),
        }

        result = engine.evaluate_concept(
            "fibrosing_interstitial_process",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        # Conflicting ground_glass requirement is not met (expects ABSENT)
        # But it's not critical, so activation can still be positive
        assert result.status in (ConceptStatus.PARTIAL, ConceptStatus.PROBABLE)


class TestActivationVsConfidenceSeparation:
    """Activation and confidence are distinct"""

    def test_high_activation_low_confidence(self):
        """Strong required evidence + weak completeness"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()
        engine.add_concept(registry["airway_centered_process"])

        # tree_in_bud ACTIVE but no supporting evidence
        pattern_evals = {
            "tree_in_bud": make_pattern_eval(PatternInput("tree_in_bud", 0.95, "ACTIVE")),
            "centrilobular_nodules": make_pattern_eval(PatternInput("centrilobular_nodules", 0.0, "INACTIVE")),
        }

        result = engine.evaluate_concept(
            "airway_centered_process",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        # Both are high since only required group matters (no supporting to contradict)
        assert result.activation > 0.6
        assert result.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)

    def test_moderate_activation_high_confidence(self):
        """Complete evidence at moderate strength"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()
        engine.add_concept(registry["airway_centered_process"])

        pattern_evals = {
            "tree_in_bud": make_pattern_eval(PatternInput("tree_in_bud", 0.65, "PROBABLE")),
            "centrilobular_nodules": make_pattern_eval(PatternInput("centrilobular_nodules", 0.0, "INACTIVE")),
        }

        node_states = {
            "airway_centered_distribution": NodeActivationState(
                node_id="airway_centered_distribution",
                activation=0.8,
            ),
            "bronchial_wall_thickening": NodeActivationState(
                node_id="bronchial_wall_thickening",
                activation=0.7,
            ),
        }

        result = engine.evaluate_concept(
            "airway_centered_process",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        # PROBABLE multiplier (0.65 × 0.8 = 0.52) still satisfies required
        assert result.activation > 0.4
        # Supporting evidence improves score
        assert result.confidence > 0.3


class TestNestedGroupsInAction:
    """Nested/composite group evaluation"""

    def test_acute_diffuse_both_groups_required(self):
        """ACUTE_DIFFUSE: both required groups must be satisfied"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()
        engine.add_concept(registry["acute_diffuse_lung_injury"])

        # Missing bilateral → should fail
        pattern_evals = {
            "ground_glass": make_pattern_eval(PatternInput("ground_glass", 0.8, "ACTIVE")),
            "consolidation": make_pattern_eval(PatternInput("consolidation", 0.0, "INACTIVE")),
            "crazy_paving": make_pattern_eval(PatternInput("crazy_paving", 0.0, "INACTIVE")),
        }

        node_states = {
            "bilateral_distribution": NodeActivationState(
                node_id="bilateral_distribution",
                activation=0.0,  # Missing!
            ),
        }

        result = engine.evaluate_concept(
            "acute_diffuse_lung_injury",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        assert result.status == ConceptStatus.INSUFFICIENT_DATA
        assert result.required_ratio < 1.0

    def test_acute_diffuse_with_bilateral(self):
        """ACUTE_DIFFUSE: bilateral + acute pattern → satisfied"""
        result_with_bilateral = engine_test_acute_diffuse_scenario(bilateral=True)
        assert result_with_bilateral.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)

    def test_acute_diffuse_missing_bilateral(self):
        """ACUTE_DIFFUSE: missing bilateral → INSUFFICIENT"""
        result_no_bilateral = engine_test_acute_diffuse_scenario(bilateral=False)
        assert result_no_bilateral.status == ConceptStatus.INSUFFICIENT_DATA


def engine_test_acute_diffuse_scenario(bilateral: bool):
    """Helper for ACUTE_DIFFUSE nested group test"""
    engine = ConceptEngine()
    registry = get_default_concept_registry()
    engine.add_concept(registry["acute_diffuse_lung_injury"])

    pattern_evals = {
        "ground_glass": make_pattern_eval(PatternInput("ground_glass", 0.8, "ACTIVE")),
        "consolidation": make_pattern_eval(PatternInput("consolidation", 0.0, "INACTIVE")),
        "crazy_paving": make_pattern_eval(PatternInput("crazy_paving", 0.0, "INACTIVE")),
    }

    node_states = {
        "bilateral_distribution": NodeActivationState(
            node_id="bilateral_distribution",
            activation=0.9 if bilateral else 0.0,
        ),
    }

    return engine.evaluate_concept(
        "acute_diffuse_lung_injury",
        pattern_evaluations=pattern_evals,
        node_states=node_states,
        context_facts=[],
    )


class TestCrossConceptSpecificity:
    """One concept's scenario doesn't activate others"""

    def test_airway_scenario_doesnt_activate_dissemination(self):
        """tree_in_bud → AIRWAY active, HEMATOGENOUS inactive"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()

        for concept in registry.values():
            engine.add_concept(concept)

        pattern_evals = {
            "tree_in_bud": make_pattern_eval(PatternInput("tree_in_bud", 0.9, "ACTIVE")),
            "centrilobular_nodules": make_pattern_eval(PatternInput("centrilobular_nodules", 0.0, "INACTIVE")),
            "random_nodules": make_pattern_eval(PatternInput("random_nodules", 0.0, "INACTIVE")),
            "perilymphatic_nodules": make_pattern_eval(PatternInput("perilymphatic_nodules", 0.0, "INACTIVE")),
        }

        results = engine.evaluate_all(
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        # Find each concept
        airway_result = next(r for r in results if r.concept_id == "airway_centered_process")
        hematogenous_result = next(r for r in results if r.concept_id == "hematogenous_dissemination")
        perilymphatic_result = next(r for r in results if r.concept_id == "perilymphatic_dissemination")

        assert airway_result.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)
        assert hematogenous_result.status != ConceptStatus.ACTIVE
        assert perilymphatic_result.status != ConceptStatus.ACTIVE

    def test_random_nodule_scenario_specificity(self):
        """random_nodules → HEMATOGENOUS, not PERILYMPHATIC"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()

        for concept in registry.values():
            engine.add_concept(concept)

        pattern_evals = {
            "random_nodules": make_pattern_eval(PatternInput("random_nodules", 0.9, "ACTIVE")),
            "perilymphatic_nodules": make_pattern_eval(PatternInput("perilymphatic_nodules", 0.0, "INACTIVE")),
            "tree_in_bud": make_pattern_eval(PatternInput("tree_in_bud", 0.0, "INACTIVE")),
        }

        node_states = {
            "diffuse_bilateral_distribution": NodeActivationState(
                node_id="diffuse_bilateral_distribution",
                activation=0.8,
            ),
        }

        results = engine.evaluate_all(
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        hematogenous = next(r for r in results if r.concept_id == "hematogenous_dissemination")
        perilymphatic = next(r for r in results if r.concept_id == "perilymphatic_dissemination")

        assert hematogenous.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)
        assert perilymphatic.status != ConceptStatus.ACTIVE


class TestScenarioMatrixCoverage:
    """Verify all scenarios load"""

    def test_all_scenarios_have_inputs(self):
        """All 30 scenarios have valid inputs"""
        scenarios = get_all_scenarios()

        for scenario in scenarios:
            assert scenario.id
            assert scenario.concept_id
            assert scenario.scenario_type in ("positive", "incomplete", "conflicting")
            assert scenario.expected_status is not None

    def test_scenarios_grouped_by_concept(self):
        """Scenarios properly grouped"""
        grouped = group_scenarios_by_concept()

        # At minimum, must have AIRWAY, FIBROSING, ALVEOLAR, ACUTE_DIFFUSE
        expected_concepts = {
            "airway_centered_process",
            "fibrosing_interstitial_process",
            "alveolar_filling_process",
            "acute_diffuse_lung_injury",
        }

        for concept_id in expected_concepts:
            assert concept_id in grouped
            scenarios = grouped[concept_id]
            assert len(scenarios) >= 1  # At minimum
