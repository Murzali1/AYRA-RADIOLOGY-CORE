"""Clinical Validation for AYRA V4 Architecture

Tests that AYRA V4 asks clinically appropriate next questions
based on initial radiologist descriptions.

Strategy:
- 10 clinical cases with expected observation types
- Not strict exact match (observations evolve with rule refinement)
- Use acceptable_observations list for each case
- Track open directions to verify clinical logic
"""

import sys
import os

# Add project to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ayra.core.conversation_engine import ConversationEngine


class ClinicalValidationCase:
    """Single clinical validation test case"""

    def __init__(self, case_num, description_ru, acceptable_observations, expected_directions_min=2):
        """
        Args:
            case_num: Test case number
            description_ru: Radiologist description in Russian
            acceptable_observations: List of acceptable critical observations
            expected_directions_min: Minimum number of open directions
        """
        self.case_num = case_num
        self.description_ru = description_ru
        self.acceptable_observations = acceptable_observations
        self.expected_directions_min = expected_directions_min
        self.result = None

    def run(self, engine):
        """Run validation test

        Args:
            engine: ConversationEngine instance

        Returns:
            Dict with test result
        """
        try:
            # Parse and analyze
            response = engine.start(self.description_ru)

            # Extract results
            parsed_facts = response.get('known_facts', {})
            analysis = response.get('analysis', {})
            open_directions = analysis.get('open_directions', [])
            critical_obs = response.get('next_observation')
            next_question = response.get('next_question')

            # Determine pass/fail
            passed = False
            fail_reason = None

            if not open_directions or len(open_directions) < self.expected_directions_min:
                fail_reason = f"Not enough open directions ({len(open_directions)} < {self.expected_directions_min})"
            elif critical_obs and critical_obs not in self.acceptable_observations:
                fail_reason = f"Observation '{critical_obs}' not in acceptable list: {self.acceptable_observations}"
            elif not critical_obs and self.acceptable_observations:
                fail_reason = "No critical observation returned (expected one)"
            else:
                passed = True

            self.result = {
                'case_num': self.case_num,
                'description': self.description_ru,
                'parsed_facts': parsed_facts,
                'open_directions': [d['direction_id'] for d in open_directions] if open_directions else [],
                'critical_observation': critical_obs,
                'question_text': next_question.get('text') if next_question else None,
                'acceptable_observations': self.acceptable_observations,
                'passed': passed,
                'fail_reason': fail_reason,
            }

            return self.result

        except Exception as e:
            self.result = {
                'case_num': self.case_num,
                'description': self.description_ru,
                'error': str(e),
                'passed': False,
                'fail_reason': f"Exception: {str(e)}",
            }
            return self.result

    def print_result(self):
        """Print test result in readable format"""
        if not self.result:
            return

        status = "✓ PASS" if self.result['passed'] else "✗ FAIL"
        print(f"\n[TEST {self.result['case_num']}] {status}")
        print(f"{'─' * 80}")
        print(f"Input: {self.result['description']}")

        if 'error' in self.result:
            print(f"ERROR: {self.result['error']}")
            return

        # Parsed facts
        print(f"\nParsed Facts:")
        for key, value in self.result['parsed_facts'].items():
            print(f"  {key}: {value}")

        # Open directions
        print(f"\nOpen Directions ({len(self.result['open_directions'])}):")
        for direction in self.result['open_directions']:
            print(f"  • {direction}")

        # Critical observation
        print(f"\nCritical Observation: {self.result['critical_observation']}")
        print(f"Acceptable: {self.result['acceptable_observations']}")

        # Question
        if self.result['question_text']:
            print(f"\nQuestion: {self.result['question_text']}")

        # Failure reason
        if not self.result['passed'] and self.result['fail_reason']:
            print(f"\n❌ Reason: {self.result['fail_reason']}")


