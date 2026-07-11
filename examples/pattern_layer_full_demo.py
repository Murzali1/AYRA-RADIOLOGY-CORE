"""
Pattern Layer B5-B15: Complete Demonstration
Showcases all 10 diagnostic patterns with checks, conflicts, and effect previews.
"""

import json
from typing import Dict, List
from datetime import datetime

from src.core.cognitive_layer import (
    CognitiveSession,
    PatternEngine,
    PatternStatus,
    CheckType,
)
from src.core.cognitive_layer.pattern_definitions import (
    TREE_IN_BUD_PATTERN,
    RANDOM_NODULE_PATTERN,
    UIP_PATTERN,
    GROUND_GLASS_PATTERN,
    CONSOLIDATION_PATTERN,
    CRAZY_PAVING_PATTERN,
    CENTRILOBULAR_NODULE_PATTERN,
    PERILYMPHATIC_NODULE_PATTERN,
    MOSAIC_ATTENUATION_PATTERN,
    ORGANIZING_PNEUMONIA_PATTERN,
    get_default_pattern_registry,
)


def scenario_a_tree_in_bud_active():
    """
    Scenario A: Tree-in-Bud Pattern — All Required Features Present
    Expected: TREE_IN_BUD_PATTERN = ACTIVE
    """
    print("\n" + "="*70)
    print("SCENARIO A: Tree-in-Bud Pattern (ACTIVE)")
    print("="*70)

    session = CognitiveSession("scenario_a_tree_in_bud")
    session.start()

    session.register_pattern(TREE_IN_BUD_PATTERN)

    # Activate all required and supporting features
    features = {
        "centrilobular_nodules": 0.9,
        "branching_opacities": 0.85,
        "airway_centered_distribution": 0.8,
        "bronchial_wall_thickening": 0.6,
        "mucus_impaction": 0.55,
    }

    session.initialize_nodes(list(features.keys()))
    for feature_id, activation in features.items():
        session.update_activation(feature_id, activation)

    # Evaluate
    evals = session.evaluate_patterns()

    print(f"\nFeatures activated:")
    for feature, activation in features.items():
        print(f"  {feature}: {activation:.2f}")

    eval_data = evals[0]
    print(f"\nPattern: TREE_IN_BUD_PATTERN")
    print(f"Status: {eval_data.status.value}")
    print(f"Activation: {eval_data.activation:.2f}")
    print(f"Confidence: {eval_data.confidence:.2f}")
    print(f"Required ratio: {eval_data.required_ratio:.2f}")
    print(f"Matched required: {', '.join(eval_data.matched_required_features)}")
    print(f"Matched supporting: {', '.join(eval_data.matched_supporting_features)}")

    # Generate checks (should be minimal for active pattern)
    checks = session.pattern_engine.generate_checks_for_all_patterns(evals)
    print(f"\nGenerated checks: {len(checks)}")
    for check in checks[:3]:
        print(f"  - {check.title} (priority: {check.priority:.2f})")

    return {"status": eval_data.status.value, "activation": eval_data.activation}


