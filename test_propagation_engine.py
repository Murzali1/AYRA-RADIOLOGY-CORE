#!/usr/bin/env python3
"""
Test Propagation Engine — третий модуль Cognitive Core.

Проверяет что:
1. Pattern nodes активируются по правилам
2. Сохраняются source_nodes
3. propagation_trace показывает сработавшие правила
4. Нет diagnosis, question selection
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core.cognitive_core.activation_mapper import map_finding_to_activations
from src.core.cognitive_core.node_activator import activate_nodes
from src.core.cognitive_core.propagation_engine import propagate


def test_propagation_engine():
    """Запуск теста Propagation Engine"""

    print("=" * 100)
    print("TEST: PROPAGATION ENGINE")
    print("=" * 100)

    # === СОЗДАЕМ FINDING 2 ===
    # Lower Bilateral Subpleural, Reticulation + Honeycombing + Traction Bronchiectasis

    finding_2 = {
        "id": "finding_002",
        "source_frame_id": "frame_002",
        "display_name": "Zone: В нижних долях, обоих лёгких | Findings: ретикуляция, сотовой перестройкой",
        "source_text": "В нижних долях обоих лёгких субплеврально определяется ретикуляция с сотовой перестройкой и тракционными бронхоэктазами",
        "marker_count": 10,
        "locations": ["В нижних долях", "обоих лёгких", "субплеврально"],
        "findings": ["ретикуляция", "сотовой перестройкой", "тракционными", "бронхоэктазами"],
        "modifiers": []
    }

    print("\n" + "=" * 100)
    print("STEP 1: FULL PIPELINE (Activation Mapper → Node Activator → Propagation Engine)")
    print("=" * 100)

    print(f"\nFinding 2: {finding_2['source_text']}")

    # === STEP 1: ACTIVATION MAPPER ===
    print("\n[1/3] Activation Mapper...")
    mapped_activation = map_finding_to_activations(finding_2)
    activated_nodes_list = mapped_activation.get("activated_nodes", [])
    print(f"  ✅ Activated nodes: {len(activated_nodes_list)}")

    # === STEP 2: NODE ACTIVATOR ===
    print("\n[2/3] Node Activator...")
    active_state = activate_nodes(mapped_activation)
    active_nodes = active_state.get("active_nodes", {})
    print(f"  ✅ Active nodes: {len(active_nodes)}")

    # === STEP 3: PROPAGATION ENGINE ===
    print("\n[3/3] Propagation Engine...")
    propagated_state = propagate(active_state)
    propagated_nodes = propagated_state.get("propagated_nodes", {})
    propagation_trace = propagated_state.get("propagation_trace", [])
    print(f"  ✅ Propagated nodes: {len(propagated_nodes)}")
    print(f"  ✅ Rules triggered: {len(propagation_trace)}")

    # === ПРОВЕРКА PROPAGATION TRACE ===
    print("\n" + "=" * 100)
    print("STEP 2: VERIFY PROPAGATION TRACE")
    print("=" * 100)

    print(f"\nRules triggered: {len(propagation_trace)}")
    for i, trace in enumerate(propagation_trace, 1):
        rule = trace.get("rule")
        description = trace.get("description")
        pattern = trace.get("pattern")
        activation = trace.get("activation")
        print(f"\n  Rule {rule}: {description}")
        print(f"    → Pattern: {pattern}")
        print(f"    → Activation: {activation}")

    # === ПРОВЕРКА PATTERN NODES ===
    print("\n" + "=" * 100)
    print("STEP 3: VERIFY PATTERN NODES")
    print("=" * 100)

    print(f"\nPropagated nodes: {list(propagated_nodes.keys())}")

    checks = []

    # Проверяем fibrotic_ild_pattern
    if "fibrotic_ild_pattern" in propagated_nodes:
        fibrotic = propagated_nodes["fibrotic_ild_pattern"]
        checks.append("✅ fibrotic_ild_pattern: present")

        # Проверяем структуру
        if fibrotic.get("state") == "PROPAGATED":
            checks.append("   ✅ state: PROPAGATED")
        else:
            checks.append(f"   ❌ state: {fibrotic.get('state')} (should be PROPAGATED)")

        # Проверяем activation
        if fibrotic.get("activation") == 0.9:
            checks.append("   ✅ activation: 0.9 (from Rule 2)")
        else:
            checks.append(f"   ⚠️  activation: {fibrotic.get('activation')} (expected 0.9)")

        # Проверяем source_nodes
        source_nodes = fibrotic.get("source_nodes", [])
        expected_sources = ["reticulation", "honeycombing", "traction_bronchiectasis"]
        if set(source_nodes) == set(expected_sources):
            checks.append(f"   ✅ source_nodes: {source_nodes}")
        else:
            checks.append(f"   ❌ source_nodes: {source_nodes} (expected {expected_sources})")

        # Проверяем source_rules
        source_rules = fibrotic.get("source_rules", [])
        if 2 in source_rules:
            checks.append(f"   ✅ source_rules: {source_rules}")
        else:
            checks.append(f"   ❌ source_rules: {source_rules} (expected Rule 2)")
    else:
        checks.append("❌ fibrotic_ild_pattern: MISSING")

    # Проверяем uip_pattern
    if "uip_pattern" in propagated_nodes:
        uip = propagated_nodes["uip_pattern"]
        checks.append("\n✅ uip_pattern: present")

        # Проверяем структуру
        if uip.get("state") == "PROPAGATED":
            checks.append("   ✅ state: PROPAGATED")
        else:
            checks.append(f"   ❌ state: {uip.get('state')} (should be PROPAGATED)")

        # Проверяем activation
        if uip.get("activation") == 0.85:
            checks.append("   ✅ activation: 0.85 (from Rule 3)")
        else:
            checks.append(f"   ⚠️  activation: {uip.get('activation')} (expected 0.85)")

        # Проверяем source_nodes
        source_nodes = uip.get("source_nodes", [])
        if "fibrotic_ild_pattern" in source_nodes and "bilateral_lower_lobes" in source_nodes:
            checks.append(f"   ✅ source_nodes includes pattern + location nodes")
        else:
            checks.append(f"   ❌ source_nodes: {source_nodes}")

        # Проверяем source_rules
        source_rules = uip.get("source_rules", [])
        if 3 in source_rules:
            checks.append(f"   ✅ source_rules: {source_rules}")
        else:
            checks.append(f"   ❌ source_rules: {source_rules} (expected Rule 3)")
    else:
        checks.append("\n❌ uip_pattern: MISSING")

    for check in checks:
        print(check)

    # === ПРОВЕРКА SCOPE (НЕ diagnosis, questions) ===
    print("\n" + "=" * 100)
    print("STEP 4: SCOPE CHECK (Verify: NO diagnosis, NO questions)")
    print("=" * 100)

    test_passed = True

    # Проверяем что нет diagnosis nodes
    diagnosis_keywords = ["disease", "diagnosis_uip", "confidence_uip", "diagnosis"]
    found_diagnosis = []
    for node_id in propagated_nodes.keys():
        for keyword in diagnosis_keywords:
            if keyword.lower() in node_id.lower():
                found_diagnosis.append(node_id)

    if found_diagnosis:
        print(f"❌ Found diagnosis nodes: {found_diagnosis}")
        print(f"   Propagation Engine should NOT generate diagnosis!")
        test_passed = False
    else:
        print(f"✅ No diagnosis nodes generated (patterns only, not diagnoses)")

    # Проверяем что нет question nodes
    question_keywords = ["question", "next_q", "query"]
    found_questions = []
    for node_id in propagated_nodes.keys():
        for keyword in question_keywords:
            if keyword.lower() in node_id.lower():
                found_questions.append(node_id)

    if found_questions:
        print(f"❌ Found question nodes: {found_questions}")
        print(f"   Propagation Engine should NOT select questions!")
        test_passed = False
    else:
        print(f"✅ No question nodes generated (question engine not implemented)")

    # Проверяем что все nodes имеют state PROPAGATED
    all_states = {node.get("state") for node in propagated_nodes.values()}
    if all_states <= {"PROPAGATED"}:
        print(f"✅ All states are PROPAGATED: {all_states}")
    else:
        print(f"⚠️  Mixed states: {all_states}")

    # === ИТОГОВЫЙ РЕЗУЛЬТАТ ===
    print("\n" + "=" * 100)
    if test_passed and len(propagated_nodes) == 2:
        print("✅ PROPAGATION ENGINE TEST PASSED")
    else:
        print("❌ PROPAGATION ENGINE TEST FAILED")
    print("=" * 100)

    # === ВЫВОД PROPAGATION STATE В JSON ===
    print("\n" + "=" * 100)
    print("DETAILED PROPAGATION STATE OUTPUT")
    print("=" * 100)
    print(json.dumps(propagated_state, indent=2, ensure_ascii=False))

    return test_passed


if __name__ == "__main__":
    success = test_propagation_engine()
    sys.exit(0 if success else 1)
