"""
Phase 2C Check Generator — Demonstration Scenarios

Five complete scenarios showing:
- Scenario A: Missing required evidence
- Scenario B: LOCAL/BACKGROUND ambiguity
- Scenario C: Context conflict
- Scenario D: Competing hypotheses discrimination
- Scenario E: UNCERTAIN answer workflow
"""

import json
from src.core.cognitive_layer import (
    CheckGenerator,
    CheckGeneratorConfig,
    CognitiveSession,
    ContradictionType,
    ContradictionSeverity,
    DetectedContradiction,
    KnowledgeNode,
    NodeType,
    NodeActivationState,
    ContextFact,
    ContextType,
    EvidenceScope,
)


def print_section(title: str):
    """Print formatted section header"""
    print(f"\n{'='*80}")
    print(f"  {title}")
    print(f"{'='*80}\n")


def print_check(check, preview=None):
    """Print check details"""
    print(f"Check Type:            {check.check_type.value}")
    print(f"Question:              {check.question}")
    print(f"Priority:              {check.priority:.2f}")
    print(f"Information Gain:      {check.expected_information_gain:.2f}")
    print(f"Blocks Output:         {check.would_block_output}")
    print(f"Affected Hypotheses:   {check.affected_hypothesis_ids}")
    print(f"Answer Options:")
    for opt in check.answer_options:
        print(f"  - {opt.value:12} → {opt.effect} [{opt.expected_direction}]")

    if preview:
        print(f"\nEffect Preview (YES answer):")
        print(f"  Would resolve:       {preview['would_resolve']}")
        print(f"  Would leave unres.:  {preview['would_leave_unresolved']}")
        print(f"  Explanation:         {preview['explanation']}")


def scenario_a_missing_evidence():
    """Scenario A: Missing required evidence"""
    print_section("SCENARIO A: Missing Required Evidence")

    session = CognitiveSession("case_a_missing_evidence")
    session.start()

    # Define nodes
    nodes = {
        "hypothesis_mass": KnowledgeNode(
            id="hypothesis_mass",
            type=NodeType.DIAGNOSIS,
            label="Mass Lesion",
            required_evidence=["periphocal_edema"],
        ),
        "periphocal_edema": KnowledgeNode(
            id="periphocal_edema",
            type=NodeType.FINDING,
            label="Periphocal Edema",
        ),
    }

    session.knowledge_nodes = nodes

    # Create contradiction: required evidence missing
    contradiction = DetectedContradiction(
        id="contra_missing_edema",
        contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
        severity=ContradictionSeverity.HIGH,
        left_entity_id="hypothesis_mass",
        affected_hypothesis_ids=("hypothesis_mass",),
        reason="Mass Lesion requires Periphocal Edema",
        blocks_stable_output=True,
    )

    # Generate checks
    checks = session.check_generator._generate_for_missing_evidence(
        contradiction, nodes, {}, 1
    )

    if checks:
        check = checks[0]
        session.check_generator.checks[check.id] = check

        print("Situation:")
        print("  Diagnosis: Mass Lesion")
        print("  Missing:   Periphocal Edema (REQUIRED)")
        print()

        print("Generated Check:")
        preview = session.preview_answer(check.id, "YES", 0.9)
        print_check(check, preview)

        print("\nLinked Contradictions:")
        print(f"  {contradiction.id}")


def scenario_b_scope_ambiguity():
    """Scenario B: LOCAL vs BACKGROUND scope ambiguity"""
    print_section("SCENARIO B: LOCAL/BACKGROUND Scope Ambiguity")

    session = CognitiveSession("case_b_scope_ambiguity")
    session.start()

    nodes = {
        "hypothesis_focal": KnowledgeNode(
            id="hypothesis_focal",
            type=NodeType.DIAGNOSIS,
            label="Focal Mass",
        ),
        "edema": KnowledgeNode(
            id="edema",
            type=NodeType.FINDING,
            label="Edema",
        ),
    }

    session.knowledge_nodes = nodes

    # Create scope conflict
    contradiction = DetectedContradiction(
        id="contra_scope_edema",
        contradiction_type=ContradictionType.SCOPE_CONFLICT,
        severity=ContradictionSeverity.MEDIUM,
        left_entity_id="edema",
        affected_hypothesis_ids=("hypothesis_focal",),
        reason="Edema scope unclear (LOCAL vs BACKGROUND)",
        blocks_stable_output=True,
    )

    checks = session.check_generator._generate_for_scope_conflict(
        contradiction, nodes, [], 1
    )

    if checks:
        check = checks[0]
        session.check_generator.checks[check.id] = check

        print("Situation:")
        print("  Finding:  Edema")
        print("  Problem:  Is it LOCAL (around lesion) or BACKGROUND (diffuse)?")
        print()

        print("Generated Check:")
        preview_local = session.preview_answer(check.id, "LOCAL", 0.9)
        print_check(check, preview_local)

        print("\nAlternative Answers:")
        preview_background = session.preview_answer(check.id, "BACKGROUND", 0.9)
        print(f"  NO (BACKGROUND) → {preview_background['explanation']}")