def scenario_b_random_vs_perilymphatic_competing():
    """
    Scenario B: Competing Random vs Perilymphatic Nodules
    Expected: Both PARTIAL/PROBABLE, DISCRIMINATE_PATTERNS check generated
    """
    print("\n" + "="*70)
    print("SCENARIO B: Random vs Perilymphatic (Competing Patterns)")
    print("="*70)

    session = CognitiveSession("scenario_b_competing")
    session.start()

    session.register_pattern(RANDOM_NODULE_PATTERN)
    session.register_pattern(PERILYMPHATIC_NODULE_PATTERN)

    # Activate features ambiguous between both patterns
    features = {
        "multiple_nodules": 0.95,
        "random_distribution": 0.7,  # Supports RANDOM
        "perilymphatic_distribution": 0.65,  # Supports PERILYMPHATIC
        "pleural_surface_involvement": 0.6,  # Supports PERILYMPHATIC
    }

    session.initialize_nodes(list(features.keys()))
    for feature_id, activation in features.items():
        session.update_activation(feature_id, activation)

    # Evaluate
    evals = session.evaluate_patterns()

    print(f"\nFeatures activated:")
    for feature, activation in features.items():
        print(f"  {feature}: {activation:.2f}")

    print(f"\nPattern evaluations:")
    for eval_data in evals:
        print(f"  {eval_data.pattern_id}: {eval_data.status.value} "
              f"(activation: {eval_data.activation:.2f})")

    # Generate checks
    checks = session.pattern_engine.generate_checks_for_all_patterns(evals)

    print(f"\nGenerated checks: {len(checks)}")
    discriminating = [c for c in checks if c.check_type == CheckType.DISCRIMINATE_PATTERNS]
    print(f"Discriminating checks: {len(discriminating)}")

    for check in checks:
        print(f"  - {check.title} ({check.check_type.value})")

        # Preview effect
        if check.check_type == CheckType.DISCRIMINATE_PATTERNS:
            preview_yes = session.pattern_engine.preview_check_effect(
                check_id=check.id,
                answer="yes",
                answer_confidence=0.9,
                evaluations=evals,
            )
            if preview_yes:
                print(f"    YES answer would affect: {preview_yes.affected_pattern_ids}")

    return {"pattern_count": len(evals), "discriminating_checks": len(discriminating)}


def scenario_c_uip_partial_missing_features():
    """
    Scenario C: UIP Pattern Partial — Missing Critical Features
    Expected: UIP_PATTERN = INSUFFICIENT_DATA, checks for missing subpleural/traction
    """
    print("\n" + "="*70)
    print("SCENARIO C: UIP Pattern Partial (Missing Critical Features)")
    print("="*70)

    session = CognitiveSession("scenario_c_uip_partial")
    session.start()

    session.register_pattern(UIP_PATTERN)

    # Activate only 2/3 required features
    features = {
        "reticulation": 0.85,
        "basal_predominance": 0.8,
        # Missing: subpleural_distribution
    }

    session.initialize_nodes(list(features.keys()))
    for feature_id, activation in features.items():
        session.update_activation(feature_id, activation)

    # Evaluate
    evals = session.evaluate_patterns()

    print(f"\nFeatures activated:")
    for feature, activation in features.items():
        print(f"  {feature}: {activation:.2f}")

    eval_data = evals[0]
    print(f"\nPattern: UIP_PATTERN")
    print(f"Status: {eval_data.status.value}")
    print(f"Activation: {eval_data.activation:.2f}")
    print(f"Required ratio: {eval_data.required_ratio:.2f}")
    print(f"Matched required: {', '.join(eval_data.matched_required_features)}")
    print(f"Missing required: {', '.join(eval_data.missing_required_features)}")
    print(f"Blocked by critical: {', '.join(eval_data.blocked_by_critical_missing)}")

    # Generate checks
    checks = session.pattern_engine.generate_checks_for_all_patterns(evals)

    print(f"\nGenerated checks: {len(checks)}")
    for check in checks:
        print(f"  - {check.title}")
        print(f"    Type: {check.check_type.value}")
        print(f"    Priority: {check.priority:.2f}")
        print(f"    Would block: {check.would_block_output}")

    return {
        "status": eval_data.status.value,
        "required_ratio": eval_data.required_ratio,
        "checks_generated": len(checks),
    }


