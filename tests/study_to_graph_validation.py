"""PHASE 14 STEP 3: Study to Graph Validation

Validate full chain:
  Russian clinical text
  → parse_to_study()
  → Study with Findings
  → Study.all_active_nodes()
  → ClinicalGraphEngine.choose_next_question()

Test 10 real clinical phrases with manual validation.
"""

import sys
import json
from pathlib import Path
from datetime import datetime

# Add source to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from ayra.core.clinical_parser import parse_to_study
from ayra.core.question_engine import QuestionEngine
from ayra.core.clinical_facts_registry import ClinicalFactsRegistry


# Test cases: 10 real clinical phrases
TEST_CASES = [
    {
        "id": 1,
        "text": "Очаг матового стекла в верхней доле правого легкого субплеврально.",
        "description": "Focal GGO right upper subpleural",
    },
    {
        "id": 2,
        "text": "В S2 справа определяется симптом дерева в почках, каверн нет.",
        "description": "Tree-in-bud right S2, no cavitation",
    },
    {
        "id": 3,
        "text": "В S10 слева определяется консолидация с воздушной бронхограммой.",
        "description": "Consolidation left S10 with air bronchogram",
    },
    {
        "id": 4,
        "text": "В обоих легких базально субплеврально ретикуляция и тракционные бронхоэктазы.",
        "description": "Bilateral reticulation + traction basal subpleural",
    },
    {
        "id": 5,
        "text": "Сотовая перестройка и тракционные бронхоэктазы двусторонне в базальных субплевральных отделах.",
        "description": "Honeycombing + traction bilateral basal subpleural",
    },
    {
        "id": 6,
        "text": "В S2 справа матовое стекло. В S10 слева консолидация с воздушной бронхограммой.",
        "description": "Two findings: GGO right S2, consolidation left S10",
    },
    {
        "id": 7,
        "text": "В верхней доле справа симптом дерева в почках и полости распада.",
        "description": "Tree-in-bud + cavitation right upper",
    },
    {
        "id": 8,
        "text": "Ретикуляция двусторонне базально, сотовая перестройка не определяется.",
        "description": "Bilateral reticulation basal, no honeycombing",
    },
    {
        "id": 9,
        "text": "Матовое стекло субплеврально справа, также определяется консолидация слева.",
        "description": "GGO subpleural right, consolidation left",
    },
    {
        "id": 10,
        "text": "В обоих легких диффузные участки матового стекла, консолидации нет, плеврального выпота нет.",
        "description": "Bilateral diffuse GGO, no consolidation, no pleural effusion",
    },
]


