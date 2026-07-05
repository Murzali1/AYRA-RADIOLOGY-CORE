"""Question Planner — Select next most useful question based on case state

Chooses single highest-value question without triggering full diagnostic engine.
Integrates with ClinicalKnowledgeState to avoid redundant questions.
"""

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from .knowledge_state import ClinicalKnowledgeState


@dataclass
class NextQuestion:
    """Next recommended diagnostic question

    Attributes:
        question_id: Unique identifier for this question
        text: Natural language question text (Russian)
        target_key: Which fact key this question answers (e.g., 'associated_findings')
        options: Possible answer values
        reason: Clinical rationale for asking this question
        priority: Priority rank (higher = more important)
    """
    question_id: str
    text: str
    target_key: str
    options: List[str]
    reason: str
    priority: int


class QuestionPlanner:
    """Plan next questions based on case state

    Non-diagnostic question selection logic.
    Doesn't trigger full question_engine or diagnostic engines.
    Pure state-based question planning.
    """

    # Question templates by pattern
    PATTERN_QUESTIONS = {
        'ground_glass': [
            {
                'question_id': 'ground_glass_has_consolidation',
                'text': 'Есть ли консолидация?',
                'target_key': 'associated_findings',
                'options': ['consolidation', 'no_consolidation'],
                'reason': 'Консолидация изменяет диагноз (ОП vs НСИП)',
                'priority': 100,
            }
        ],
        'reticulation': [
            {
                'question_id': 'reticulation_has_traction_bronchiectasis',
                'text': 'Есть ли тракционные бронхоэктазы?',
                'target_key': 'associated_findings',
                'options': ['traction_bronchiectasis', 'no_traction_bronchiectasis'],
                'reason': 'Тракционные бронхоэктазы указывают на фиброз (UIP признак)',
                'priority': 95,
            }
        ],
        'tree_in_bud': [
            {
                'question_id': 'tree_in_bud_has_consolidation',
                'text': 'Есть ли сопутствующая инфильтрация/консолидация?',
                'target_key': 'associated_findings',
                'options': ['consolidation', 'no_consolidation'],
                'reason': 'Консолидация помогает различить ОП от HP',
                'priority': 90,
            }
        ],
        'honeycombing': [
            {
                'question_id': 'honeycombing_distribution',
                'text': 'Распределение сотовой перестройки?',
                'target_key': 'distribution',
                'options': ['subpleural', 'basal', 'diffuse'],
                'reason': 'Распределение подтверждает диагноз UIP',
                'priority': 100,
            }
        ],
        'consolidation': [
            {
                'question_id': 'consolidation_has_air_bronchogram',
                'text': 'Есть ли воздушная бронхограмма?',
                'target_key': 'associated_findings',
                'options': ['air_bronchogram', 'no_air_bronchogram'],
                'reason': 'Бронхограмма указывает на воспалительное происхождение',
                'priority': 80,
            }
        ],
    }

    def __init__(self):
        """Initialize question planner"""
        pass

    def choose_next_question(self, state: ClinicalKnowledgeState) -> Optional[NextQuestion]:
        """Choose single most useful next question

        Rules:
        1. Don't ask already-asked questions
        2. Don't ask about facts already in known_facts
        3. Return None if all key facts are known

        Args:
            state: ClinicalKnowledgeState tracking current case

        Returns:
            NextQuestion object if one should be asked, None if complete
        """
        if not state or not state.finding:
            return None

        pattern = state.finding.pattern
        if not pattern:
            return None

        # Get template questions for this pattern
        template_questions = self.PATTERN_QUESTIONS.get(pattern, [])

        if not template_questions:
            # No questions defined for this pattern
            return None

        # Iterate through template questions in priority order
        sorted_templates = sorted(template_questions, key=lambda q: -q['priority'])

        for template in sorted_templates:
            question_id = template['question_id']
            target_key = template['target_key']

            # Skip if already asked
            if question_id in state.asked_questions:
                continue

            # Skip if already known
            if state.is_known(target_key):
                continue

            # This question should be asked
            return NextQuestion(
                question_id=question_id,
                text=template['text'],
                target_key=target_key,
                options=template['options'],
                reason=template['reason'],
                priority=template['priority'],
            )

        # All template questions have been asked or facts are known
        return None

    def get_remaining_questions(self, state: ClinicalKnowledgeState) -> List[NextQuestion]:
        """Get all remaining questions that could be asked

        Args:
            state: ClinicalKnowledgeState

        Returns:
            List of remaining questions, sorted by priority
        """
        if not state or not state.finding:
            return []

        pattern = state.finding.pattern
        if not pattern:
            return []

        template_questions = self.PATTERN_QUESTIONS.get(pattern, [])
        remaining = []

        for template in template_questions:
            question_id = template['question_id']
            target_key = template['target_key']

            # Skip if already asked
            if question_id in state.asked_questions:
                continue

            # Skip if already known
            if state.is_known(target_key):
                continue

            remaining.append(NextQuestion(
                question_id=question_id,
                text=template['text'],
                target_key=target_key,
                options=template['options'],
                reason=template['reason'],
                priority=template['priority'],
            ))

        # Sort by priority (highest first)
        remaining.sort(key=lambda q: -q.priority)
        return remaining