def scenario_d_uip_probable_to_active():
    """
    Scenario D: UIP Pattern Progression — Partial to Probable to Active
    Expected: Status upgrade as features added, activation increases
    """
    print("\n" + "="*70)
    print("SCENARIO D: UIP Pattern Progression (Partial → Active)")
    print("="*70)

    session = CognitiveSession("scenario_d_uip_progression")
    session.start()

    session.register_pattern(UIP_PATTERN)

    # Stage 1: Partial (2/3 required)
    print("\nStage 1: Partial (2/3 required)")
    features_stage1 = {
        "reticulation": 0.8,
        "basal_predominance": 0.75,
    }

    session.initialize_nodes(list(features_stage1.keys()))
    for feature_id, activation in features_stage1.items():
        session.update_activation(feature_id, activation)

    evals_stage1 = session.evaluate_patterns()
    eval_s1 = evals_stage1[0]
    print(f"  Status: {eval_s1.status.value}, Activation: {eval_s1.activation:.2f}")

    # Stage 2: Add subpleural distribution
    print("\nStage 2: Add subpleural distribution")
    session.update_activation("subpleural_distribution", 0.8)

    evals_stage2 = session.evaluate_patterns()
    eval_s2 = evals_stage2[0]
    print(f"  Status: {eval_s2.status.value}, Activation: {eval_s2.activation:.2f}")

    # Stage 3: Add traction bronchiectasis (supporting)
    print("\nStage 3: Add traction bronchiectasis")
    session.update_activation("traction_bronchiectasis", 0.7)

    evals_stage3 = session.evaluate_patterns()
    eval_s3 = evals_stage3[0]
    print(f"  Status: {eval_s3.status.value}, Activation: {eval_s3.activation:.2f}")

    print(f"\nProgression:")
    print(f"  S1 → S2: {eval_s1.status.value} → {eval_s2.status.value} "
          f"(activation {eval_s1.activation:.2f} → {eval_s2.activation:.2f})")
    print(f"  S2 → S3: {eval_s2.status.value} → {eval_s3.status.value} "
          f"(activation {eval_s2.activation:.2f} → {eval_s3.activation:.2f})")

    return {
        "stage1": {"status": eval_s1.status.value, "activation": eval_s1.activation},
        "stage2": {"status": eval_s2.status.value, "activation": eval_s2.activation},
        "stage3": {"status": eval_s3.status.value, "activation": eval_s3.activation},
    }


def scenario_e_organizing_pneumonia_with_conflict():
    """
    Scenario E: Organizing Pneumonia with Conflicting Feature
    Expected: Pattern active but with conflict, check for conflict resolution
    """
    print("\n" + "="*70)
    print("SCENARIO E: Organizing Pneumonia with Conflict")
    print("="*70)

    session = CognitiveSession("scenario_e_op_conflict")
    session.start()

    session.register_pattern(ORGANIZING_PNEUMONIA_PATTERN)

    # Activate supporting features but also conflicting
    features = {
        "consolidation_or_ground_glass": 0.9,
        "peripheral_or_peribronchovascular_distribution": 0.85,
        "reverse_halo": 0.7,
        "bilateral_multifocal_distribution": 0.75,
        "random_micronodules": 0.6,  # Conflicting!
    }

    session.initialize_nodes(list(features.keys()))
    for feature_id, activation in features.items():
        session.update_activation(feature_id, activation)

    # Evaluate
    evals = session.evaluate_patterns()

    print(f"\nFeatures activated:")
    for feature, activation in features.items():
        marker = " [CONFLICTING]" if feature == "random_micronodules" else ""
        print(f"  {feature}: {activation:.2f}{marker}")

    eval_data = evals[0]
    print(f"\nPattern: ORGANIZING_PNEUMONIA_PATTERN")
    print(f"Status: {eval_data.status.value}")
    print(f"Activation: {eval_data.activation:.2f}")
    print(f"Conflict penalty: {eval_data.conflict_penalty:.2f}")
    print(f"Matched conflicting: {', '.join(eval_data.matched_conflicting_features)}")

    # Generate checks
    checks = session.pattern_engine.generate_checks_for_all_patterns(evals)

    conflict_checks = [c for c in checks if c.check_type == CheckType.RESOLVE_CONTRADICTION]
    print(f"\nConflict resolution checks: {len(conflict_checks)}")
    for check in conflict_checks:
        print(f"  - {check.title}")

        # Preview both answers
        for answer, label in [("yes", "Confirmed"), ("no", "False")]:
            preview = session.pattern_engine.preview_check_effect(
                check_id=check.id,
                answer=answer,
                answer_confidence=0.85,
                evaluations=evals,
            )
            if preview:
                print(f"    {label} → {preview.expected_pattern_effects[0].direction if preview.expected_pattern_effects else 'NO_CHANGE'}")

    return {"status": eval_data.status.value, "conflict_count": len(conflict_checks)}