def scenario_c_context_conflict():
    """Scenario C: Context conflict (imaging phase)"""
    print_section("SCENARIO C: Context Conflict (Imaging Phase)")

    session = CognitiveSession("case_c_context_conflict")
    session.start()

    nodes = {
        "hypothesis_hemorrhage": KnowledgeNode(
            id="hypothesis_hemorrhage",
            type=NodeType.DIAGNOSIS,
            label="Hemorrhage",
        ),
        "hyperdensity": KnowledgeNode(
            id="hyperdensity",
            type=NodeType.FINDING,
            label="Hyperdensity",
        ),
    }

    session.knowledge_nodes = nodes

    # Create context conflict
    contradiction = DetectedContradiction(
        id="contra_phase_conflict",
        contradiction_type=ContradictionType.CONTEXT_CONFLICT,
        severity=ContradictionSeverity.HIGH,
        left_entity_id="hyperdensity",
        affected_hypothesis_ids=("hypothesis_hemorrhage",),
        reason="Series labeled both NONCONTRAST and VENOUS",
        blocks_stable_output=True,
    )

    checks = session.check_generator._generate_for_context_conflict(
        contradiction, [], 1
    )

    if checks:
        check = checks[0]
        session.check_generator.checks[check.id] = check

        print("Situation:")
        print("  Finding:  Hyperdensity")
        print("  Problem:  Series metadata conflicting (noncontrast vs venous phase)")
        print()

        print("Generated Check:")
        preview = session.preview_answer(check.id, "NONCONTRAST", 0.95)
        print_check(check, preview)

        print("\nImaging Phase Options:")
        for opt in check.answer_options:
            print(f"  - {opt.label}")


def scenario_d_competing_hypotheses():
    """Scenario D: Competing hypotheses - infection vs organizing pneumonia"""
    print_section("SCENARIO D: Competing Hypotheses — Discrimination")

    session = CognitiveSession("case_d_competing")
    session.start()

    nodes = {
        "infection": KnowledgeNode(
            id="infection",
            type=NodeType.DIAGNOSIS,
            label="Infection",
            required_evidence=["consolidation", "air_bronchogram"],
        ),
        "organizing_pneumonia": KnowledgeNode(
            id="organizing_pneumonia",
            type=NodeType.DIAGNOSIS,
            label="Organizing Pneumonia",
            required_evidence=["consolidation", "tree_in_bud"],
        ),
        "consolidation": KnowledgeNode(
            id="consolidation",
            type=NodeType.FINDING,
            label="Consolidation",
        ),
        "air_bronchogram": KnowledgeNode(
            id="air_bronchogram",
            type=NodeType.FINDING,
            label="Air Bronchogram",
        ),
        "tree_in_bud": KnowledgeNode(
            id="tree_in_bud",
            type=NodeType.FINDING,
            label="Tree-in-Bud Pattern",
        ),
    }

    session.knowledge_nodes = nodes

    print("Situation:")
    print("  Hypothesis A: Infection (requires: consolidation, air_bronchogram)")
    print("  Hypothesis B: Organizing Pneumonia (requires: consolidation, tree_in_bud)")
    print("  Common:       Consolidation present")
    print("  Discriminator: Air Bronchogram vs Tree-in-Bud")
    print()

    # Generate discriminating checks
    checks = session.check_generator.generate_discriminating_checks(
        ["infection", "organizing_pneumonia"],
        nodes,
        {},
        1,
    )

    if checks:
        check = checks[0]
        session.check_generator.checks[check.id] = check

        print("Generated Discriminating Check:")
        preview_yes = session.preview_answer(check.id, "YES", 0.9)
        print_check(check, preview_yes)

        print("\nExpected Effects:")
        print(f"  YES:        Supports {check.affected_hypothesis_ids[0]}")
        print(f"  NO:         Supports {check.affected_hypothesis_ids[1]}")
        print(f"  UNCERTAIN:  Leaves both hypotheses active")