class StudyToGraphValidator:
    """Validate the full Study → Graph chain."""

    def __init__(self):
        """Initialize validator."""
        self.engine = QuestionEngine()
        self.registry = ClinicalFactsRegistry()
        self.results = []

    def validate_case(self, test_case: dict) -> dict:
        """Validate single test case.

        Args:
            test_case: Test case with id, text, description

        Returns:
            Validation result dict
        """
        case_id = test_case["id"]
        text = test_case["text"]
        description = test_case["description"]

        result = {
            "id": case_id,
            "text": text,
            "description": description,
            "timestamp": datetime.now().isoformat(),
            "status": "UNKNOWN",
            "findings_count": 0,
            "findings": [],
            "active_nodes": [],
            "next_question": None,
            "verdict": "UNKNOWN",
            "reason": "",
            "errors": [],
        }

        try:
            # Step 1: Parse to Study
            study = parse_to_study(text)
            result["findings_count"] = len(study.findings)

            # Step 2: Extract findings data
            for finding in study.findings:
                result["findings"].append(finding.to_dict())

            # Step 3: Get active nodes
            active_nodes = study.all_active_nodes()
            result["active_nodes"] = sorted(list(active_nodes))

            # Step 4: Call engine
            next_question = self.engine.select_next_question(
                current_findings=active_nodes,
                clinical_facts_registry=self.registry,
            )

            if next_question:
                result["next_question"] = {
                    "target_feature": next_question.get("target_feature"),
                    "question": next_question.get("question"),
                }

            # Step 5: Classify verdict
            self._classify_result(result)

        except Exception as e:
            result["status"] = "ERROR"
            result["verdict"] = "FAIL"
            result["errors"].append(str(e))
            result["reason"] = f"Exception: {type(e).__name__}: {e}"

        return result

    def _classify_result(self, result: dict) -> None:
        """Classify validation result as PASS/WARN/FAIL.

        Args:
            result: Result dict to classify
        """
        issues = []

        # Check: No crash
        if result["status"] == "ERROR":
            result["verdict"] = "FAIL"
            result["reason"] = "Processing failed with exception"
            return

        # Check: Study parsed
        if result["findings_count"] == 0:
            issues.append("No findings parsed")

        # Check: Active nodes exist
        if not result["active_nodes"]:
            issues.append("No active nodes extracted")

        # Check: Engine returned question
        if not result["next_question"]:
            issues.append("Engine returned no next question")
        elif not result["next_question"].get("question"):
            issues.append("Engine returned incomplete question")

        # Classify
        if not issues:
            result["verdict"] = "PASS"
            result["reason"] = "Full chain working: text → Study → nodes → engine"
        elif len(issues) == 1 and "Engine returned no next question" in issues[0]:
            result["verdict"] = "WARN"
            result["reason"] = f"Minor: {issues[0]}"
        else:
            result["verdict"] = "FAIL"
            result["reason"] = f"Critical issues: {'; '.join(issues)}"

        result["status"] = "COMPLETE"

    def validate_all(self) -> dict:
        """Validate all test cases.

        Returns:
            Summary dict with all results
        """
        print("\n" + "=" * 80)
        print("PHASE 14 STEP 3: Study to Graph Validation")
        print("=" * 80)

        for test_case in TEST_CASES:
            result = self.validate_case(test_case)
            self.results.append(result)

            # Print result
            self._print_result(result)

        # Print summary
        self._print_summary()

        return self._create_summary()

    def _print_result(self, result: dict) -> None:
        """Print single result."""
        print(f"\n{'─' * 80}")
        print(f"Test {result['id']}: {result['description']}")
        print(f"{'─' * 80}")
        print(f"Text: {result['text']}")
        print(f"Status: {result['verdict']}")
        print(f"Reason: {result['reason']}")
        print(f"\nFindings: {result['findings_count']}")
        for i, finding in enumerate(result["findings"], 1):
            print(f"  {i}. {finding.get('pattern')} - "
                  f"{finding.get('laterality')} "
                  f"{finding.get('lobe') or 'lobe'}lobe")

        print(f"\nActive nodes ({len(result['active_nodes'])}):")
        if result["active_nodes"]:
            print(f"  {', '.join(sorted(result['active_nodes']))}")

        if result["next_question"]:
            print(f"\nNext question (target: {result['next_question'].get('target_feature')}):")
            print(f"  {result['next_question'].get('question')}")
        else:
            print(f"\nNext question: [None returned by engine]")

        if result["errors"]:
            print(f"\nErrors:")
            for error in result["errors"]:
                print(f"  - {error}")

    def _print_summary(self) -> None:
        """Print summary statistics."""
        pass_count = sum(1 for r in self.results if r["verdict"] == "PASS")
        warn_count = sum(1 for r in self.results if r["verdict"] == "WARN")
        fail_count = sum(1 for r in self.results if r["verdict"] == "FAIL")

        print(f"\n\n{'=' * 80}")
        print("SUMMARY")
        print(f"{'=' * 80}")
        print(f"Total: {len(self.results)}")
        print(f"PASS:  {pass_count} ({100*pass_count//len(self.results)}%)")
        print(f"WARN:  {warn_count} ({100*warn_count//len(self.results)}%)")
        print(f"FAIL:  {fail_count} ({100*fail_count//len(self.results)}%)")

        # Parser misses
        parser_misses = set()
        for result in self.results:
            if result["findings_count"] == 0:
                parser_misses.add(result["id"])

        if parser_misses:
            print(f"\nParser misses (cases with 0 findings):")
            for case_id in sorted(parser_misses):
                case = next(c for c in TEST_CASES if c["id"] == case_id)
                print(f"  - Case {case_id}: {case['description']}")

        # Engine misses (no question returned)
        engine_misses = set()
        for result in self.results:
            if not result["next_question"]:
                engine_misses.add(result["id"])

        if engine_misses:
            print(f"\nEngine misses (cases with no next question):")
            for case_id in sorted(engine_misses):
                case = next(c for c in TEST_CASES if c["id"] == case_id)
                print(f"  - Case {case_id}: {case['description']}")

    def _create_summary(self) -> dict:
        """Create summary dict."""
        pass_count = sum(1 for r in self.results if r["verdict"] == "PASS")
        warn_count = sum(1 for r in self.results if r["verdict"] == "WARN")
        fail_count = sum(1 for r in self.results if r["verdict"] == "FAIL")

        return {
            "timestamp": datetime.now().isoformat(),
            "total_cases": len(self.results),
            "pass_count": pass_count,
            "warn_count": warn_count,
            "fail_count": fail_count,
            "pass_rate": f"{100*pass_count//len(self.results)}%",
            "results": self.results,
        }

    def save_results(self, filepath: str) -> None:
        """Save results to JSON file.

        Args:
            filepath: Path to save JSON results
        """
        summary = self._create_summary()

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        print(f"\nResults saved to: {filepath}")


if __name__ == "__main__":
    validator = StudyToGraphValidator()
    summary = validator.validate_all()

    # Save results
    output_path = Path(__file__).parent.parent / "clinical_intelligence_factory" / "study_to_graph_validation.json"
    validator.save_results(str(output_path))

    # Exit with appropriate code
    if summary["fail_count"] > 0:
        sys.exit(1)
    else:
        sys.exit(0)
