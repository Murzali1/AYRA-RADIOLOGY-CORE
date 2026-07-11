#!/usr/bin/env python3
"""
Test Hypothesis Engine — четвёртый модуль Cognitive Core.

Проверяет что:
1. Hypotheses сформированы из pattern nodes
2. Score соответствует activation
3. Supporting nodes сохранены
4. Нет question selection
5. Нет report generation
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core.cognitive_core.activation_mapper import map_finding_to_activations
from src.core.cognitive_core.node_activator import activate_nodes
from src.core.cognitive_core.propagation_engine import propagate
from src.core.cognitive_core.hypothesis_engine import generate_hypotheses


def test_hypothesis_engine():
    """Запуск теста Hypothesis Engine"""

    print("=" * 100)
    print("TEST: HYPOTHESIS ENGINE")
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
    print("STEP 1: FULL PIPELINE (4 modules)")
    print("=" * 100)

    print(f"\nFinding 2: {finding_2['source_text']}")

    # === STEP 1: ACTIVATION MAPPER ===
    print("\n[1/4] Activation Mapper...")
    mapped_activation = map_finding_to_activations(finding_2)
    print(f"  ✅ Activated nodes: {len(mapped_activation.get('activated_nodes', []))}")

    # === STEP 2: NODE ACTIVATOR ===
    print("[2/4] Node Activator...")
    active_state = activate_nodes(mapped_activation)
    print(f"  ✅ Active nodes: {len(active_state.get('active_nodes', {}))}")

    # === STEP 3: PROPAGATION ENGINE ===
    print("[3/4] Propagation Engine...")
    propagated_state = propagate(active_state)
    propagated_nodes = propagated_state.get("propagated_nodes", {})
    print(f"  ✅ Propagated nodes: {len(propagated_nodes)}")

    # === STEP 4: HYPOTHESIS ENGINE ===
    print("[4/4] Hypothesis Engine...")
    hypothesis_result = generate_hypotheses(propagated_state)
    hypotheses = hypothesis_result.get("hypotheses", [])
    print(f"  ✅ Hypotheses: {len(hypotheses)}")

    # === ПРОВЕРКА HYPOTHESES ===
    print("\n" + "=" * 100)
    print("STEP 2: VERIFY HYPOTHESES")
    print("=" * 100)

    print(f"\nGenerated hypotheses: {len(hypotheses)}")

    checks = []
    test_passed = True

    # Проверяем что есть хотя бы одна гипотеза
    if len(hypotheses) >= 1:
        checks.append("✅ At least 1 hypothesis generated")
    else:
        checks.append("❌ No hypotheses generated")
        test_passed = False

    # Проверяем первую гипотезу
    if hypotheses:
        hyp1 = hypotheses[0]
        checks.append(f"\n✅ Hypothesis 1: {hyp1.get('label')}")

        # Проверяем структуру
        required_fields = ["diagnosis_id", "label", "score", "supporting_nodes", "reason"]
        for field in required_fields:
            if field in hyp1:
                checks.append(f"   ✅ {field}: present")
            else:
                checks.append(f"   ❌ {field}: MISSING")
                test_passed = False

        # Проверяем score
        score = hyp1.get("score", 0)
        if score == 0.85:
            checks.append(f"   ✅ score: {score} (correct, from uip_pattern)")
        else:
            checks.append(f"   ⚠️  score: {score} (expected 0.85)")

        # Проверяем supporting_nodes
        supporting = hyp1.get("supporting_nodes", [])
        if "uip_pattern" in supporting:
            checks.append(f"   ✅ supporting_nodes contains uip_pattern")
        else:
            checks.append(f"   ❌ supporting_nodes missing uip_pattern: {supporting}")
            test_passed = False

        # Проверяем что это паттерн-гипотеза, не окончательный диагноз
        label = hyp1.get("label", "").lower()
        if "идиопатический" not in label and "болезнь" not in label:
            checks.append(f"   ✅ Not final diagnosis (pattern hypothesis only)")
        else:
            checks.append(f"   ❌ Looks like final diagnosis (should be pattern only)")
            test_passed = False

    for check in checks:
        print(check)

    # === ПРОВЕРКА SCOPE ===
    print("\n" + "=" * 100)
    print("STEP 3: SCOPE CHECK (Verify: NO questions, NO report)")
    print("=" * 100)

    # Проверяем что нет next_question
    if "next_question" not in hypothesis_result:
        print("✅ No next_question (question selection not implemented)")
    else:
        print(f"❌ Found next_question: {hypothesis_result['next_question']}")
        test_passed = False

    # Проверяем что нет report
    if "report" not in hypothesis_result:
        print("✅ No report (report generation not implemented)")
    else:
        print(f"❌ Found report: {hypothesis_result['report']}")
        test_passed = False

    # Проверяем что нет окончательного диагноза
    for hyp in hypotheses:
        diagnosis_id = hyp.get("diagnosis_id", "").lower()
        if "ipf" in diagnosis_id or "final_diagnosis" in diagnosis_id:
            print(f"❌ Found final diagnosis: {diagnosis_id}")
            test_passed = False

    if not any("ipf" in h.get("diagnosis_id", "").lower() or "final" in h.get("diagnosis_id", "").lower() for h in hypotheses):
        print("✅ No final diagnosis (pattern hypotheses only)")

    # === ИТОГОВЫЙ РЕЗУЛЬТАТ ===
    print("\n" + "=" * 100)
    if test_passed:
        print("✅ HYPOTHESIS ENGINE TEST PASSED")
    else:
        print("❌ HYPOTHESIS ENGINE TEST FAILED")
    print("=" * 100)

    # === ВЫВОД В JSON ===
    print("\n" + "=" * 100)
    print("DETAILED HYPOTHESIS OUTPUT")
    print("=" * 100)
    print(json.dumps(hypothesis_result, indent=2, ensure_ascii=False))

    return test_passed


if __name__ == "__main__":
    success = test_hypothesis_engine()
    sys.exit(0 if success else 1)
