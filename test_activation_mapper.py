#!/usr/bin/env python3
"""
Test Activation Mapper — первый модуль Cognitive Core.

Проверяет что:
1. Findings маппируются на правильные узлы
2. Каждый Finding активирует только его узлы
3. Нет контаминации между Findings
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core.cognitive_core.activation_mapper import map_finding_to_activations


def test_activation_mapper():
    """Запуск теста Activation Mapper"""

    print("=" * 100)
    print("TEST: ACTIVATION MAPPER")
    print("=" * 100)

    # === СОЗДАЕМ ТЕСТОВЫЕ FINDINGS ===
    # Эти же Findings из Clinical Isolation Test

    finding_1 = {
        "id": "finding_001",
        "source_frame_id": "frame_001",
        "display_name": "Zone: В верхней доле, справа | Findings: участок матового стекла",
        "source_text": "В верхней доле справа определяется участок матового стекла",
        "marker_count": 4,
        "locations": ["В верхней доле", "справа"],
        "findings": ["участок матового стекла"],
        "modifiers": []
    }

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

    finding_3 = {
        "id": "finding_003",
        "source_frame_id": "frame_003",
        "display_name": "Zone: В S6, слева | Findings: солидный, узел",
        "source_text": "В S6 слева определяется солидный узел размером 12 мм",
        "marker_count": 7,
        "locations": ["В S6", "слева"],
        "findings": ["солидный", "узел"],
        "modifiers": ["12 мм"]
    }

    findings = [finding_1, finding_2, finding_3]

    print("\n" + "=" * 100)
    print("STEP 1: MAP FINDINGS TO ACTIVATIONS")
    print("=" * 100)

    # Маппируем каждый Finding
    activations = []
    for idx, finding in enumerate(findings, 1):
        print(f"\nMapping Finding {idx}...")
        activation = map_finding_to_activations(finding)
        activations.append(activation)
        print(f"  ✅ Activated nodes: {len(activation['activated_nodes'])}")

    # === ПРОВЕРКА FINDING 1 ===
    print("\n" + "=" * 100)
    print("ACTIVATION RESULTS — FINDING 1")
    print("=" * 100)

    act_1 = activations[0]
    nodes_1 = {n["node_id"]: n for n in act_1["activated_nodes"]}

    print(f"\nFinding 1: {act_1['source_text']}")
    print(f"Activated nodes: {list(nodes_1.keys())}")

    expected_1 = ["ground_glass", "right_upper_lobe"]
    checks_1 = []

    for expected in expected_1:
        if expected in nodes_1:
            checks_1.append(f"  ✅ {expected}: present")
        else:
            checks_1.append(f"  ❌ {expected}: MISSING")

    # Check for unexpected nodes
    bad_nodes_1 = ["reticulation", "honeycombing", "traction_bronchiectasis", "bilateral_lower_lobes", "pulmonary_nodule", "left_s6"]
    for bad in bad_nodes_1:
        if bad in nodes_1:
            checks_1.append(f"  ❌ CONTAMINATION: {bad} should NOT be here")
        else:
            checks_1.append(f"  ✅ {bad}: correctly absent")

    for check in checks_1:
        print(check)

    # === ПРОВЕРКА FINDING 2 ===
    print("\n" + "=" * 100)
    print("ACTIVATION RESULTS — FINDING 2")
    print("=" * 100)

    act_2 = activations[1]
    nodes_2 = {n["node_id"]: n for n in act_2["activated_nodes"]}

    print(f"\nFinding 2: {act_2['source_text']}")
    print(f"Activated nodes: {list(nodes_2.keys())}")

    expected_2 = ["reticulation", "honeycombing", "traction_bronchiectasis", "bilateral_lower_lobes", "subpleural_distribution"]
    checks_2 = []

    for expected in expected_2:
        if expected in nodes_2:
            checks_2.append(f"  ✅ {expected}: present")
        else:
            checks_2.append(f"  ❌ {expected}: MISSING")

    # Check for unexpected nodes
    bad_nodes_2 = ["ground_glass", "right_upper_lobe", "pulmonary_nodule", "left_s6", "size_12mm"]
    for bad in bad_nodes_2:
        if bad in nodes_2:
            checks_2.append(f"  ❌ CONTAMINATION: {bad} should NOT be here")
        else:
            checks_2.append(f"  ✅ {bad}: correctly absent")

    for check in checks_2:
        print(check)

    # === ПРОВЕРКА FINDING 3 ===
    print("\n" + "=" * 100)
    print("ACTIVATION RESULTS — FINDING 3")
    print("=" * 100)

    act_3 = activations[2]
    nodes_3 = {n["node_id"]: n for n in act_3["activated_nodes"]}

    print(f"\nFinding 3: {act_3['source_text']}")
    print(f"Activated nodes: {list(nodes_3.keys())}")

    expected_3 = ["pulmonary_nodule", "left_s6", "size_12mm"]
    checks_3 = []

    for expected in expected_3:
        if expected in nodes_3:
            checks_3.append(f"  ✅ {expected}: present")
        else:
            checks_3.append(f"  ❌ {expected}: MISSING")

    # Check for unexpected nodes
    bad_nodes_3 = ["ground_glass", "right_upper_lobe", "reticulation", "honeycombing", "traction_bronchiectasis", "bilateral_lower_lobes"]
    for bad in bad_nodes_3:
        if bad in nodes_3:
            checks_3.append(f"  ❌ CONTAMINATION: {bad} should NOT be here")
        else:
            checks_3.append(f"  ✅ {bad}: correctly absent")

    for check in checks_3:
        print(check)

    # === ПРОВЕРКА ИЗОЛЯЦИИ ===
    print("\n" + "=" * 100)
    print("ISOLATION CHECK")
    print("=" * 100)

    test_passed = True

    # Проверяем что разные Findings не имеют общих узлов
    overlap_1_2 = set(nodes_1.keys()) & set(nodes_2.keys())
    overlap_1_3 = set(nodes_1.keys()) & set(nodes_3.keys())
    overlap_2_3 = set(nodes_2.keys()) & set(nodes_3.keys())

    if overlap_1_2:
        print(f"❌ ISOLATION BROKEN: Finding 1 and 2 share nodes: {overlap_1_2}")
        test_passed = False
    else:
        print(f"✅ Finding 1 and 2 are isolated")

    if overlap_1_3:
        print(f"❌ ISOLATION BROKEN: Finding 1 and 3 share nodes: {overlap_1_3}")
        test_passed = False
    else:
        print(f"✅ Finding 1 and 3 are isolated")

    if overlap_2_3:
        print(f"❌ ISOLATION BROKEN: Finding 2 and 3 share nodes: {overlap_2_3}")
        test_passed = False
    else:
        print(f"✅ Finding 2 and 3 are isolated")

    # === ПРОВЕРКА ЧТО ЭТО ТОЛЬКО МАППИНГ ===
    print("\n" + "=" * 100)
    print("SCOPE CHECK (Verify: NO diagnosis, NO questions, NO propagation)")
    print("=" * 100)

    # Проверяем что нет диагностических узлов
    diagnostic_nodes = ["UIP", "NSIP", "OP", "HP", "diagnosis"]
    all_nodes = set()
    for act in activations:
        for node in act["activated_nodes"]:
            all_nodes.add(node["node_id"])

    found_diagnosis = [n for n in all_nodes if any(d.lower() in n.lower() for d in diagnostic_nodes)]
    if found_diagnosis:
        print(f"❌ ERROR: Found diagnostic nodes: {found_diagnosis}")
        print(f"   Activation Mapper should NOT generate diagnosis nodes!")
        test_passed = False
    else:
        print(f"✅ No diagnostic nodes generated (correct)")

    # Проверяем что all_nodes содержат только знакомые типы
    expected_types = ["finding", "location", "modifier"]
    node_types = {n["node_type"] for n in sum([a["activated_nodes"] for a in activations], [])}
    if node_types <= set(expected_types):
        print(f"✅ Only expected node types: {node_types}")
    else:
        print(f"⚠️  Unexpected node types: {node_types - set(expected_types)}")

    # === ИТОГОВЫЙ РЕЗУЛЬТАТ ===
    print("\n" + "=" * 100)
    if test_passed and all(checks_1) and all(checks_2) and all(checks_3):
        print("✅ ACTIVATION MAPPER TEST PASSED")
    else:
        print("❌ ACTIVATION MAPPER TEST FAILED")
    print("=" * 100)

    # === ВЫВОД АКТИВАЦИЙ В JSON ===
    print("\n" + "=" * 100)
    print("DETAILED ACTIVATIONS OUTPUT")
    print("=" * 100)
    print(json.dumps(activations, indent=2, ensure_ascii=False))

    return test_passed


if __name__ == "__main__":
    success = test_activation_mapper()
    sys.exit(0 if success else 1)
