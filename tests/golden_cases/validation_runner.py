#!/usr/bin/env python3
"""
Golden Clinical Validation Runner

Автоматически тестирует все клинические случаи через Cognitive Core pipeline.

Проверяет:
1. Какие узлы активировались
2. Какие паттерны были созданы
3. Какие гипотезы были сгенерированы
4. Какой следующий вопрос был выбран

Создаёт отчёт PASS/FAIL для каждого случая и итоговую статистику.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List
from dataclasses import dataclass, asdict
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.core.cognitive_core.activation_mapper import map_finding_to_activations
from src.core.cognitive_core.node_activator import activate_nodes
from src.core.cognitive_core.propagation_engine import propagate
from src.core.cognitive_core.hypothesis_engine import generate_hypotheses
from src.core.cognitive_core.question_selection_engine import select_next_question


@dataclass
class ValidationResult:
    """Результат валидации одного case"""
    case_id: str
    category: str
    title: str
    status: str  # PASS, FAIL, UNKNOWN
    activated_nodes: int
    expected_nodes: int
    nodes_match: bool
    activated_patterns: List[str]
    expected_patterns: List[str]
    patterns_match: bool
    activated_hypothesis: str
    expected_hypothesis: str
    hypothesis_match: bool
    next_question_target: str
    expected_question_target: str
    question_match: bool
    errors: List[str]


def create_synthetic_finding(findings_list: List[str], case_id: str) -> Dict[str, Any]:
    """
    Создаёт синтетический Finding из списка описаний.

    Это упрощённая версия для testing — в реальной системе Finding приходит
    из ObservationFrameBuilder и /analyze API.

    Разделяет findings и locations, извлекая location информацию даже из комбинированных items.
    """
    combined_text = " ".join(findings_list)

    # Location patterns to extract
    location_keywords = {
        'доле', 'долях', 'лоба', 'лобе',
        'верхн', 'нижн',
        'субплевр', 'перибронхо',
        's1', 's6', 's2', 's3', 's4', 's5', 's7', 's8', 's9', 's10',
        'справа', 'слева'
    }

    findings = []
    locations = []
    locations_seen = set()

    for item in findings_list:
        item_lower = item.lower()

        # Check if this item contains location keywords
        found_location = False
        for kw in location_keywords:
            if kw in item_lower:
                found_location = True
                # Extract location info (keep the original item for locations)
                if item not in locations_seen:
                    locations.append(item)
                    locations_seen.add(item)
                break

        # If it contains location, also add it to findings for substring matching
        # If it doesn't contain location, just add to findings
        if item not in findings:
            findings.append(item)

    # Clean up findings to avoid duplication of pure locations
    pure_findings = []
    for item in findings:
        item_lower = item.lower()
        # Keep it if it has clinical terms (not just locations)
        has_clinical = any(term in item_lower for term in [
            'матов', 'сотов', 'ретикул', 'тракцион', 'полост', 'консолид',
            'эмфизем', 'узел', 'кальциф', 'плевраль', 'выпот', 'бронхоэктаз',
            'воздушн', 'архитектур', 'ателектаз', 'кавитац', 'спикул', 'дерево'
        ])
        if has_clinical or item_lower not in ' '.join(locations).lower():
            pure_findings.append(item)

    return {
        "id": f"finding_{case_id}",
        "source_frame_id": f"frame_{case_id}",
        "display_name": f"Golden Case: {case_id}",
        "source_text": combined_text,
        "marker_count": len(findings_list),
        "locations": locations,
        "findings": pure_findings if pure_findings else findings,
        "modifiers": []
    }


def run_case_through_pipeline(case: Dict[str, Any]) -> Dict[str, Any]:
    """
    Запускает один случай через весь Cognitive Core pipeline.

    Возвращает объект со всеми результатами всех пяти модулей.
    """
    case_id = case.get("case_id")

    # Создаём синтетический Finding
    input_findings = case.get("input_findings", [])
    finding = create_synthetic_finding(input_findings, case_id)

    try:
        # === МОДУЛЬ 1: ACTIVATION MAPPER ===
        mapped_activation = map_finding_to_activations(finding)
        activated_nodes = mapped_activation.get("activated_nodes", [])

        # === МОДУЛЬ 2: NODE ACTIVATOR ===
        active_state = activate_nodes(mapped_activation)
        active_nodes = active_state.get("active_nodes", {})

        # === МОДУЛЬ 3: PROPAGATION ENGINE ===
        propagated_state = propagate(active_state)
        propagated_nodes = propagated_state.get("propagated_nodes", {})

        # === МОДУЛЬ 4: HYPOTHESIS ENGINE ===
        hypothesis_result = generate_hypotheses(propagated_state)
        hypotheses = hypothesis_result.get("hypotheses", [])

        # === МОДУЛЬ 5: QUESTION SELECTION ENGINE ===
        question_result = select_next_question(hypothesis_result, propagated_state, active_state)
        next_question = question_result.get("next_question")

        return {
            "success": True,
            "activated_nodes": [node.get("node_id") for node in activated_nodes],
            "active_nodes_dict": active_nodes,
            "propagated_nodes": list(propagated_nodes.keys()),
            "hypotheses": hypotheses,
            "next_question": next_question,
            "error": None
        }

    except Exception as e:
        return {
            "success": False,
            "activated_nodes": [],
            "active_nodes_dict": {},
            "propagated_nodes": [],
            "hypotheses": [],
            "next_question": None,
            "error": str(e)
        }


def validate_case(case: Dict[str, Any], pipeline_result: Dict[str, Any]) -> ValidationResult:
    """
    Сравнивает результаты pipeline с ожиданиями case.

    Возвращает ValidationResult с PASS/FAIL для каждого аспекта.
    """
    case_id = case.get("case_id")
    category = case.get("category", "Unknown")
    title = case.get("title", "")

    errors = []
    status = "PASS"

    # === ПРОВЕРКА: Активированные узлы ===
    expected_nodes = set(case.get("expected_nodes", []))
    activated_nodes = set(pipeline_result.get("activated_nodes", []))
    nodes_match = expected_nodes == activated_nodes

    if not nodes_match:
        errors.append(
            f"Nodes mismatch: expected {expected_nodes}, got {activated_nodes}"
        )
        status = "FAIL"

    # === ПРОВЕРКА: Активированные паттерны ===
    expected_patterns = set(case.get("expected_patterns", []))
    activated_patterns = set(pipeline_result.get("propagated_nodes", []))
    patterns_match = expected_patterns == activated_patterns

    if not patterns_match:
        errors.append(
            f"Patterns mismatch: expected {expected_patterns}, got {activated_patterns}"
        )
        status = "FAIL"

    # === ПРОВЕРКА: Гипотезы ===
    expected_hypothesis = case.get("expected_hypothesis")
    hypotheses = pipeline_result.get("hypotheses", [])
    activated_hypothesis = None
    hypothesis_match = False

    if expected_hypothesis is None:
        # Ожидаем отсутствие гипотез
        if len(hypotheses) == 0:
            hypothesis_match = True
        else:
            errors.append(
                f"Hypothesis mismatch: expected None, got {[h.get('label') for h in hypotheses]}"
            )
            status = "FAIL"
    else:
        # Ожидаем конкретную гипотезу
        for hyp in hypotheses:
            if expected_hypothesis.lower() in hyp.get("label", "").lower():
                activated_hypothesis = hyp.get("label")
                hypothesis_match = True
                break

        if not hypothesis_match:
            errors.append(
                f"Hypothesis mismatch: expected '{expected_hypothesis}', got {[h.get('label') for h in hypotheses]}"
            )
            status = "FAIL"

    # === ПРОВЕРКА: Следующий вопрос ===
    expected_question_target = case.get("expected_next_question_target")
    next_question = pipeline_result.get("next_question")
    next_question_target = next_question.get("target_node") if next_question else None
    question_match = next_question_target == expected_question_target

    if not question_match:
        errors.append(
            f"Question mismatch: expected target '{expected_question_target}', got '{next_question_target}'"
        )
        status = "FAIL"

    # === ОШИБКА В PIPELINE ===
    if not pipeline_result.get("success"):
        errors.insert(0, f"Pipeline error: {pipeline_result.get('error')}")
        status = "FAIL"

    return ValidationResult(
        case_id=case_id,
        category=category,
        title=title,
        status=status,
        activated_nodes=len(activated_nodes),
        expected_nodes=len(expected_nodes),
        nodes_match=nodes_match,
        activated_patterns=sorted(activated_patterns),
        expected_patterns=sorted(expected_patterns),
        patterns_match=patterns_match,
        activated_hypothesis=activated_hypothesis or "None",
        expected_hypothesis=expected_hypothesis or "None",
        hypothesis_match=hypothesis_match,
        next_question_target=next_question_target or "None",
        expected_question_target=expected_question_target or "None",
        question_match=question_match,
        errors=errors
    )


def run_validation_suite() -> Dict[str, Any]:
    """
    Запускает полный набор validation case-ов и создаёт отчёт.
    """

    print("=" * 100)
    print("GOLDEN CLINICAL VALIDATION FRAMEWORK")
    print("=" * 100)

    # Загружаем clinical_cases.json
    cases_file = Path(__file__).parent / "clinical_cases.json"

    if not cases_file.exists():
        print(f"❌ ERROR: {cases_file} not found")
        return {"status": "FAILED", "error": f"Missing {cases_file}"}

    with open(cases_file, "r", encoding="utf-8") as f:
        cases_data = json.load(f)

    all_cases = []
    for category_group in cases_data.get("cases", []):
        all_cases.extend(category_group.get("cases", []))

    print(f"\n📋 Loaded {len(all_cases)} cases from {len(cases_data.get('cases', []))} categories\n")

    # === ЗАПУСК ВСЕХ CASE-ОВ ===
    results = []
    pass_count = 0
    fail_count = 0

    for idx, case in enumerate(all_cases, 1):
        case_id = case.get("case_id")
        category = case.get("category", "Unknown")
        title = case.get("title", "")

        print(f"[{idx:2d}/{len(all_cases)}] {case_id}: {title}...", end=" ", flush=True)

        # Запускаем pipeline
        pipeline_result = run_case_through_pipeline(case)

        # Валидируем результат
        validation = validate_case(case, pipeline_result)
        results.append(validation)

        if validation.status == "PASS":
            print("✅ PASS")
            pass_count += 1
        else:
            print("❌ FAIL")
            fail_count += 1

    # === ИТОГОВЫЙ ОТЧЁТ ===
    print("\n" + "=" * 100)
    print("VALIDATION REPORT")
    print("=" * 100)

    print(f"\nTotal: {len(all_cases)}")
    print(f"  ✅ PASS: {pass_count}")
    print(f"  ❌ FAIL: {fail_count}")
    print(f"  Success Rate: {100 * pass_count // len(all_cases)}%")

    # === ОТЧЁТ ПО КАТЕГОРИЯМ ===
    print("\n" + "=" * 100)
    print("BY CATEGORY")
    print("=" * 100)

    categories = {}
    for result in results:
        if result.category not in categories:
            categories[result.category] = {"pass": 0, "fail": 0}

        if result.status == "PASS":
            categories[result.category]["pass"] += 1
        else:
            categories[result.category]["fail"] += 1

    for category in sorted(categories.keys()):
        stats = categories[category]
        total = stats["pass"] + stats["fail"]
        pct = 100 * stats["pass"] // total if total > 0 else 0
        print(f"{category:40s} {stats['pass']:2d}/{total:2d} ✅ ({pct:3d}%)")

    # === ДЕТАЛЬНЫЙ ОТЧЁТ ПО ОШИБКАМ ===
    failed_results = [r for r in results if r.status == "FAIL"]

    if failed_results:
        print("\n" + "=" * 100)
        print(f"FAILED CASES ({len(failed_results)})")
        print("=" * 100)

        for result in failed_results:
            print(f"\n❌ {result.case_id}: {result.title}")
            print(f"   Category: {result.category}")

            for error in result.errors:
                print(f"   • {error}")

    # === ИТОГОВЫЙ ВЕРДИКТ ===
    print("\n" + "=" * 100)
    if pass_count == len(all_cases):
        print("✅✅✅ ALL CASES PASSED")
        overall_status = "PRODUCTION_READY"
    elif pass_count >= 0.8 * len(all_cases):
        print("⚠️  MOST CASES PASSED (>80%) — Review failures")
        overall_status = "REVIEW_REQUIRED"
    else:
        print("❌ VALIDATION FAILED — Cognitive Core needs fixes")
        overall_status = "BLOCKED"

    print("=" * 100)

    # === JSON ОТЧЁТ ===
    report = {
        "timestamp": datetime.now().isoformat(),
        "status": overall_status,
        "summary": {
            "total_cases": len(all_cases),
            "passed": pass_count,
            "failed": fail_count,
            "success_rate": f"{100 * pass_count // len(all_cases)}%"
        },
        "by_category": categories,
        "detailed_results": [asdict(r) for r in results]
    }

    # Сохраняем JSON
    report_file = Path(__file__).parent / "validation_report.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\n📄 Report saved to: {report_file}")

    return report


if __name__ == "__main__":
    report = run_validation_suite()

    # Exit code: 0 if all pass, 1 if any fail
    sys.exit(0 if report["summary"]["failed"] == 0 else 1)
