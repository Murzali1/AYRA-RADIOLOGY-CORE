#!/usr/bin/env python3
"""Stage 1B: Ground Glass Question Audit

Audits all 500 Ground Glass scenarios through HypothesisEngineV2.analyze()
to validate question selection quality and diagnostic value.
"""

import sys
import os
import json
from datetime import datetime
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ayra.core.hypothesis_engine_v2 import HypothesisEngineV2
from ayra.core.clinical_case import ClinicalCase, Finding


class GroundGlassQuestionAudit:
    """Audits question selection across 500 ground glass scenarios"""

    def __init__(self):
        self.hypothesis_engine = HypothesisEngineV2()
        self.scenarios = self._load_scenarios()
        self.audit_results = []
        self.observation_counter = Counter()
        self.question_counter = Counter()
        self.no_question_count = 0
        self.edge_cases = {
            'low_plausibility_strong_question': [],
            'high_plausibility_no_question': [],
        }

        # Observation to question mapping (Stage 1C)
        self.obs_to_question = {
            'consolidation': 'Обнаруживается ли консолидация?',
            'honeycombing': 'Видна ли сотовая перестройка (honeycombing)?',
            'traction_bronchiectasis': 'Есть ли тракционные бронхоэктазы?',
            'air_bronchogram': 'Видна ли воздушная бронхограмма в консолидации?',
            'air_trapping': 'Есть ли воздушные ловушки?',
            'centrilobular_nodules': 'Видны ли центрилобулярные узелки?',
            'reticulation': 'Есть ли ретикуляция?',
            'tree_in_bud': 'Видны ли признаки tree-in-bud?',
            'pleural_effusion': 'Есть ли плевральный выпот?',
        }

    def _load_scenarios(self):
        """Load 500 ground glass scenarios from Stage 1"""
        path = os.path.join(os.path.dirname(__file__), 'OUTPUT_ground_glass_scenarios.json')
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data['scenarios']

    def _scenario_to_facts(self, scenario):
        """Convert scenario to structured facts dict"""
        return {
            'pattern': scenario.get('pattern'),
            'laterality': scenario.get('laterality'),
            'lobe': scenario.get('lobe'),
            'extent': scenario.get('extent'),
            'distribution': scenario.get('distribution'),
            'associated_findings': scenario.get('associated_findings', []),
        }

    def _facts_to_description(self, facts):
        """Convert facts to Russian clinical description"""
        parts = []

        # Pattern
        pattern_map = {
            'ground_glass': 'матовое стекло',
            'reticulation': 'ретикуляция',
            'consolidation': 'консолидация',
            'honeycombing': 'сотовидные изменения',
        }
        pattern_text = pattern_map.get(facts.get('pattern'), facts.get('pattern', ''))

        # Extent
        extent_map = {
            'focal': 'локальный очаг',
            'multifocal': 'множественные очаги',
            'diffuse': 'диффузные изменения',
        }
        extent = extent_map.get(facts.get('extent'), '')
        if extent and pattern_text:
            parts.append(f"{extent} {pattern_text}")
        else:
            parts.append(pattern_text)

        # Laterality
        laterality_map = {
            'right': 'справа',
            'left': 'слева',
            'bilateral': 'двусторонне',
        }
        if facts.get('laterality'):
            parts.append(laterality_map.get(facts['laterality'], ''))

        # Lobe
        lobe_map = {
            'upper': 'в верхних долях',
            'middle': 'в средней доле',
            'lower': 'в нижних долях',
        }
        if facts.get('lobe'):
            parts.append(lobe_map.get(facts['lobe'], ''))

        # Distribution
        dist_map = {
            'subpleural': 'субплеврально',
            'peripheral': 'периферически',
            'basal': 'базально',
            'central': 'централь но',
            'peribronchovascular': 'перибронховаскулярно',
            'apical': 'апикально',
        }
        if facts.get('distribution'):
            parts.append(dist_map.get(facts['distribution'], ''))

        # Associated findings
        if facts.get('associated_findings'):
            finding_map = {
                'consolidation': 'с консолидацией',
                'reticulation': 'с ретикуляцией',
                'traction_bronchiectasis': 'с тракционными бронхоэктазами',
                'air_trapping': 'с воздушной ловушкой',
                'centrilobular_nodules': 'с центрилобулярными узелками',
                'air_bronchogram': 'с воздушной бронхограммой',
                'tree_in_bud': 'с tree-in-bud паттерном',
                'pleural_effusion': 'с плевральным выпотом',
                'honeycombing': 'с сотовидными изменениями',
            }
            for finding in facts['associated_findings']:
                if finding in finding_map:
                    parts.append(finding_map[finding])

        return ', '.join([p for p in parts if p]) or 'матовое стекло'

    def run_audit(self):
        """Run complete audit across all 500 scenarios"""
        print("\n" + "="*80)
        print("STAGE 1C: GROUND GLASS QUESTION AUDIT (HypothesisEngineV2 Direct)")
        print("="*80 + "\n")

        total = len(self.scenarios)
        for idx, scenario in enumerate(self.scenarios, 1):
            if idx % 50 == 0:
                print(f"Progress: {idx}/{total} scenarios...")

            try:
                # Convert scenario to structured facts
                facts = self._scenario_to_facts(scenario)

                # Create ClinicalCase directly (bypass text parser)
                finding = Finding(
                    pattern=facts['pattern'],
                    side=facts['laterality'],
                    lobe=facts['lobe'],
                    extent=facts['extent'],
                    distribution=facts['distribution'],
                    associated_findings=facts['associated_findings']
                )
                case = ClinicalCase()
                case.findings.append(finding)

                # Analyze through HypothesisEngineV2 (Stage 1C fix)
                analysis = self.hypothesis_engine.analyze(case)

                # Extract results
                open_directions = [d.direction_id for d in analysis.open_directions]
                most_valuable_obs = analysis.most_critical_observation

                # Convert observation to question using mapping
                generated_question = None
                if most_valuable_obs:
                    generated_question = self.obs_to_question.get(most_valuable_obs, f'Что с {most_valuable_obs}?')

                # Count observation
                if most_valuable_obs:
                    self.observation_counter[most_valuable_obs] += 1

                # Count question
                if generated_question:
                    self.question_counter[generated_question] += 1
                else:
                    self.no_question_count += 1

                # Create audit row
                audit_row = {
                    'scenario_id': scenario['scenario_id'],
                    'input_facts': self._format_facts_display(facts),
                    'plausibility_score': scenario.get('clinical_plausibility_score'),
                    'open_directions': ', '.join(open_directions) if open_directions else 'None',
                    'most_valuable_observation': most_valuable_obs or 'None',
                    'generated_question': generated_question or 'None',
                    'why_this_question': analysis.observation_rationale or '',
                    'risk_flags': self._assess_risk_flags(scenario, generated_question, open_directions),
                }
                self.audit_results.append(audit_row)

                # Track edge cases
                if scenario.get('clinical_plausibility_score', 0) <= 7.0 and generated_question:
                    self.edge_cases['low_plausibility_strong_question'].append(audit_row)

                if scenario.get('clinical_plausibility_score', 0) >= 9.0 and not generated_question:
                    self.edge_cases['high_plausibility_no_question'].append(audit_row)

            except Exception as e:
                audit_row = {
                    'scenario_id': scenario['scenario_id'],
                    'input_facts': self._format_facts_display(self._scenario_to_facts(scenario)),
                    'error': str(e),
                    'status': 'FAILED',
                }
                self.audit_results.append(audit_row)

        print(f"\n✅ Audited {len(self.audit_results)} scenarios\n")

    def _format_facts_display(self, facts):
        """Format facts for table display"""
        parts = []
        if facts.get('extent'):
            parts.append(facts['extent'])
        if facts.get('laterality'):
            parts.append(facts['laterality'])
        if facts.get('lobe'):
            parts.append(facts['lobe'])
        if facts.get('associated_findings'):
            parts.extend(facts['associated_findings'][:3])  # Limit to 3 findings
        return ' + '.join(parts) if parts else 'GGO'

    def _assess_risk_flags(self, scenario, question, open_directions):
        """Assess risk flags for this scenario"""
        flags = []

        # Parse open_directions (could be string or list)
        if isinstance(open_directions, str):
            directions = [d.strip() for d in open_directions.split(',') if d.strip() and d.strip() != 'None']
        else:
            directions = open_directions if open_directions else []

        if not directions or len(directions) == 0:
            flags.append('No open directions')
        elif len(directions) == 1:
            flags.append('Single direction (risky)')

        if not question:
            flags.append('No question generated')

        # Count already-known findings
        known_count = len(scenario.get('associated_findings', []))
        if known_count == 0:
            flags.append('No associated findings')
        elif known_count >= 4:
            flags.append('Many findings known')

        if scenario.get('clinical_plausibility_score', 0) < 7.0:
            flags.append('Low plausibility')

        return '; '.join(flags) if flags else 'Low risk'

    def generate_markdown_report(self):
        """Generate markdown audit table"""
        md = "# Ground Glass Question Audit (Stage 1B)\n\n"
        md += f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        md += f"**Total Scenarios Audited:** {len(self.audit_results)}\n"
        md += f"**Scenarios with Question:** {len(self.audit_results) - self.no_question_count}\n"
        md += f"**Scenarios without Question:** {self.no_question_count}\n\n"

        # Observation distribution
        md += "## Observation Distribution\n\n"
        md += "Most frequently selected as most_valuable_observation:\n\n"
        if self.observation_counter:
            for obs, count in self.observation_counter.most_common(15):
                pct = count * 100 / len(self.audit_results)
                md += f"- **{obs}**: {count} scenarios ({pct:.1f}%)\n"
        else:
            md += "- No observations selected\n"
        md += "\n"

        # Top questions
        md += "## Top 20 Most Frequently Generated Questions\n\n"
        if self.question_counter:
            for q, count in self.question_counter.most_common(20):
                pct = count * 100 / len(self.audit_results)
                # Truncate long questions
                q_short = q[:60] + "..." if len(q) > 60 else q
                md += f"- **[{count:3d}] ({pct:5.1f}%)** {q_short}\n"
        else:
            md += "- No questions generated\n"
        md += "\n"

        # Edge cases
        md += "## Edge Cases\n\n"
        md += f"**Low Plausibility but Strong Question:** {len(self.edge_cases['low_plausibility_strong_question'])} scenarios\n"
        if self.edge_cases['low_plausibility_strong_question']:
            md += "(Scenarios that seem unlikely but triggered meaningful questions)\n"
            for row in self.edge_cases['low_plausibility_strong_question'][:5]:
                md += f"- {row['scenario_id']} (score {row['plausibility_score']}): {row['generated_question'][:50]}...\n"
        md += "\n"

        md += f"**High Plausibility but No Question:** {len(self.edge_cases['high_plausibility_no_question'])} scenarios\n"
        if self.edge_cases['high_plausibility_no_question']:
            md += "(Scenarios that seem clinically plausible but generated no question)\n"
            for row in self.edge_cases['high_plausibility_no_question'][:5]:
                md += f"- {row['scenario_id']} (score {row['plausibility_score']}): {row['open_directions']}\n"
        md += "\n"

        # Main audit table
        md += "## Audit Results Table\n\n"
        md += "| Scenario ID | Input Facts | Plausibility | Open Directions | Observation | Question | Risk Flags |\n"
        md += "|---|---|---|---|---|---|---|\n"

        for row in self.audit_results[:500]:  # All results
            if 'error' in row:
                md += f"| {row['scenario_id']} | {row['input_facts']} | ERROR | {row['error']} | | | |\n"
            else:
                q_text = row['generated_question'][:40] + "..." if len(row['generated_question']) > 40 else row['generated_question']
                md += (
                    f"| {row['scenario_id']} | {row['input_facts']} | "
                    f"{row['plausibility_score']} | {row['open_directions']} | "
                    f"{row['most_valuable_observation']} | {q_text} | {row['risk_flags']} |\n"
                )

        # Summary statistics
        md += "\n## Summary Statistics\n\n"
        md += f"- **Total Audited:** {len(self.audit_results)}\n"
        md += f"- **With Question:** {len(self.audit_results) - self.no_question_count}\n"
        md += f"- **Without Question:** {self.no_question_count}\n"
        md += f"- **No-Question Rate:** {self.no_question_count*100/len(self.audit_results):.1f}%\n"
        md += f"- **Unique Questions:** {len(self.question_counter)}\n"
        md += f"- **Unique Observations:** {len(self.observation_counter)}\n"

        return md

    def to_json(self):
        """Convert audit results to JSON"""
        data = {
            'metadata': {
                'total_audited': len(self.audit_results),
                'with_question': len(self.audit_results) - self.no_question_count,
                'without_question': self.no_question_count,
                'unique_questions': len(self.question_counter),
                'unique_observations': len(self.observation_counter),
                'generated': datetime.now().isoformat(),
            },
            'observation_distribution': dict(self.observation_counter.most_common(20)),
            'top_questions': [
                {'question': q, 'count': count, 'percentage': count*100/len(self.audit_results)}
                for q, count in self.question_counter.most_common(20)
            ],
            'edge_cases': {
                'low_plausibility_strong_question': self.edge_cases['low_plausibility_strong_question'][:10],
                'high_plausibility_no_question': self.edge_cases['high_plausibility_no_question'][:10],
            },
            'audit_results': self.audit_results,
        }
        return json.dumps(data, indent=2, ensure_ascii=False)

    def save_reports(self):
        """Save JSON and Markdown reports"""
        script_dir = os.path.dirname(os.path.abspath(__file__))
        json_path = os.path.join(script_dir, 'OUTPUT_ground_glass_question_audit.json')
        md_path = os.path.join(script_dir, 'OUTPUT_ground_glass_question_audit.md')

        print("Saving audit reports...\n")

        with open(json_path, 'w', encoding='utf-8') as f:
            f.write(self.to_json())
        print(f"✅ JSON saved to: {json_path}")

        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(self.generate_markdown_report())
        print(f"✅ Markdown saved to: {md_path}\n")

        return json_path, md_path


def main():
    """Main entry point"""
    try:
        audit = GroundGlassQuestionAudit()
        audit.run_audit()
        json_path, md_path = audit.save_reports()

        # Show summary
        print("="*80)
        print("STAGE 1B AUDIT COMPLETE")
        print("="*80)
        print(f"\nOutput files:")
        print(f"  • {json_path}")
        print(f"  • {md_path}")
        print(f"\nKey Metrics:")
        print(f"  • Total audited: {len(audit.audit_results)}")
        print(f"  • With question: {len(audit.audit_results) - audit.no_question_count}")
        print(f"  • Without question: {audit.no_question_count}")
        print(f"  • Unique questions: {len(audit.question_counter)}")
        print(f"  • Unique observations: {len(audit.observation_counter)}")

        # Show first rows
        md = audit.generate_markdown_report()
        lines = md.split('\n')[:40]
        print("\n[First 40 lines of markdown report]\n")
        for line in lines:
            print(line)

        print("\n" + "="*80 + "\n")
        return 0

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
