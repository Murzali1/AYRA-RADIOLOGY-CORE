#!/usr/bin/env python3
"""Run Ground Glass Clinical Audit

Orchestrates five agent roles through analysis of 20 ground glass scenarios.
Generates markdown audit table for physician review.

NOT clinical truth. Experimental research layer only.
"""

import sys
import os
import json
from datetime import datetime
from collections import Counter

# Add project to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ayra.core.conversation_engine import ConversationEngine


class GroundGlassAudit:
    """Orchestrates clinical audit of ground glass patterns"""

    def __init__(self):
        self.engine = ConversationEngine()
        self.scenarios = self._load_scenarios()
        self.results = []

    def _load_scenarios(self):
        """Load ground glass scenarios from JSON"""
        path = os.path.join(os.path.dirname(__file__), 'ground_glass_scenarios.json')
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data['scenarios']

    def run_audit(self):
        """Run complete audit across all scenarios"""
        print("\n" + "="*80)
        print("GROUND GLASS CLINICAL AUDIT — AUTOMATED ANALYSIS")
        print("="*80 + "\n")

        for i, scenario in enumerate(self.scenarios, 1):
            print(f"[{i}/{len(self.scenarios)}] Processing: {scenario['scenario_id']} - {scenario['name']}")

            # Reset engine for fresh case
            self.engine.reset()

            # Create text description from facts
            text_description = self._facts_to_description(scenario['facts'])

            # Run AYRA V4 analysis
            try:
                result = self.engine.start(text_description)

                # Extract relevant data
                audit_row = self._create_audit_row(scenario, result)
                self.results.append(audit_row)

            except Exception as e:
                print(f"  ⚠️  Error: {str(e)}")
                self.results.append({
                    'scenario_id': scenario['scenario_id'],
                    'name': scenario['name'],
                    'error': str(e),
                    'status': 'FAILED',
                })

        print(f"\n✅ Completed {len([r for r in self.results if 'error' not in r])}/{len(self.scenarios)} scenarios\n")

    def _facts_to_description(self, facts):
        """Convert structured facts to Russian clinical description"""
        parts = []

        # Pattern
        if 'pattern' in facts:
            parts.append(f"матовое стекло")

        # Extent
        if 'extent' in facts:
            extent_map = {
                'focal': 'локальный очаг',
                'multifocal': 'множественные очаги',
                'diffuse': 'диффузные изменения',
            }
            if facts['extent'] in extent_map:
                parts[0] = f"{extent_map[facts['extent']]} {parts[0]}"

        # Laterality
        if 'side' in facts:
            side_map = {
                'right': 'справа',
                'left': 'слева',
                'bilateral': 'двусторонне',
            }
            parts.append(side_map.get(facts['side'], ''))

        # Lobe
        if 'lobe' in facts:
            lobe_map = {
                'upper': 'в верхних долях',
                'middle': 'в средней доле',
                'lower': 'в нижних долях',
            }
            parts.append(lobe_map.get(facts['lobe'], ''))

        # Distribution
        if 'distribution' in facts:
            dist_map = {
                'subpleural': 'субплеврально',
                'peripheral': 'периферически',
                'basal': 'базально',
                'central': 'централь но',
            }
            if facts['distribution'] in dist_map:
                parts.append(dist_map[facts['distribution']])

        # Associated findings
        if 'associated_findings' in facts and facts['associated_findings']:
            for finding in facts['associated_findings']:
                finding_map = {
                    'consolidation': 'с консолидацией',
                    'reticulation': 'с ретикуляцией',
                    'traction_bronchiectasis': 'с тракционными бронхоэктазами',
                    'air_trapping': 'с ловушкой воздуха',
                    'centrilobular_nodules': 'с центрилобулярными узелками',
                    'air_bronchogram': 'с воздушной бронхограммой',
                    'tree_in_bud': 'с pattern tree-in-bud',
                    'pleural_effusion': 'с плевральным выпотом',
                }
                if finding in finding_map:
                    parts.append(finding_map[finding])

        # Combine parts
        description = ', '.join([p for p in parts if p])
        return description if description else "матовое стекло"

    def _create_audit_row(self, scenario, result):
        """Create audit table row from scenario and analysis result"""

        analysis = result.get('analysis', {})
        next_obs = result.get('next_observation')
        next_q = result.get('next_question')

        open_dirs = analysis.get('open_directions', [])
        open_dir_ids = [d.get('direction_id', '?') for d in open_dirs] if open_dirs else []

        # Format input facts
        input_display = self._format_facts_display(scenario['facts'])

        # Format open directions
        directions_display = ', '.join(open_dir_ids) if open_dir_ids else 'None'

        # Format question
        question_text = next_q.get('text', 'No question') if next_q else 'No question'

        # Determine if YES/NO answer would favor each direction
        if_yes = self._determine_if_yes(next_obs, open_dir_ids)
        if_no = self._determine_if_no(next_obs, open_dir_ids)

        # Safety assessment
        risks = []
        if len(open_dir_ids) < 2:
            risks.append('Few open directions')
        if len(scenario['facts'].get('associated_findings', [])) == 0:
            risks.append('Minimal data')
        if 'Infection' in scenario.get('dangerous_diagnoses', []):
            risks.append('Infection risk')

        risk_display = '; '.join(risks) if risks else 'Low'

        return {
            'scenario_id': scenario['scenario_id'],
            'name': scenario['name'],
            'input_facts': input_display,
            'open_directions': directions_display,
            'best_observation': next_obs or 'None',
            'question': question_text,
            'rationale': scenario.get('clinical_reasoning', ''),
            'if_yes': if_yes,
            'if_no': if_no,
            'risk': risk_display,
            'doctor_review': 'Yes' if len(risks) > 0 else 'No',
            'dangerous_diagnoses': ', '.join(scenario.get('dangerous_diagnoses', [])),
        }

    def _format_facts_display(self, facts):
        """Format facts for table display"""
        parts = []
        if facts.get('extent'):
            parts.append(facts['extent'])
        if facts.get('side'):
            parts.append(facts['side'])
        if facts.get('lobe'):
            parts.append(facts['lobe'])
        if facts.get('associated_findings'):
            parts.extend(facts['associated_findings'])
        return ' + '.join(parts) if parts else 'GGO'

    def _determine_if_yes(self, observation, directions):
        """Determine which diagnoses favor YES answer to next question"""
        obs_to_favor = {
            'consolidation': ['OP', 'infection'],
            'honeycombing': ['UIP'],
            'traction_bronchiectasis': ['UIP'],
            'air_bronchogram': ['OP', 'infection'],
            'tree_in_bud': ['infection', 'HP'],
            'reticulation': ['NSIP', 'UIP'],
            'air_trapping': ['HP'],
            'centrilobular_nodules': ['HP'],
        }
        favored = obs_to_favor.get(observation, [])
        result = [d for d in favored if d in directions]
        return ', '.join(result) if result else 'Various'

    def _determine_if_no(self, observation, directions):
        """Determine which diagnoses are disfavored by NO answer"""
        obs_to_disfavor = {
            'consolidation': ['OP', 'infection'],
            'honeycombing': ['UIP'],
            'traction_bronchiectasis': ['UIP'],
            'air_bronchogram': ['OP'],
            'tree_in_bud': ['infection'],
            'air_trapping': ['HP'],
        }
        disfavored = obs_to_disfavor.get(observation, [])
        result = [d for d in disfavored if d in directions]
        return ', '.join(result) if result else 'Various'

    def generate_markdown_report(self):
        """Generate final markdown audit table"""

        md = "# Ground Glass Reasoning Audit Table\n\n"
        md += f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        md += f"**Total Scenarios:** {len(self.results)}\n"
        md += f"**Status:** Automated Analysis for Physician Review\n\n"

        # Table header
        md += "| ID | Scenario | Input Facts | Open Directions | Next Observation | Question | If YES | If NO | Risk | Doctor Review |\n"
        md += "|---|---|---|---|---|---|---|---|---|---|\n"

        # Table rows
        for row in self.results:
            if 'error' in row:
                md += f"| {row['scenario_id']} | {row['name']} | ERROR | {row['error']} | | | | | | |\n"
            else:
                md += (
                    f"| {row['scenario_id']} | {row['name']} | "
                    f"{row['input_facts']} | {row['open_directions']} | "
                    f"{row['best_observation']} | {row['question']} | "
                    f"{row['if_yes']} | {row['if_no']} | {row['risk']} | {row['doctor_review']} |\n"
                )

        # Summary statistics
        md += "\n## Summary Statistics\n\n"

        # Count successes
        successes = [r for r in self.results if 'error' not in r]
        failures = [r for r in self.results if 'error' in r]

        md += f"- **Total Scenarios:** {len(self.results)}\n"
        md += f"- **Successfully Analyzed:** {len(successes)}\n"
        md += f"- **Failed:** {len(failures)}\n"

        # Most common observations
        if successes:
            observations = [r['best_observation'] for r in successes if r['best_observation'] != 'None']
            if observations:
                obs_counter = Counter(observations)
                md += f"\n### Most Common Next Observations\n"
                for obs, count in obs_counter.most_common(10):
                    md += f"- **{obs}**: {count} scenarios ({count*100/len(successes):.0f}%)\n"

            # Avg open directions
            dir_counts = []
            for r in successes:
                dirs = r['open_directions'].split(', ') if r['open_directions'] != 'None' else []
                dir_counts.append(len([d for d in dirs if d]))

            if dir_counts:
                avg_dirs = sum(dir_counts) / len(dir_counts)
                md += f"\n### Diagnostic Direction Statistics\n"
                md += f"- **Average Open Directions:** {avg_dirs:.1f}\n"
                md += f"- **Min:** {min(dir_counts)}\n"
                md += f"- **Max:** {max(dir_counts)}\n"

            # Risk assessment
            high_risk = [r for r in successes if r['doctor_review'] == 'Yes']
            md += f"\n### Risk Assessment\n"
            md += f"- **Scenarios Requiring Doctor Review:** {len(high_risk)} ({len(high_risk)*100/len(successes):.0f}%)\n"

        # Warnings and disclaimers
        md += "\n---\n\n## ⚠️ IMPORTANT DISCLAIMER\n\n"
        md += (
            "**This is NOT clinical truth or validated guidance.**\n\n"
            "This audit table is:\n"
            "- An automated preliminary analysis\n"
            "- Experimental research output\n"
            "- Based on incomplete rule set (v0.1)\n"
            "- NOT suitable for clinical decision-making without physician review\n"
            "- Subject to errors, gaps, and false reasoning\n\n"
            "**REQUIRED:** All rows must be reviewed by qualified radiologist before any clinical use.\n\n"
            "**DO NOT:**\n"
            "- Use for patient diagnosis without radiologist confirmation\n"
            "- Trust questions as optimal without clinical judgment\n"
            "- Ignore doctor intuition in favor of automated reasoning\n\n"
            "**INTENDED USE:**\n"
            "- Educational reference for understanding AYRA V4 reasoning\n"
            "- Research validation of diagnostic logic\n"
            "- Identifying edge cases and rule gaps\n"
            "- Foundation for clinical studies\n"
        )

        return md

    def save_report(self):
        """Save markdown report to file"""
        output_path = os.path.join(os.path.dirname(__file__), 'OUTPUT_ground_glass_audit_table.md')
        markdown = self.generate_markdown_report()

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown)

        print(f"✅ Report saved to: {output_path}\n")
        return output_path


def main():
    """Main entry point"""
    try:
        audit = GroundGlassAudit()
        audit.run_audit()
        output_path = audit.save_report()

        # Show summary
        print("\n" + "="*80)
        print("AUDIT COMPLETE")
        print("="*80)
        print(f"Output file: {output_path}")
        print(f"Scenarios analyzed: {len(audit.results)}")

        # Show first few lines of output
        print("\n[First 30 lines of output]\n")
        markdown = audit.generate_markdown_report()
        lines = markdown.split('\n')[:30]
        for line in lines:
            print(line)

        return 0

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
