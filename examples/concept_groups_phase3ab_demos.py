"""
Phase 3A-B Core: Demo Scenarios for Group-Based Concepts

Demonstrates:
1. AIRWAY_CENTERED_PROCESS with ANY group semantics
2. ALVEOLAR_FILLING_PROCESS with ANY group semantics
3. FIBROSING_INTERSTITIAL_PROCESS with composite group approach

Each concept shows 3 scenarios:
  - POSITIVE: Evidence satisfies concept
  - INCOMPLETE: Some evidence missing
  - CONFLICTING: Evidence contradicts concept
"""

from src.core.cognitive_layer import (
    ConceptEngine,
    ConceptEngineConfig,
    PatternEvaluation,
    PatternStatus,
    NodeActivationState,
    ConceptStatus,
)
from src.core.cognitive_layer.concept_definitions import (
    AIRWAY_CENTERED_PROCESS,
    ALVEOLAR_FILLING_PROCESS,
    FIBROSING_INTERSTITIAL_PROCESS,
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


def demo_airway_centered_process():
    """Demo AIRWAY_CENTERED_PROCESS with ANY group semantics"""
    print("\n" + "=" * 80)
    print("DEMO 1: AIRWAY_CENTERED_PROCESS (ANY group: tree_in_bud OR centrilobular)")
    print("=" * 80)

    engine = ConceptEngine(ConceptEngineConfig())
    engine.add_concept(AIRWAY_CENTERED_PROCESS)

    # Scenario 1.A: POSITIVE - tree_in_bud active
    print("\n[1.A] POSITIVE: tree_in_bud ACTIVE (satisfies ANY group)")
    print("-" * 60)
    pattern_evals_1a = {
        "tree_in_bud": make_pattern_eval("tree_in_bud", PatternStatus.ACTIVE, 0.93),
        "centrilobular_nodules": make_pattern_eval("centrilobular_nodules", PatternStatus.INACTIVE, 0.0),
        "random_nodules": make_pattern_eval("random_nodules", PatternStatus.INACTIVE, 0.0),
    }
    node_states_1a = {
        "airway_centered_distribution": NodeActivationState(
            node_id="airway_centered_distribution",
            activation=0.8,
        ),
        "bronchial_wall_thickening": NodeActivationState(
            node_id="bronchial_wall_thickening",
            activation=0.6,
        ),
    }

    result_1a = engine.evaluate_concept(
        "airway_centered_process",
        pattern_evaluations=pattern_evals_1a,
        node_states=node_states_1a,
        context_facts=[],
    )

    print(f"Status: {result_1a.status.value}")
    print(f"Activation: {result_1a.activation:.2f}")
    print(f"Confidence: {result_1a.confidence:.2f}")
    print(f"Required ratio: {result_1a.required_ratio:.2f}")
    print(f"Explanation: {result_1a.explanation}")
    assert result_1a.status in (
        ConceptStatus.ACTIVE,
        ConceptStatus.PROBABLE,
    ), "Should be ACTIVE with tree_in_bud"

    # Scenario 1.B: INCOMPLETE - only supporting evidence
    print("\n[1.B] INCOMPLETE: No pattern evidence, only supporting features")
    print("-" * 60)
    pattern_evals_1b = {
        "tree_in_bud": make_pattern_eval("tree_in_bud", PatternStatus.INACTIVE, 0.0),
        "centrilobular_nodules": make_pattern_eval("centrilobular_nodules", PatternStatus.INACTIVE, 0.0),
    }
    node_states_1b = {
        "airway_centered_distribution": NodeActivationState(
            node_id="airway_centered_distribution",
            activation=0.7,
        ),
    }

    result_1b = engine.evaluate_concept(
        "airway_centered_process",
        pattern_evaluations=pattern_evals_1b,
        node_states=node_states_1b,
        context_facts=[],
    )

    print(f"Status: {result_1b.status.value}")
    print(f"Activation: {result_1b.activation:.2f}")
    print(f"Required ratio: {result_1b.required_ratio:.2f}")
    assert result_1b.status == ConceptStatus.INSUFFICIENT_DATA, "Should be INSUFFICIENT without ANY group match"

    # Scenario 1.C: CONFLICTING - random nodules present
    print("\n[1.C] CONFLICTING: Random nodules present (contradicts airway-centric)")
    print("-" * 60)
    pattern_evals_1c = {
        "tree_in_bud": make_pattern_eval("tree_in_bud", PatternStatus.ACTIVE, 0.85),
        "random_nodules": make_pattern_eval("random_nodules", PatternStatus.ACTIVE, 0.75),
    }

    result_1c = engine.evaluate_concept(
        "airway_centered_process",
        pattern_evaluations=pattern_evals_1c,
        node_states={},
        context_facts=[],
    )

    print(f"Status: {result_1c.status.value}")
    print(f"Activation: {result_1c.activation:.2f}")
    print(f"Conflict penalty: {result_1c.conflict_penalty:.2f}")
    # Random nodules is not critical conflict, so results in PROBABLE with reduced activation
    assert result_1c.status in (ConceptStatus.PROBABLE, ConceptStatus.CONFLICTED), "Should show conflict impact"
    assert result_1c.conflict_penalty > 0, "Should have conflict penalty"


def demo_alveolar_filling_process():
    """Demo ALVEOLAR_FILLING_PROCESS with ANY group semantics"""
    print("\n" + "=" * 80)
    print("DEMO 2: ALVEOLAR_FILLING_PROCESS (ANY group: ground_glass OR consolidation)")
    print("=" * 80)

    engine = ConceptEngine(ConceptEngineConfig())
    engine.add_concept(ALVEOLAR_FILLING_PROCESS)

    # Scenario 2.A: POSITIVE - ground_glass active
    print("\n[2.A] POSITIVE: ground_glass ACTIVE (satisfies ANY group)")
    print("-" * 60)
    pattern_evals_2a = {
        "ground_glass": make_pattern_eval("ground_glass", PatternStatus.ACTIVE, 0.82),
        "consolidation": make_pattern_eval("consolidation", PatternStatus.PROBABLE, 0.4),
    }
    node_states_2a = {
        "air_bronchogram": NodeActivationState(
            node_id="air_bronchogram",
            activation=0.9,
        ),
        "bilateral_distribution": NodeActivationState(
            node_id="bilateral_distribution",
            activation=0.8,
        ),
    }

    result_2a = engine.evaluate_concept(
        "alveolar_filling_process",
        pattern_evaluations=pattern_evals_2a,
        node_states=node_states_2a,
        context_facts=[],
    )

    print(f"Status: {result_2a.status.value}")
    print(f"Activation: {result_2a.activation:.2f}")
    print(f"Confidence: {result_2a.confidence:.2f}")
    print(f"Required ratio: {result_2a.required_ratio:.2f}")
    assert result_2a.status in (
        ConceptStatus.ACTIVE,
        ConceptStatus.PROBABLE,
    ), "Should be ACTIVE with ground_glass"

    # Scenario 2.B: POSITIVE - consolidation active (alternate)
    print("\n[2.B] POSITIVE: consolidation ACTIVE (alternate path)")
    print("-" * 60)
    pattern_evals_2b = {
        "ground_glass": make_pattern_eval("ground_glass", PatternStatus.INACTIVE, 0.0),
        "consolidation": make_pattern_eval("consolidation", PatternStatus.ACTIVE, 0.88),
    }
    node_states_2b = {
        "air_bronchogram": NodeActivationState(
            node_id="air_bronchogram",
            activation=0.95,
        ),
    }

    result_2b = engine.evaluate_concept(
        "alveolar_filling_process",
        pattern_evaluations=pattern_evals_2b,
        node_states=node_states_2b,
        context_facts=[],
    )

    print(f"Status: {result_2b.status.value}")
    print(f"Activation: {result_2b.activation:.2f}")
    assert result_2b.status in (
        ConceptStatus.ACTIVE,
        ConceptStatus.PROBABLE,
    ), "Should be ACTIVE with consolidation"

    # Scenario 2.C: CONFLICTING - tree_in_bud present
    print("\n[2.C] CONFLICTING: tree_in_bud present (contradicts alveolar filling)")
    print("-" * 60)
    pattern_evals_2c = {
        "ground_glass": make_pattern_eval("ground_glass", PatternStatus.ACTIVE, 0.75),
        "tree_in_bud": make_pattern_eval("tree_in_bud", PatternStatus.ACTIVE, 0.85),
    }

    result_2c = engine.evaluate_concept(
        "alveolar_filling_process",
        pattern_evaluations=pattern_evals_2c,
        node_states={},
        context_facts=[],
    )

    print(f"Status: {result_2c.status.value}")
    print(f"Activation: {result_2c.activation:.2f}")
    print(f"Conflict penalty: {result_2c.conflict_penalty:.2f}")
    # Tree-in-bud conflict reduces activation
    assert result_2c.conflict_penalty > 0, "Should have conflict penalty"
    assert result_2c.status in (ConceptStatus.PARTIAL, ConceptStatus.PROBABLE, ConceptStatus.CONFLICTED), "Should reflect conflict"


def demo_fibrosing_interstitial_process():
    """Demo FIBROSING_INTERSTITIAL_PROCESS with composite group approach"""
    print("\n" + "=" * 80)
    print("DEMO 3: FIBROSING_INTERSTITIAL_PROCESS (Composite: UIP OR (reticulation+distortion))")
    print("=" * 80)

    engine = ConceptEngine(ConceptEngineConfig())
    engine.add_concept(FIBROSING_INTERSTITIAL_PROCESS)

    # Scenario 3.A: POSITIVE - UIP pattern active
    print("\n[3.A] POSITIVE: UIP_PATTERN ACTIVE (classical fibrosis)")
    print("-" * 60)
    pattern_evals_3a = {
        "uip_pattern": make_pattern_eval("uip_pattern", PatternStatus.ACTIVE, 0.91),
    }
    node_states_3a = {
        "traction_bronchiectasis": NodeActivationState(
            node_id="traction_bronchiectasis",
            activation=0.85,
        ),
        "honeycombing": NodeActivationState(
            node_id="honeycombing",
            activation=0.8,
        ),
        "subpleural_distribution": NodeActivationState(
            node_id="subpleural_distribution",
            activation=0.9,
        ),
    }

    result_3a = engine.evaluate_concept(
        "fibrosing_interstitial_process",
        pattern_evaluations=pattern_evals_3a,
        node_states=node_states_3a,
        context_facts=[],
    )

    print(f"Status: {result_3a.status.value}")
    print(f"Activation: {result_3a.activation:.2f}")
    print(f"Confidence: {result_3a.confidence:.2f}")
    print(f"Required ratio: {result_3a.required_ratio:.2f}")
    assert result_3a.status in (
        ConceptStatus.ACTIVE,
        ConceptStatus.PROBABLE,
    ), "Should be ACTIVE with UIP pattern"

    # Scenario 3.B: POSITIVE - Reticulation + Architectural distortion
    print("\n[3.B] POSITIVE: Reticulation + Architectural Distortion (alternate path)")
    print("-" * 60)
    pattern_evals_3b = {
        "uip_pattern": make_pattern_eval("uip_pattern", PatternStatus.INACTIVE, 0.0),
    }
    node_states_3b = {
        "reticulation": NodeActivationState(
            node_id="reticulation",
            activation=0.8,
        ),
        "architectural_distortion": NodeActivationState(
            node_id="architectural_distortion",
            activation=0.75,
        ),
        "traction_bronchiectasis": NodeActivationState(
            node_id="traction_bronchiectasis",
            activation=0.6,
        ),
    }

    result_3b = engine.evaluate_concept(
        "fibrosing_interstitial_process",
        pattern_evaluations=pattern_evals_3b,
        node_states=node_states_3b,
        context_facts=[],
    )

    print(f"Status: {result_3b.status.value}")
    print(f"Activation: {result_3b.activation:.2f}")
    print(f"Required ratio: {result_3b.required_ratio:.2f}")
    assert result_3b.status in (
        ConceptStatus.ACTIVE,
        ConceptStatus.PROBABLE,
    ), "Should be ACTIVE with reticulation + distortion"

    # Scenario 3.C: INCOMPLETE - Only reticulation, no distortion
    print("\n[3.C] INCOMPLETE: Reticulation only, no architectural distortion")
    print("-" * 60)
    pattern_evals_3c = {
        "uip_pattern": make_pattern_eval("uip_pattern", PatternStatus.INACTIVE, 0.0),
    }
    node_states_3c = {
        "reticulation": NodeActivationState(
            node_id="reticulation",
            activation=0.8,
        ),
        "architectural_distortion": NodeActivationState(
            node_id="architectural_distortion",
            activation=0.0,
        ),
    }

    result_3c = engine.evaluate_concept(
        "fibrosing_interstitial_process",
        pattern_evaluations=pattern_evals_3c,
        node_states=node_states_3c,
        context_facts=[],
    )

    print(f"Status: {result_3c.status.value}")
    print(f"Activation: {result_3c.activation:.2f}")
    print(f"Required ratio: {result_3c.required_ratio:.2f}")
    # Should fail: reticulation alone doesn't satisfy ALL group (needs distortion)
    # And UIP group not satisfied
    assert result_3c.status == ConceptStatus.INSUFFICIENT_DATA, "Should be INSUFFICIENT without UIP or (reticulat+distortion)"


if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("Phase 3A-B Core: Group-Based Concept Evaluation Demos")
    print("=" * 80)

    try:
        demo_airway_centered_process()
        demo_alveolar_filling_process()
        demo_fibrosing_interstitial_process()

        print("\n" + "=" * 80)
        print("✅ All demos completed successfully!")
        print("=" * 80)
        print("\nKey Findings:")
        print("  1. ANY group semantics: Either option satisfies requirement")
        print("  2. Pattern status multipliers: ACTIVE/PROBABLE/PARTIAL affect activation")
        print("  3. Composite groups: Multiple required groups with different modes")
        print("  4. Confidence ≠ Activation: Low confidence despite high activation")
        print("=" * 80)

    except AssertionError as e:
        print(f"\n❌ Demo failed: {e}")
        raise
