#!/usr/bin/env python3
"""Run Manual Clinical Regression Pack v1.0

PHASE 12: Execute golden clinical test scenarios against AYRA engine.

For each of 30 scenarios:
1. Load known_nodes
2. Call QuestionEngine.select_next_question()
3. Extract target_node from result
4. Compare against expected_next_question_targets
5. Record PASS / FAIL / WARN
6. Save results for analysis

Non-destructive: Audit only, no changes to code or data.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from datetime import datetime

# Add source directories to path
current_dir = Path(__file__).parent
project_root = current_dir.parent
sys.path.insert(0, str(project_root))

from ayra.core.question_engine import QuestionEngine
from ayra.core.clinical_facts_registry import ClinicalFactsRegistry


class ManualRegressionRunner:
    """Runs regression pack scenarios and collects results."""

    def __init__(self, pack_path: str, output_dir: Optional[str] = None):
        """Initialize runner.

        Args:
            pack_path: Path to manual_regression_pack_v1.json
            output_dir: Directory for results (defaults to same as input)
        """
        self.pack_path = Path(pack_path)
        self.output_dir = Path(output_dir) if output_dir else self.pack_path.parent

        # Load regression pack
        with open(self.pack_path, 'r', encoding='utf-8') as f:
            self.pack = json.load(f)

        # Initialize engine
        self.question_engine = QuestionEngine()

        # Results storage
        self.results: List[Dict] = []
        self.stats = {
            "total": 0,
            "pass": 0,
            "fail": 0,
            "warn": 0,
            "blocked": 0,
        }
        self.by_pattern = {
            "tree_in_bud": {"total": 0, "pass": 0, "fail": 0, "warn": 0, "blocked": 0},
            "reticulation": {"total": 0, "pass": 0, "fail": 0, "warn": 0, "blocked": 0},
            "ground_glass": {"total": 0, "pass": 0, "fail": 0, "warn": 0, "blocked": 0},
        }
        self.critical_failures: List[Dict] = []

    def run_all_scenarios(self) -> None:
        """Run all scenarios in the pack."""
        print(f"\n{'='*80}")
        print(f"PHASE 12: Manual Clinical Regression Pack v1.0 Execution")
        print(f"{'='*80}\n")

        scenarios = self.pack.get("scenarios", [])
        total = len(scenarios)

        print(f"Running {total} scenarios...\n")

        for idx, scenario in enumerate(scenarios, 1):
            print(f"[{idx:2d}/{total}] {scenario['scenario_id']:10s} ... ", end="", flush=True)
            result = self.run_scenario(scenario)
            self.results.append(result)

            # Update stats
            self.stats["total"] += 1
            verdict = result["verdict"]
            self.stats[verdict] += 1

            pattern = scenario["pattern"]
            self.by_pattern[pattern]["total"] += 1
            self.by_pattern[pattern][verdict] += 1

            if verdict == "fail" and scenario["priority"] == "critical":
                self.critical_failures.append(result)

            print(f"{verdict.upper():8s} ({result.get('actual_question_target', 'N/A')})")

    def run_scenario(self, scenario: Dict) -> Dict:
        """Run single scenario.

        Args:
            scenario: Scenario dict from pack

        Returns:
            Result dict with verdict and details
        """
        scenario_id = scenario["scenario_id"]
        pattern = scenario["pattern"]
        priority = scenario.get("priority", "medium")

        try:
            # Extract known nodes
            known_nodes = set(scenario.get("known_nodes", []))
            expected_targets = set(scenario.get("expected_next_question_targets", []))
            forbidden_targets = set(scenario.get("forbidden_question_targets", []))

            # Call question engine with known findings
            # Note: current_findings should be the set of known node IDs
            result = self.question_engine.select_next_question(
                current_findings=known_nodes,
                clinical_facts_registry=ClinicalFactsRegistry()
            )

            # Extract actual target
            actual_target = result.get("target_feature", None)
            actual_question_ru = result.get("question", "N/A")

            # Determine verdict
            if actual_target is None:
                verdict = "blocked"
                reason = "Engine returned no question (target_feature=None)"
            elif actual_target in expected_targets:
                verdict = "pass"
                reason = f"Correct question selected: {actual_target}"
            elif actual_target in forbidden_targets:
                verdict = "fail"
                reason = f"Forbidden question asked: {actual_target}"
            else:
                verdict = "warn"
                reason = f"Unexpected question: {actual_target} (not in expected or forbidden)"

            return {
                "scenario_id": scenario_id,
                "pattern": pattern,
                "priority": priority,
                "verdict": verdict,
                "reason": reason,
                "known_nodes": sorted(list(known_nodes)),
                "expected_targets": sorted(list(expected_targets)),
                "forbidden_targets": sorted(list(forbidden_targets)),
                "actual_question_target": actual_target,
                "actual_question_ru": actual_question_ru,
                "active_contexts": scenario.get("activated_contexts", []),
                "clinical_reason_ru": scenario.get("clinical_reason_ru", ""),
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            return {
                "scenario_id": scenario_id,
                "pattern": pattern,
                "priority": priority,
                "verdict": "blocked",
                "reason": f"Exception: {str(e)}",
                "known_nodes": scenario.get("known_nodes", []),
                "expected_targets": scenario.get("expected_next_question_targets", []),
                "forbidden_targets": scenario.get("forbidden_question_targets", []),
                "actual_question_target": None,
                "actual_question_ru": None,
                "active_contexts": scenario.get("activated_contexts", []),
                "clinical_reason_ru": scenario.get("clinical_reason_ru", ""),
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }

    def print_summary(self) -> None:
        """Print test summary to console."""
        total = self.stats["total"]
        pass_count = self.stats["pass"]
        fail_count = self.stats["fail"]
        warn_count = self.stats["warn"]
        blocked_count = self.stats["blocked"]

        pass_rate = (pass_count / total * 100) if total > 0 else 0

        print(f"\n{'='*80}")
        print(f"RESULTS SUMMARY")
        print(f"{'='*80}\n")

        print(f"Total Scenarios:      {total}")
        print(f"✅ PASS:              {pass_count:3d} ({pass_rate:5.1f}%)")
        print(f"❌ FAIL:              {fail_count:3d} ({fail_count/total*100:5.1f}%)")
        print(f"⚠️  WARN:              {warn_count:3d} ({warn_count/total*100:5.1f}%)")
        print(f"🔒 BLOCKED:           {blocked_count:3d} ({blocked_count/total*100:5.1f}%)")

        print(f"\n{'By Pattern':40s}")
        print(f"{'-'*80}")
        for pattern, stats in self.by_pattern.items():
            if stats["total"] > 0:
                pattern_rate = stats["pass"] / stats["total"] * 100
                print(f"{pattern:20s} {stats['total']:2d} scenarios  " +
                      f"PASS: {stats['pass']:2d}  FAIL: {stats['fail']:2d}  " +
                      f"WARN: {stats['warn']:2d}  ({pattern_rate:5.1f}%)")

        print(f"\n{'Critical Failures':40s}")
        if self.critical_failures:
            print(f"{'-'*80}")
            print(f"Found {len(self.critical_failures)} critical failures:\n")
            for result in self.critical_failures:
                print(f"  {result['scenario_id']}: {result['reason']}")
        else:
            print("None ✅")

        print(f"\nArchitecture Status: ", end="")
        if pass_count >= total * 0.93:
            print("✅ VALIDATED (93-100% PASS)")
        elif pass_count >= total * 0.85:
            print("⚠️  NEEDS REVIEW (85-93% PASS)")
        else:
            print("❌ REQUIRES REDESIGN (<85% PASS)")

        print(f"\n{'='*80}\n")

    def print_first_n_results(self, n: int = 10) -> None:
        """Print first N results."""
        print(f"\nFirst {n} Results (Detailed):\n")
        print(f"{'-'*80}")

        for i, result in enumerate(self.results[:n], 1):
            verdict_icon = {
                "pass": "✅",
                "fail": "❌",
                "warn": "⚠️ ",
                "blocked": "🔒",
            }.get(result["verdict"], "?")

            print(f"\n{i}. {verdict_icon} {result['scenario_id']} ({result['pattern']})")
            print(f"   Priority:       {result['priority']}")
            print(f"   Known Nodes:    {', '.join(result['known_nodes'][:3])}..." if len(result['known_nodes']) > 3 else f"   Known Nodes:    {', '.join(result['known_nodes'])}")
            print(f"   Expected:       {', '.join(result['expected_targets'])}")
            print(f"   Forbidden:      {', '.join(result['forbidden_targets'][:2])}..." if len(result['forbidden_targets']) > 2 else f"   Forbidden:      {', '.join(result['forbidden_targets'])}")
            print(f"   Actual Asked:   {result['actual_question_target']}")
            print(f"   Verdict:        {result['reason']}")

    def save_results(self) -> Tuple[Path, Path]:
        """Save results to JSON and Markdown files.

        Returns:
            Tuple of (json_path, markdown_path)
        """
        json_path = self.output_dir / "manual_regression_results_v1.json"
        md_path = self.output_dir / "MANUAL_REGRESSION_RESULTS_V1.md"

        # Save JSON
        output_json = {
            "metadata": {
                "version": "1.0",
                "date": datetime.now().isoformat(),
                "source": "manual_regression_pack_v1.json",
                "total_scenarios": self.stats["total"],
            },
            "summary": self.stats,
            "by_pattern": self.by_pattern,
            "critical_failures": self.critical_failures,
            "results": self.results,
        }

        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(output_json, f, ensure_ascii=False, indent=2)

        # Save Markdown
        with open(md_path, 'w', encoding='utf-8') as f:
            self._write_markdown_report(f)

        return json_path, md_path

    def _write_markdown_report(self, f) -> None:
        """Write Markdown report."""
        total = self.stats["total"]
        pass_count = self.stats["pass"]
        pass_rate = (pass_count / total * 100) if total > 0 else 0

        f.write("# PHASE 12: Manual Clinical Regression Results v1.0\n\n")
        f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"**Status:** Audit Complete\n\n")

        f.write("## Summary\n\n")
        f.write(f"| Metric | Count | Rate |\n")
        f.write(f"|--------|-------|------|\n")
        f.write(f"| Total Scenarios | {total} | 100% |\n")
        f.write(f"| ✅ PASS | {pass_count} | {pass_rate:.1f}% |\n")
        f.write(f"| ❌ FAIL | {self.stats['fail']} | {self.stats['fail']/total*100:.1f}% |\n")
        f.write(f"| ⚠️  WARN | {self.stats['warn']} | {self.stats['warn']/total*100:.1f}% |\n")
        f.write(f"| 🔒 BLOCKED | {self.stats['blocked']} | {self.stats['blocked']/total*100:.1f}% |\n\n")

        f.write("## By Pattern\n\n")
        for pattern, stats in self.by_pattern.items():
            if stats["total"] > 0:
                pattern_rate = stats["pass"] / stats["total"] * 100
                f.write(f"### {pattern.replace('_', ' ').title()}\n\n")
                f.write(f"- Total: {stats['total']}\n")
                f.write(f"- PASS: {stats['pass']} ({pattern_rate:.1f}%)\n")
                f.write(f"- FAIL: {stats['fail']}\n")
                f.write(f"- WARN: {stats['warn']}\n\n")

        f.write("## Critical Failures\n\n")
        if self.critical_failures:
            f.write(f"Found {len(self.critical_failures)} critical priority failures:\n\n")
            for result in self.critical_failures:
                f.write(f"- **{result['scenario_id']}** ({result['pattern']}): {result['reason']}\n")
        else:
            f.write("✅ None\n\n")

        f.write("## Architecture Verdict\n\n")
        if pass_count >= total * 0.93:
            f.write("✅ **VALIDATED** (93-100% PASS)\n\n")
            f.write("Evidence network architecture is functioning correctly.\n")
            f.write("System correctly selects highest-network-impact questions.\n")
        elif pass_count >= total * 0.85:
            f.write("⚠️  **NEEDS REVIEW** (85-93% PASS)\n\n")
            f.write("Most scenarios pass, but some edge cases need investigation.\n")
            f.write("Recommend edge weight refinement (Phase 13).\n")
        else:
            f.write("❌ **REQUIRES REDESIGN** (<85% PASS)\n\n")
            f.write("Significant number of failures indicates design issue.\n")
            f.write("Recommend full root cause analysis (Phase 13).\n")

        f.write(f"\n**Next Step:** Phase 13 - Root Cause Analysis (if failures detected)\n")


def main():
    """Main entry point."""
    pack_file = Path(__file__).parent / "manual_regression_pack_v1.json"

    if not pack_file.exists():
        print(f"Error: {pack_file} not found")
        sys.exit(1)

    runner = ManualRegressionRunner(str(pack_file))
    runner.run_all_scenarios()
    runner.print_summary()
    runner.print_first_n_results(10)

    json_path, md_path = runner.save_results()

    print(f"Results saved:")
    print(f"  JSON: {json_path}")
    print(f"  Markdown: {md_path}")


if __name__ == "__main__":
    main()
