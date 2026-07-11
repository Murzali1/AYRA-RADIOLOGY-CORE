#!/usr/bin/env python3
"""
Test Node Activator — второй модуль Cognitive Core.

Проверяет что:
1. activated_nodes становятся ACTIVE
2. activation сохраняется
3. node_type сохраняется
4. source_text сохраняется
5. Нет diagnosis, propagation, question selection
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core.cognitive_core.activation_mapper import map_finding_to_activations
from src.core.cognitive_core.node_activator import activate_nodes


def test_node_activator():
    """Запуск теста Node Activator"""

    print("=" * 100)
    print("TEST: NODE ACTIVATOR")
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
    print("STEP 1: MAP FINDING TO ACTIVATIONS (Activation Mapper)")
    print("=" * 100)

    print(f"\nFinding 2: {finding_2['source_text']}")

    # Маппируем Finding на activated_nodes
    mapped_activation = map_finding_to_activations(finding_2)
    activated_nodes_list = mapped_activation.get("activated_nodes", [])

    print(f"\nActivated nodes: {len(activated_nodes_list)}")
    for node in activated_nodes_list:
        print(f"  • {node['node_id']:30} (type: {node['node_type']:10}) activation: {node['activation']}")

    # === АКТИВИРУЕМ УЗЛЫ ===
    print("\n" + "=" * 100)
    print("STEP 2: ACTIVATE NODES (Node Activator)")
    print("=" * 100)

    print("\nActivating nodes from mapped_activation...")
    active_state = activate_nodes(mapped_activation)

    active_nodes = active_state.get("active_nodes", {})
    activation_order = active_state.get("activation_order", [])
    node_count = active_state.get("node_count", 0)

    print(f"\nActive nodes count: {node_count}")
    print(f"Activation order: {activation_order}")

    # === ПРОВЕРКА РЕЗУЛЬТАТОВ ===
    print("\n" + "=" * 100)
    print("STEP 3: VERIFY ACTIVE NODES STATE")
    print("=" * 100)

    expected_nodes = ["reticulation", "honeycombing", "traction_bronchiectasis", "bilateral_lower_lobes", "subpleural_distribution"]
    checks = []

    print(f"\nExpected nodes: {expected_nodes}")
    print(f"Actual nodes: {list(active_nodes.keys())}")

    # Проверяем каждый ожидаемый узел
    for expected in expected_nodes:
        if expected in active_nodes:
            node_state = active_nodes[expected]
            checks.append(f"✅ {expected}: present")

            # Проверяем структуру узла
            required_fields = ["node_id", "node_type", "activation", "state", "source_text"]
            for field in required_fields:
                if field in node_state:
                    checks.append(f"   ✅ {field}: {node_state[field]}")
                else:
                    checks.append(f"   ❌ {field}: MISSING")

            # Проверяем state = ACTIVE
            if node_state.get("state") == "ACTIVE":
                checks.append(f"   ✅ state: ACTIVE (correct)")
            else:
                checks.append(f"   ❌ state: {node_state.get('state')} (should be ACTIVE)")

            # Проверяем activation
            if node_state.get("activation") == 1.0:
                checks.append(f"   ✅ activation: 1.0")
            else:
                checks.append(f"   ⚠️  activation: {node_state.get('activation')} (expected 1.0)")
        else:
            checks.append(f"❌ {expected}: MISSING")

    for check in checks:
        print(check)

    # === ПРОВЕРКА SCOPE (НЕ diagnosis, propagation, question selection) ===
    print("\n" + "=" * 100)
    print("STEP 4: SCOPE CHECK (Verify: NO diagnosis, propagation, questions)")
    print("=" * 100)

    test_passed = True

    # Проверяем что нет диагностических узлов
    diagnostic_keywords = ["UIP", "NSIP", "OP", "HP", "diagnosis", "hypothesis"]
    found_diagnostic = []
    for node_id in active_nodes.keys():
        for keyword in diagnostic_keywords:
            if keyword.lower() in node_id.lower():
                found_diagnostic.append(node_id)

    if found_diagnostic:
        print(f"❌ Found diagnostic nodes: {found_diagnostic}")
        print(f"   Node Activator should NOT generate diagnosis!")
        test_passed = False
    else:
        print(f"✅ No diagnostic nodes generated (correct)")

    # Проверяем что нет вопросов
    question_keywords = ["question", "next_q", "query"]
    found_questions = []
    for node_id in active_nodes.keys():
        for keyword in question_keywords:
            if keyword.lower() in node_id.lower():
                found_questions.append(node_id)

    if found_questions:
        print(f"❌ Found question nodes: {found_questions}")
        print(f"   Node Activator should NOT select questions!")
        test_passed = False
    else:
        print(f"✅ No question nodes generated (correct)")

    # Проверяем что state только ACTIVE (нет propagation)
    node_states = {node.get("state") for node in active_nodes.values()}
    if node_states <= {"ACTIVE"}:
        print(f"✅ Only ACTIVE state (no propagation): {node_states}")
    else:
        print(f"⚠️  Multiple states found: {node_states} (no propagation, but may indicate different issue)")

    # === ПРОВЕРКА ACTIVATION ORDER ===
    print("\n" + "=" * 100)
    print("STEP 5: VERIFY ACTIVATION ORDER")
    print("=" * 100)

    print(f"\nActivation order: {activation_order}")

    if len(activation_order) == len(expected_nodes):
        print(f"✅ Correct order length: {len(activation_order)}")
    else:
        print(f"❌ Wrong order length: {len(activation_order)} (expected {len(expected_nodes)})")
        test_passed = False

    # Проверяем что все узлы в порядке
    if all(node in activation_order for node in expected_nodes):
        print(f"✅ All expected nodes in activation_order")
    else:
        missing = [n for n in expected_nodes if n not in activation_order]
        print(f"❌ Missing from activation_order: {missing}")
        test_passed = False

    # === ИТОГОВЫЙ РЕЗУЛЬТАТ ===
    print("\n" + "=" * 100)
    if test_passed and len(active_nodes) == len(expected_nodes):
        print("✅ NODE ACTIVATOR TEST PASSED")
    else:
        print("❌ NODE ACTIVATOR TEST FAILED")
    print("=" * 100)

    # === ВЫВОД ACTIVE STATE В JSON ===
    print("\n" + "=" * 100)
    print("DETAILED ACTIVE STATE OUTPUT")
    print("=" * 100)
    print(json.dumps(active_state, indent=2, ensure_ascii=False))

    return test_passed


if __name__ == "__main__":
    success = test_node_activator()
    sys.exit(0 if success else 1)