def self_test():
    """Test question planner with various scenarios"""

    from .free_text_parser import FreeTextParser

    print("\n" + "="*80)
    print("AYRA QUESTION PLANNER — SELF TEST")
    print("="*80)

    parser = FreeTextParser()
    planner = QuestionPlanner()

    # Test 1: ground_glass → should ask about consolidation
    print(f"\n[TEST 1] Ground Glass → Question about Consolidation")
    text1 = "Вижу локальный очаг матового стекла в средней доле правого легкого"
    print(f"Input: {text1}")

    finding1 = parser.parse(text1)
    state1 = ClinicalKnowledgeState.from_finding(finding1)

    next_q1 = planner.choose_next_question(state1)
    print(f"\nNext question:")
    print(f"  question_id: {next_q1.question_id if next_q1 else None}")
    print(f"  text: {next_q1.text if next_q1 else None}")
    print(f"  target_key: {next_q1.target_key if next_q1 else None}")
    print(f"  options: {next_q1.options if next_q1 else None}")
    print(f"  priority: {next_q1.priority if next_q1 else None}")

    expected1 = 'ground_glass_has_consolidation'
    status1 = '✓' if (next_q1 and next_q1.question_id == expected1) else '✗'
    print(f"\nExpected question_id: {expected1} {status1}")

    # Test 2: After answering consolidation → shouldn't ask again
    print(f"\n[TEST 2] After Answer → No Duplicate Question")
    print(f"Adding answer: question_id='ground_glass_has_consolidation', value=['no_consolidation']")

    state1.add_answer(
        question_id='ground_glass_has_consolidation',
        key='associated_findings',
        value=['no_consolidation']
    )

    next_q2 = planner.choose_next_question(state1)
    print(f"\nNext question after answer:")
    print(f"  question: {next_q2.text if next_q2 else None}")
    print(f"  should_be_none: {next_q2 is None}")

    status2 = '✓' if next_q2 is None else '✗'
    print(f"Expected None {status2}")

    # Test 3: reticulation → should ask about traction bronchiectasis
    print(f"\n[TEST 3] Reticulation → Question about Traction Bronchiectasis")
    text3 = "В нижних долях двусторонне ретикуляция"
    print(f"Input: {text3}")

    finding3 = parser.parse(text3)
    state3 = ClinicalKnowledgeState.from_finding(finding3)

    next_q3 = planner.choose_next_question(state3)
    print(f"\nNext question:")
    print(f"  question_id: {next_q3.question_id if next_q3 else None}")
    print(f"  text: {next_q3.text if next_q3 else None}")

    expected3 = 'reticulation_has_traction_bronchiectasis'
    status3 = '✓' if (next_q3 and next_q3.question_id == expected3) else '✗'
    print(f"\nExpected question_id: {expected3} {status3}")

    # Test 4: Reticulation with traction bronchiectasis already known → None
    print(f"\n[TEST 4] Reticulation with Known Traction → None")
    text4 = "В нижних долях двусторонне ретикуляция и тракционные бронхоэктазы"
    print(f"Input: {text4}")

    finding4 = parser.parse(text4)
    state4 = ClinicalKnowledgeState.from_finding(finding4)

    print(f"\nknown_facts after parsing:")
    print(f"  {state4.known_facts}")
    print(f"  associated_findings known: {state4.is_known('associated_findings')}")

    next_q4 = planner.choose_next_question(state4)
    print(f"\nNext question:")
    print(f"  should_be_none: {next_q4 is None}")

    status4 = '✓' if next_q4 is None else '✗'
    print(f"Expected None {status4}")

    # Summary
    print("\n" + "="*80)
    all_pass = all([
        next_q1 and next_q1.question_id == expected1,
        next_q2 is None,
        next_q3 and next_q3.question_id == expected3,
        next_q4 is None,
    ])

    if all_pass:
        print("ALL TESTS: ✓ PASS")
    else:
        print("SOME TESTS: ✗ FAIL")
    print("="*80 + "\n")


if __name__ == "__main__":
    self_test()