def scenario_e_uncertain_answer():
    """Scenario E: UNCERTAIN answer workflow"""
    print_section("SCENARIO E: UNCERTAIN Answer → UNRESOLVED Check")

    session = CognitiveSession("case_e_uncertain")
    session.start()

    nodes = {
        "hypothesis_ggo": KnowledgeNode(
            id="hypothesis_ggo",
            type=NodeType.DIAGNOSIS,
            label="Ground Glass Opacity",
            required_evidence=["bilateral_presence"],
        ),
        "bilateral_presence": KnowledgeNode(
            id="bilateral_presence",
            type=NodeType.FINDING,
            label="Bilateral Presence",
        ),
    }

    session.knowledge_nodes = nodes

    contradiction = DetectedContradiction(
        id="contra_bilateral",
        contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
        severity=ContradictionSeverity.MEDIUM,
        left_entity_id="hypothesis_ggo",
        affected_hypothesis_ids=("hypothesis_ggo",),
        reason="Bilateral presence not confirmed",
        blocks_stable_output=False,
    )

    checks = session.check_generator._generate_for_missing_evidence(
        contradiction, nodes, {}, 1
    )

    if checks:
        check = checks[0]
        session.check_generator.checks[check.id] = check

        print("Situation:")
        print("  Finding: Ground Glass Opacity")
        print("  Question: Is it bilateral?")
        print()

        print("User answers: UNCERTAIN (cannot determine from current images)")
        print()

        # Answer with UNCERTAIN
        session.answer_check(check.id, "UNCERTAIN", 0.0)
        answered = session.check_generator.get_check_by_id(check.id)

        print(f"Check Status After UNCERTAIN Answer: {answered.status.value}")
        print()

        print("Expected Behavior:")
        print("  ✓ Check status = UNRESOLVED")
        print("  ✓ Question remains in PENDING state")
        print("  ✓ Contradiction remains ACTIVE")
        print("  ✓ Awaits more information (e.g., follow-up imaging)")
        print()

        print("Check State:")
        print(f"  Status:     {answered.status.value}")
        print(f"  Answer:     {answered.answer}")
        print(f"  Confidence: {answered.answer_confidence}")

        # Check history
        stats = session.history.get_stats()
        print(f"\nHistory Events: {stats['total_events']}")


def benchmark_small():
    """Quick benchmark: 10 contradictions"""
    print_section("BENCHMARK: 10 Contradictions")

    import time

    generator = CheckGenerator()
    nodes = {
        f"node_{i}": KnowledgeNode(
            id=f"node_{i}",
            type=NodeType.FINDING,
            label=f"Finding {i}",
            required_evidence=[f"node_{i+1}"] if i < 9 else [],
        )
        for i in range(10)
    }

    contradictions = [
        DetectedContradiction(
            id=f"contra_{i}",
            contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
            severity=ContradictionSeverity.MEDIUM,
            left_entity_id=f"node_{i}",
            affected_hypothesis_ids=(f"node_{i}",),
            reason=f"Missing evidence for node {i}",
            blocks_stable_output=False,
        )
        for i in range(10)
    ]

    print("Generating checks from 10 contradictions...")
    start = time.time()

    all_checks = []
    for contra in contradictions:
        checks = generator.generate_from_contradiction(
            contra, nodes=nodes, node_states={}, context_facts=[], iteration=1
        )
        all_checks.extend(checks)

    before_dedup = len(all_checks)
    deduped = generator._deduplicate(all_checks)
    after_dedup = len(deduped)

    elapsed = time.time() - start

    print(f"\nResults:")
    print(f"  Checks before dedup:  {before_dedup}")
    print(f"  Checks after dedup:   {after_dedup}")
    print(f"  Dedup efficiency:     {(1 - after_dedup/before_dedup)*100:.1f}%")
    print(f"  Generation time:      {elapsed*1000:.2f}ms")
    print(f"  Time per contradiction: {(elapsed/10)*1000:.2f}ms")


def main():
    """Run all demonstrations"""
    print("\n" + "="*80)
    print("  PHASE 2C CHECK GENERATOR — DEMONSTRATION SCENARIOS")
    print("="*80)

    scenario_a_missing_evidence()
    scenario_b_scope_ambiguity()
    scenario_c_context_conflict()
    scenario_d_competing_hypotheses()
    scenario_e_uncertain_answer()
    benchmark_small()

    print("\n" + "="*80)
    print("  ALL SCENARIOS COMPLETE")
    print("="*80 + "\n")


if __name__ == "__main__":
    main()