def run_validation_suite():
    """Run full clinical validation suite"""

    print("\n" + "=" * 80)
    print("AYRA V4 CLINICAL VALIDATION")
    print("=" * 80)

    engine = ConversationEngine()

    # Define test cases
    cases = [
        # Case 1: Focal ground glass right
        ClinicalValidationCase(
            case_num=1,
            description_ru="Локальный очаг матового стекла в правой средней доле",
            acceptable_observations=['consolidation', 'air_trapping', 'reticulation', 'honeycombing'],
            expected_directions_min=3,
        ),

        # Case 2: Bilateral lower lobe reticulation
        ClinicalValidationCase(
            case_num=2,
            description_ru="В обоих нижних долях ретикуляция",
            acceptable_observations=['traction_bronchiectasis', 'honeycombing', 'consolidation'],
            expected_directions_min=3,
        ),

        # Case 3: Reticulation + traction bronchiectasis
        ClinicalValidationCase(
            case_num=3,
            description_ru="Ретикуляция в нижних долях с тракционными бронхоэктазами",
            acceptable_observations=['honeycombing', 'air_trapping', 'consolidation'],
            expected_directions_min=2,
        ),

        # Case 4: Tree-in-bud right
        ClinicalValidationCase(
            case_num=4,
            description_ru="Справа pattern tree-in-bud",
            acceptable_observations=['consolidation', 'pleural_effusion', 'air_trapping', 'centrilobular_nodules'],
            expected_directions_min=2,
        ),

        # Case 5: Consolidation right
        ClinicalValidationCase(
            case_num=5,
            description_ru="Консолидация в правой нижней доле",
            acceptable_observations=['air_bronchogram', 'tree_in_bud', 'pleural_effusion', 'consolidation'],
            expected_directions_min=2,
        ),

        # Case 6: Ground glass + air trapping
        ClinicalValidationCase(
            case_num=6,
            description_ru="Матовое стекло с ловушкой воздуха",
            acceptable_observations=['centrilobular_nodules', 'air_trapping', 'mosaic_attenuation'],
            expected_directions_min=2,
        ),

        # Case 7: Ground glass + reticulation bilateral lower
        ClinicalValidationCase(
            case_num=7,
            description_ru="Матовое стекло и ретикуляция двусторонне в нижних долях",
            acceptable_observations=['subpleural_sparing', 'traction_bronchiectasis', 'honeycombing'],
            expected_directions_min=2,
        ),

        # Case 8: Honeycombing subpleural lower
        ClinicalValidationCase(
            case_num=8,
            description_ru="Сотовая перестройка субплеврально в нижних долях",
            acceptable_observations=['traction_bronchiectasis', 'honeycombing', 'consolidation', 'air_trapping'],
            expected_directions_min=1,  # May be near complete
        ),

        # Case 9: Ground glass + consolidation subpleural
        ClinicalValidationCase(
            case_num=9,
            description_ru="Матовое стекло с консолидацией субплеврально",
            acceptable_observations=['air_bronchogram', 'migration', 'consolidation', 'tree_in_bud'],
            expected_directions_min=2,
        ),

        # Case 10: No clear pattern
        ClinicalValidationCase(
            case_num=10,
            description_ru="На КТ ОГК без выраженных изменений",
            acceptable_observations=[None, 'consolidation', 'ground_glass', 'reticulation'],
            expected_directions_min=0,  # May have no clear directions
        ),
    ]

    # Run all tests
    results = []
    for case in cases:
        engine.reset()  # Fresh case
        case.run(engine)
        results.append(case)

    # Print all results
    for case in results:
        case.print_result()

    # Summary
    passed = sum(1 for case in results if case.result['passed'])
    failed = len(results) - passed

    print(f"\n" + "=" * 80)
    print(f"SUMMARY")
    print(f"=" * 80)
    print(f"Total:  {len(results)}")
    print(f"Passed: {passed} ✓")
    print(f"Failed: {failed} ✗")
    print(f"Success Rate: {passed/len(results)*100:.1f}%")

    if failed > 0:
        print(f"\nFailed cases:")
        for case in results:
            if not case.result['passed']:
                print(f"  Case {case.case_num}: {case.result.get('fail_reason', 'Unknown error')}")

    print(f"=" * 80 + "\n")

    return passed, failed


if __name__ == "__main__":
    passed, failed = run_validation_suite()
    sys.exit(0 if failed == 0 else 1)