def scenario_f_all_10_patterns_summary():
    """
    Scenario F: All 10 Patterns — Registry Completeness Check
    Expected: All 10 patterns register and evaluate correctly
    """
    print("\n" + "="*70)
    print("SCENARIO F: All 10 Patterns (Registry Completeness)")
    print("="*70)

    session = CognitiveSession("scenario_f_all_patterns")
    session.start()

    registry = get_default_pattern_registry()
    print(f"\nRegistered {len(registry)} patterns:")
    for pattern_id, pattern in registry.items():
        print(f"  - {pattern.label} ({pattern_id})")

    # Register all
    for pattern in registry.values():
        session.register_pattern(pattern)

    # Activate diverse features to test all patterns
    features = {
        # Ground glass
        "ground_glass_opacity": 0.8,
        "bilateral_distribution": 0.7,
        # Consolidation
        "consolidation": 0.75,
        "air_bronchogram": 0.6,
        # Reticulation (UIP)
        "reticulation": 0.85,
        "basal_predominance": 0.8,
        # Tree-in-bud
        "centrilobular_nodules": 0.7,
        "branching_opacities": 0.65,
        # Random nodules
        "multiple_nodules": 0.75,
        "random_distribution": 0.7,
        # Mosaic attenuation
        "mosaic_attenuation": 0.6,
        "air_trapping": 0.55,
    }

    session.initialize_nodes(list(features.keys()))
    for feature_id, activation in features.items():
        session.update_activation(feature_id, activation)

    # Evaluate all
    evals = session.evaluate_patterns()

    print(f"\nPattern evaluation summary:")
    status_counts = {}
    for eval_data in evals:
        status = eval_data.status.value
        status_counts[status] = status_counts.get(status, 0) + 1
        if eval_data.status != PatternStatus.INACTIVE:
            print(f"  {eval_data.pattern_id}: {status} (activation: {eval_data.activation:.2f})")

    print(f"\nStatus distribution:")
    for status, count in sorted(status_counts.items()):
        print(f"  {status}: {count} pattern(s)")

    # Generate checks for all
    checks = session.pattern_engine.generate_checks_for_all_patterns(evals)
    print(f"\nTotal checks generated: {len(checks)}")

    check_types = {}
    for check in checks:
        ct = check.check_type.value
        check_types[ct] = check_types.get(ct, 0) + 1

    if check_types:
        print(f"Check type distribution:")
        for ct, count in sorted(check_types.items()):
            print(f"  {ct}: {count}")

    return {
        "patterns_registered": len(registry),
        "patterns_evaluated": len(evals),
        "status_distribution": status_counts,
        "checks_generated": len(checks),
    }


def main():
    """Run all scenarios"""
    print("\n" + "="*70)
    print("PATTERN LAYER B5-B15 FULL DEMONSTRATION")
    print("="*70)
    print("Date:", datetime.now().isoformat())

    results = {}

    try:
        results["scenario_a"] = scenario_a_tree_in_bud_active()
    except Exception as e:
        print(f"\n❌ Scenario A failed: {e}")
        results["scenario_a"] = {"error": str(e)}

    try:
        results["scenario_b"] = scenario_b_random_vs_perilymphatic_competing()
    except Exception as e:
        print(f"\n❌ Scenario B failed: {e}")
        results["scenario_b"] = {"error": str(e)}

    try:
        results["scenario_c"] = scenario_c_uip_partial_missing_features()
    except Exception as e:
        print(f"\n❌ Scenario C failed: {e}")
        results["scenario_c"] = {"error": str(e)}

    try:
        results["scenario_d"] = scenario_d_uip_probable_to_active()
    except Exception as e:
        print(f"\n❌ Scenario D failed: {e}")
        results["scenario_d"] = {"error": str(e)}

    try:
        results["scenario_e"] = scenario_e_organizing_pneumonia_with_conflict()
    except Exception as e:
        print(f"\n❌ Scenario E failed: {e}")
        results["scenario_e"] = {"error": str(e)}

    try:
        results["scenario_f"] = scenario_f_all_10_patterns_summary()
    except Exception as e:
        print(f"\n❌ Scenario F failed: {e}")
        results["scenario_f"] = {"error": str(e)}

    # Final summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    print(json.dumps(results, indent=2))

    return results


if __name__ == "__main__":
    main()
