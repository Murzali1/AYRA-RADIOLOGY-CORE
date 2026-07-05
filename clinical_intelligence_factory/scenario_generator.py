"""Scenario Generator for Ground Glass Opacities

Generates clinically plausible ground glass scenarios with clinical constraints.
"""

import json
from typing import List, Dict, Any
from itertools import combinations, product
from clinical_constraints import ClinicalConstraints


class ScenarioGenerator:
    """Generates clinically plausible ground glass scenarios"""

    def __init__(self, max_scenarios: int = 500):
        self.max_scenarios = max_scenarios
        self.constraints = ClinicalConstraints()
        self.raw_combinations = 0
        self.accepted_scenarios = []
        self.rejected_scenarios = []

    def generate_all_combinations(self) -> List[Dict[str, Any]]:
        """Generate all possible combinations of ground glass attributes

        Returns:
            List of generated scenarios (before filtering)
        """
        scenarios = []
        scenario_id = 1

        # Get all possible combinations
        for laterality in self.constraints.LATERALITIES:
            for lobe in self.constraints.LOBES:
                for extent in self.constraints.EXTENTS:
                    for distribution in self.constraints.DISTRIBUTIONS:
                        # For each base scenario, generate finding combinations
                        findings_combinations = self._generate_finding_combinations()

                        for findings in findings_combinations:
                            scenario = {
                                'scenario_id': f'GG-{scenario_id:04d}',
                                'pattern': 'ground_glass',
                                'laterality': laterality,
                                'lobe': lobe,
                                'extent': extent,
                                'distribution': distribution,
                                'associated_findings': findings,
                                'clinical_plausibility_score': 0,
                                'reason': '',
                            }
                            scenarios.append(scenario)
                            scenario_id += 1

        self.raw_combinations = len(scenarios)
        return scenarios

    def _generate_finding_combinations(self) -> List[List[str]]:
        """Generate all possible combinations of associated findings

        Returns:
            List of finding combinations (each combination is a list of findings)
        """
        # All possible findings (positive only, not negatives)
        positive_findings = [
            'consolidation',
            'reticulation',
            'traction_bronchiectasis',
            'air_trapping',
            'centrilobular_nodules',
            'tree_in_bud',
            'air_bronchogram',
            'pleural_effusion',
            'honeycombing',
        ]

        combinations_list = []

        # Add empty combination (no findings)
        combinations_list.append([])

        # Add single findings
        for finding in positive_findings:
            combinations_list.append([finding])

        # Add pairs
        for pair in combinations(positive_findings, 2):
            combinations_list.append(list(pair))

        # Add triples
        for triple in combinations(positive_findings, 3):
            combinations_list.append(list(triple))

        # Add quads (max 4)
        for quad in combinations(positive_findings, 4):
            combinations_list.append(list(quad))

        return combinations_list

    def filter_and_score(self, scenarios: List[Dict[str, Any]]) -> None:
        """Filter scenarios through clinical constraints and score them

        Updates:
            - self.accepted_scenarios
            - self.rejected_scenarios
        """
        for scenario in scenarios:
            # Validate against constraints
            is_valid, reason = self.constraints.validate_scenario(scenario)

            if is_valid:
                # Calculate plausibility score
                score = self.constraints.calculate_plausibility_score(scenario)
                scenario['clinical_plausibility_score'] = score
                scenario['reason'] = self.constraints.get_reason(scenario, score)
                self.accepted_scenarios.append(scenario)
            else:
                self.rejected_scenarios.append({
                    'scenario_id': scenario['scenario_id'],
                    'reason': reason
                })

    def sort_by_plausibility(self) -> None:
        """Sort accepted scenarios by plausibility score (descending)"""
        self.accepted_scenarios.sort(
            key=lambda x: (-x['clinical_plausibility_score'], x['scenario_id'])
        )

    def limit_scenarios(self) -> None:
        """Limit to max_scenarios after filtering and sorting"""
        if len(self.accepted_scenarios) > self.max_scenarios:
            self.accepted_scenarios = self.accepted_scenarios[:self.max_scenarios]

    def to_json(self) -> str:
        """Convert accepted scenarios to JSON"""
        data = {
            'metadata': {
                'pattern': 'ground_glass',
                'total_raw_combinations': self.raw_combinations,
                'accepted': len(self.accepted_scenarios),
                'rejected': len(self.rejected_scenarios),
            },
            'scenarios': self.accepted_scenarios
        }
        return json.dumps(data, indent=2, ensure_ascii=False)

    def to_markdown_table(self) -> str:
        """Convert accepted scenarios to markdown table"""
        md = "# Ground Glass Scenarios (Stage 1)\n\n"
        md += f"**Total Raw Combinations:** {self.raw_combinations}\n"
        md += f"**Accepted:** {len(self.accepted_scenarios)}\n"
        md += f"**Rejected:** {len(self.rejected_scenarios)}\n"
        md += f"**Acceptance Rate:** {len(self.accepted_scenarios)*100/max(self.raw_combinations,1):.1f}%\n\n"

        # Plausibility distribution
        if self.accepted_scenarios:
            scores = [s['clinical_plausibility_score'] for s in self.accepted_scenarios]
            md += "## Plausibility Score Distribution\n\n"
            md += f"- Min: {min(scores)}\n"
            md += f"- Max: {max(scores)}\n"
            md += f"- Mean: {sum(scores)/len(scores):.1f}\n\n"

            # Most common findings
            from collections import Counter
            finding_counter = Counter()
            for scenario in self.accepted_scenarios:
                for finding in scenario['associated_findings']:
                    finding_counter[finding] += 1

            if finding_counter:
                md += "## Most Common Associated Findings\n\n"
                for finding, count in finding_counter.most_common(10):
                    md += f"- **{finding}**: {count} scenarios ({count*100/len(self.accepted_scenarios):.1f}%)\n"
                md += "\n"

        # Table header
        md += "## Scenarios Table\n\n"
        md += "| ID | Laterality | Lobe | Extent | Distribution | Associated Findings | Plausibility | Reason |\n"
        md += "|---|---|---|---|---|---|---|---|\n"

        # Table rows
        for scenario in self.accepted_scenarios[:500]:  # Show first 500
            findings_str = ', '.join(scenario['associated_findings']) if scenario['associated_findings'] else '(none)'
            md += (
                f"| {scenario['scenario_id']} | {scenario['laterality']} | "
                f"{scenario['lobe']} | {scenario['extent']} | {scenario['distribution']} | "
                f"{findings_str} | {scenario['clinical_plausibility_score']} | {scenario['reason']} |\n"
            )

        return md

    def get_summary_stats(self) -> Dict[str, Any]:
        """Get summary statistics"""
        scores = [s['clinical_plausibility_score'] for s in self.accepted_scenarios]

        return {
            'raw_combinations': self.raw_combinations,
            'accepted': len(self.accepted_scenarios),
            'rejected': len(self.rejected_scenarios),
            'acceptance_rate': len(self.accepted_scenarios) * 100 / max(self.raw_combinations, 1),
            'avg_plausibility': sum(scores) / len(scores) if scores else 0,
            'min_plausibility': min(scores) if scores else 0,
            'max_plausibility': max(scores) if scores else 0,
        }
