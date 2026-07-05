#!/usr/bin/env python3
"""Stage 1 Ground Glass Scenario Generator

Generates clinically plausible ground glass scenarios with clinical constraints.
Produces JSON and Markdown outputs for clinical audit.
"""

import sys
import os
import json
from scenario_generator import ScenarioGenerator


def main():
    """Main orchestration"""

    print("\n" + "="*80)
    print("CLINICAL INTELLIGENCE FACTORY — STAGE 1: GROUND GLASS GENERATOR")
    print("="*80 + "\n")

    # Initialize generator
    print("Initializing scenario generator...")
    generator = ScenarioGenerator(max_scenarios=500)

    # Generate all combinations
    print("Generating all possible combinations...")
    all_scenarios = generator.generate_all_combinations()
    print(f"✅ Generated {len(all_scenarios)} raw combinations\n")

    # Filter and score
    print("Filtering through clinical constraints and scoring...")
    generator.filter_and_score(all_scenarios)
    print(f"✅ Filtered: {len(generator.accepted_scenarios)} accepted, {len(generator.rejected_scenarios)} rejected\n")

    # Sort by plausibility
    print("Sorting by clinical plausibility...")
    generator.sort_by_plausibility()
    print(f"✅ Sorted\n")

    # Limit to max scenarios
    print(f"Limiting to {generator.max_scenarios} scenarios...")
    generator.limit_scenarios()
    print(f"✅ Final count: {len(generator.accepted_scenarios)} scenarios\n")

    # Get stats
    stats = generator.get_summary_stats()

    print("="*80)
    print("STATISTICS")
    print("="*80)
    print(f"Raw Combinations:    {stats['raw_combinations']:,}")
    print(f"Accepted:            {stats['accepted']:,} ({stats['acceptance_rate']:.1f}%)")
    print(f"Rejected:            {stats['rejected']:,}")
    print(f"Avg Plausibility:    {stats['avg_plausibility']:.1f}/10")
    print(f"Range:               {stats['min_plausibility']:.1f} - {stats['max_plausibility']:.1f}")
    print("="*80 + "\n")

    # Show top 20 scenarios
    print("TOP 20 SCENARIOS (by plausibility)\n")
    print("| # | ID | Laterality | Lobe | Extent | Plausibility | Reason |")
    print("|---|---|---|---|---|---|---|")
    for i, scenario in enumerate(generator.accepted_scenarios[:20], 1):
        findings = ', '.join(scenario['associated_findings'][:2]) if scenario['associated_findings'] else '(none)'
        if len(scenario['associated_findings']) > 2:
            findings += f" +{len(scenario['associated_findings'])-2}"
        reason_short = scenario['reason'][:40] + "..." if len(scenario['reason']) > 40 else scenario['reason']
        print(
            f"| {i} | {scenario['scenario_id']} | {scenario['laterality']} | {scenario['lobe']} | "
            f"{scenario['extent']} | {scenario['clinical_plausibility_score']} | {reason_short} |"
        )

    print("\n" + "="*80)
    print("SAVING OUTPUT")
    print("="*80 + "\n")

    # Save JSON
    script_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(script_dir, 'OUTPUT_ground_glass_scenarios.json')
    md_path = os.path.join(script_dir, 'OUTPUT_ground_glass_scenarios.md')

    print(f"Saving JSON to: {json_path}")
    with open(json_path, 'w', encoding='utf-8') as f:
        f.write(generator.to_json())
    print(f"✅ Saved\n")

    # Save Markdown
    print(f"Saving Markdown to: {md_path}")
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(generator.to_markdown_table())
    print(f"✅ Saved\n")

    print("="*80)
    print("GENERATION COMPLETE")
    print("="*80)
    print(f"\nOutput files:")
    print(f"  • {json_path}")
    print(f"  • {md_path}")
    print(f"\nGenerated {len(generator.accepted_scenarios)} clinically plausible scenarios")
    print(f"Avg plausibility score: {stats['avg_plausibility']:.1f}/10")
    print("="*80 + "\n")

    return 0


if __name__ == '__main__':
    sys.exit(main())
