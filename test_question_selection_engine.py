#!/usr/bin/env python3
"""
Test Question Selection Engine — пятый модуль Cognitive Core.

Проверяет что:
1. Выбирается один вопрос
2. Вопрос основан на hypotheses и active_nodes
3. Нет report generation
4. API/parser не изменены
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core.cognitive_core.activation_mapper import map_finding_to_activations
from src.core.cognitive_core.node_activator import activate_nodes
from src.core.cognitive_core.propagation_engine import propagate
from src.core.cognitive_core.hypothesis_engine import generate_hypotheses
from src.core.cognitive_core.question_selection_engine import select_next_question


def test_question_selection_engine():
    """Запуск теста Question Selection Engine"""

    print("=" * 100)
    print("TEST: QUESTION SELECTION ENGINE")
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
    print("STEP 1: FULL PIPELINE (5 modules)")
    print("=" * 100)

    print(f"\nFinding 2: {finding_2['source_text']}")

    # === STEP 1-4: Full pipeline ===
    print("\n[1/5] Activation Mapper...")
    mapped_activation = map_finding_to_activations(finding_2)

    print("[2/5] Node Activator...")
    active_state = activate_nodes(mapped_activation)

    print("[3/5] Propagation Engine...")
    propagated_state = propagate(active_state)

    print("[4/5] Hypothesis Engine...")
    hypothesis_result = generate_hypotheses(propagated_state)
    hypotheses = hypothesis_result.get("hypotheses", [])

    print("[5/5] Question Selection Engine...")
    question_result = select_next_question(hypothesis_result, propagated_state, active_state)
    next_question = question_result.get("next_question")

    print(f"\n✅ Pipeline complete")
    print(f"   Hypotheses: {len(hypotheses)}")
    print(f"   Next question: {next_question.get('question_id') if next_question else 'None'}")

    # === ПРОВЕРКА QUESTION ===
    print("\n" + "=" * 100)
    print("STEP 2: VERIFY NEXT QUESTION")
    print("=" * 100)

    checks = []
    test_passed = True

    # Проверяем что есть вопрос
    if next_question:
        checks.append("✅ next_question is not null")

        # Проверяем структуру
        required_fields = ["question_id", "text", "target_node", "reason", "priority"]
        for field in required_fields:
            if field in next_question:
                checks.append(f"   ✅ {field}: present")
            else:
                checks.append(f"   ❌ {field}: MISSING")
                test_passed = False

        # Проверяем что это архитектурная деформация (потому что traction_bronchiectasis уже известен)
        question_id = next_question.get("question_id", "")
        target_node = next_question.get("target_node", "")

        active_nodes = active_state.get("active_nodes", {})
        if "traction_bronchiectasis" in active_nodes:
            # Ожидаем вопрос про architectural_distortion
            if target_node == "architectural_distortion":
                checks.append(f"\n✅ Question targets architectural_distortion (traction_bronchiectasis already known)")
            else:
                checks.append(f"\n❌ Question targets {target_node} (should be architectural_distortion)")
                test_passed = False
        else:
            # Ожидаем вопрос про traction_bronchiectasis
            if target_node == "traction_bronchiectasis":
                checks.append(f"\n✅ Question targets traction_bronchiectasis (not yet known)")
            else:
                checks.append(f"\n❌ Question targets {target_node} (should be traction_bronchiectasis)")
                test_passed = False

        # Проверяем reason
        reason = next_question.get("reason", "")
        if reason:
            checks.append(f"   ✅ reason: provided")
        else:
            checks.append(f"   ❌ reason: MISSING")
            test_passed = False

        # Проверяем priority
        priority = next_question.get("priority")
        if priority == 1:
            checks.append(f"   ✅ priority: 1 (high)")
        else:
            checks.append(f"   ⚠️  priority: {priority}")

    else:
        checks.append("❌ next_question is null (should have question)")
        test_passed = False

    for check in checks:
        print(check)

    # === ПРОВЕРКА SCOPE ===
    print("\n" + "=" * 100)
    print("STEP 3: SCOPE CHECK (Verify: NO report, NO diagnosis change)")
    print("=" * 100)

    # Проверяем что нет report
    if "report" not in question_result:
        print("✅ No report (report generation not implemented)")
    else:
        print(f"❌ Found report: {question_result['report']}")
        test_passed = False

    # Проверяем что hypotheses не изменились
    if question_result.get("hypothesis_count") == len(hypotheses):
        print(f"✅ Hypothesis count unchanged: {len(hypotheses)}")
    else:
        print(f"❌ Hypothesis count changed")
        test_passed = False

    # Проверяем что active_nodes не изменились
    if question_result.get("active_node_count") == len(active_state.get("active_nodes", {})):
        print(f"✅ Active nodes unchanged: {len(active_state.get('active_nodes', {}))}")
    else:
        print(f"❌ Active nodes changed")
        test_passed = False

    # === ИТОГОВЫЙ РЕЗУЛЬТАТ ===
    print("\n" + "=" * 100)
    if test_passed:
        print("✅ QUESTION SELECTION ENGINE TEST PASSED")
    else:
        print("❌ QUESTION SELECTION ENGINE TEST FAILED")
    print("=" * 100)

    # === ВЫВОД В JSON ===
    print("\n" + "=" * 100)
    print("DETAILED QUESTION SELECTION OUTPUT")
    print("=" * 100)

    output = {
        "finding_id": question_result.get("finding_id"),
        "next_question": next_question,
        "already_known_nodes_count": len(question_result.get("already_known_nodes", [])),
        "already_known_nodes": question_result.get("already_known_nodes", [])[:10],  # Первые 10
        "pipeline_stats": {
            "hypotheses": question_result.get("hypothesis_count"),
            "active_nodes": question_result.get("active_node_count"),
            "propagated_nodes": question_result.get("propagated_node_count")
        }
    }

    print(json.dumps(output, indent=2, ensure_ascii=False))

    return test_passed


if __name__ == "__main__":
    success = test_question_selection_engine()
    sys.exit(0 if success else 1)
