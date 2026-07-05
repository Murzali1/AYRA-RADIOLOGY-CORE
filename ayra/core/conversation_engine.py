"""Conversation Engine — Unified dialogue layer for clinical case interaction

Integrates FreeTextParser, ClinicalKnowledgeState, and QuestionPlanner
into simple conversational interface without triggering diagnostics.

This is V1 conversational layer - stateful interaction through text → questions → answers.
"""

from typing import Optional, Dict, Any
from .free_text_parser import FreeTextParser, StructuredFinding
from .knowledge_state import ClinicalKnowledgeState
from .question_planner import QuestionPlanner, NextQuestion
from .clinical_language_engine import ClinicalLanguageEngine
from .clinical_case import ClinicalCase, Finding


class ConversationEngine:
    """Unified conversational interface for clinical case interaction

    Manages dialogue flow:
    1. start(text) → Parse + Create State + Choose Question
    2. answer(question_id, key, value) → Update State + Choose Next Question

    Does NOT trigger diagnostic engines or full question_engine.
    Pure conversational layer V1.
    """

    def __init__(self):
        """Initialize conversation engine with components"""
        self.parser = FreeTextParser()
        self.planner = QuestionPlanner()
        self.language_engine = ClinicalLanguageEngine()
        self.state: Optional[ClinicalKnowledgeState] = None
        self.case: Optional[ClinicalCase] = None
        self.current_question: Optional[NextQuestion] = None

    def start(self, text: str) -> Dict[str, Any]:
        """Start new case conversation from free text

        Flow:
        1. Parse radiologist's text description
        2. Create ClinicalKnowledgeState from finding
        3. Choose first question based on pattern
        4. Return known facts and next question

        Args:
            text: Free text radiological description in Russian

        Returns:
            Dict with:
            - 'known_facts': Facts extracted from text
            - 'next_question': NextQuestion object or None if complete
            - 'finding': Original StructuredFinding
        """
        # Step 1: Parse text
        finding = self.parser.parse(text)

        # Step 2: Create knowledge state (legacy)
        self.state = ClinicalKnowledgeState.from_finding(finding)

        # Step 2b: Create clinical case (new multi-finding model)
        self.case = ClinicalCase.from_structured_finding(finding)

        # Step 3: Choose first question
        next_question = self.planner.choose_next_question(self.state)
        self.current_question = next_question

        # Step 4: Format response
        return {
            'known_facts': self.state.known_facts.copy(),
            'next_question': {
                'question_id': next_question.question_id,
                'text': next_question.text,
                'target_key': next_question.target_key,
                'options': next_question.options,
                'reason': next_question.reason,
                'priority': next_question.priority,
            } if next_question else None,
            'finding': finding.to_dict(),
            'unknown_facts': self.state.unknown_facts.copy(),
            'case': self.case.to_dict(),
        }

    def answer(self, question_id: str, key: str, value: Any) -> Dict[str, Any]:
        """Process answer to current question and select next

        Flow:
        1. Verify state exists
        2. Record answer in state
        3. Choose next question
        4. Return updated known facts and next question

        Args:
            question_id: ID of question being answered
            key: Fact key being answered
            value: Answer value

        Returns:
            Dict with:
            - 'known_facts': Updated facts after answer
            - 'next_question': NextQuestion object or None if complete
            - 'answered_fact': {key, value} that was just recorded
        """
        if not self.state:
            return {
                'error': 'No active conversation. Call start() first.',
                'known_facts': {},
                'next_question': None,
            }

        # Step 1: Record answer
        self.state.add_answer(question_id, key, value)
        self.state.mark_question_asked(question_id)

        # Step 2: Choose next question
        next_question = self.planner.choose_next_question(self.state)
        self.current_question = next_question

        # Step 3: Format response
        return {
            'known_facts': self.state.known_facts.copy(),
            'next_question': {
                'question_id': next_question.question_id,
                'text': next_question.text,
                'target_key': next_question.target_key,
                'options': next_question.options,
                'reason': next_question.reason,
                'priority': next_question.priority,
            } if next_question else None,
            'answered_fact': {
                'question_id': question_id,
                'key': key,
                'value': value,
            },
            'unknown_facts': self.state.unknown_facts.copy(),
            'conversation_status': 'complete' if not next_question else 'continue',
        }

    def answer_text(self, text: str) -> Dict[str, Any]:
        """Process natural language answer to current question

        Doctor answers in plain Russian text instead of selecting option.

        Flow:
        1. Verify state and current question exist
        2. Build question context from current question
        3. Use language engine to understand text
        4. Record facts in state
        5. Choose next question
        6. Return updated facts and next question

        Args:
            text: Natural language answer in Russian (e.g., "Нет", "Консолидации не вижу")

        Returns:
            Dict with:
            - 'known_facts': Updated facts after answer
            - 'next_question': NextQuestion object or None if complete
            - 'answered_text': Original text that was processed
            - 'language_understanding': Details from language engine
        """
        if not self.state:
            return {
                'error': 'No active conversation. Call start() first.',
                'known_facts': {},
                'next_question': None,
            }

        if not self.current_question:
            return {
                'error': 'No current question. Conversation may be complete.',
                'known_facts': self.state.known_facts.copy(),
                'next_question': None,
            }

        # Step 1: Build question context
        question_context = {
            'question_id': self.current_question.question_id,
            'target_key': self.current_question.target_key,
            'positive_value': self.current_question.options[0] if self.current_question.options else None,
            'negative_value': self.current_question.options[1] if len(self.current_question.options) > 1 else None,
        }

        # Step 2: Understand text with language engine
        understanding = self.language_engine.understand(
            text,
            'question_answer',
            question_context
        )

        # Step 3: Record extracted facts in state
        for key, value in understanding.extracted_facts.items():
            self.state.add_answer(
                question_id=question_context['question_id'],
                key=key,
                value=value
            )

        # Step 4: Mark question as asked
        self.state.mark_question_asked(question_context['question_id'])

        # Step 5: Choose next question
        next_question = self.planner.choose_next_question(self.state)
        self.current_question = next_question

        # Step 6: Update clinical case with extracted facts
        if understanding.extracted_facts:
            # Update global facts in case
            for key, value in understanding.extracted_facts.items():
                self.case.global_facts[key] = value

        # Step 7: Format response
        return {
            'known_facts': self.state.known_facts.copy(),
            'next_question': {
                'question_id': next_question.question_id,
                'text': next_question.text,
                'target_key': next_question.target_key,
                'options': next_question.options,
                'reason': next_question.reason,
                'priority': next_question.priority,
            } if next_question else None,
            'answered_text': text,
            'language_understanding': understanding.to_dict(),
            'unknown_facts': self.state.unknown_facts.copy(),
            'conversation_status': 'complete' if not next_question else 'continue',
            'case': self.case.to_dict(),
        }

    def get_state(self) -> Optional[ClinicalKnowledgeState]:
        """Get current conversation state

        Returns:
            ClinicalKnowledgeState or None if no active conversation
        """
        return self.state

    def get_case(self) -> Optional[ClinicalCase]:
        """Get current clinical case

        Returns:
            ClinicalCase or None if no active conversation
        """
        return self.case

    def reset(self) -> None:
        """Reset conversation (start fresh case)"""
        self.state = None
        self.case = None
        self.current_question = None

    def diagnose(self) -> Dict[str, Any]:
        """Trigger diagnostic engine on current state

        Returns diagnosis only when explicitly called.
        Does not run automatically during start() or answer().

        Returns:
            Dict with known_facts, diagnostic_payload, and diagnosis response
        """
        if not self.state:
            return {
                'error': 'No active conversation. Call start() first.',
                'known_facts': {},
                'diagnostic_payload': {},
                'diagnosis': None,
            }

        # Import here to avoid circular dependency
        from .diagnostic_bridge import DiagnosticBridge

        # Build diagnostic bridge
        bridge = DiagnosticBridge()

        # Get diagnostic payload
        diagnostic_payload = bridge.build_diagnose_payload(self.state)

        # Get diagnostic response
        diagnostic_response = bridge.diagnose_from_state(self.state)

        # Format response
        return {
            'known_facts': self.state.known_facts.copy(),
            'diagnostic_payload': diagnostic_payload,
            'diagnosis': {
                'status': diagnostic_response.status,
                'description': diagnostic_response.description,
                'impression': diagnostic_response.impression,
                'differential': diagnostic_response.differential,
                'syndrome_detected': diagnostic_response.syndrome_detected,
                'reasoning': diagnostic_response.reasoning,
            },
        }


def self_test():
    """Test conversation engine end-to-end"""

    print("\n" + "="*80)
    print("AYRA CONVERSATION ENGINE — SELF TEST")
    print("="*80)

    engine = ConversationEngine()

    # Test 1: start() with ground glass
    print(f"\n[TEST 1] START: Ground Glass Case")
    text1 = "Вижу локальный очаг матового стекла в средней доле правого легкого"
    print(f"Input: {text1}")

    result1 = engine.start(text1)

    print(f"\nResponse:")
    print(f"  known_facts:")
    for key, value in result1['known_facts'].items():
        print(f"    {key}: {value}")

    print(f"\n  next_question:")
    if result1['next_question']:
        nq = result1['next_question']
        print(f"    question_id: {nq['question_id']}")
        print(f"    text: {nq['text']}")
        print(f"    target_key: {nq['target_key']}")
        print(f"    options: {nq['options']}")
        print(f"    priority: {nq['priority']}")
    else:
        print(f"    None (case complete)")

    # Verify test 1
    test1_pass = (
        result1['known_facts'].get('pattern') == 'ground_glass' and
        result1['known_facts'].get('side') == 'right' and
        result1['known_facts'].get('lobe') == 'middle' and
        result1['known_facts'].get('extent') == 'focal' and
        result1['next_question'] and
        result1['next_question']['question_id'] == 'ground_glass_has_consolidation'
    )

    status1 = '✓ PASS' if test1_pass else '✗ FAIL'
    print(f"\nTest 1: {status1}")

    # Test 2: answer() to consolidation question
    print(f"\n[TEST 2] ANSWER: No Consolidation Found")
    print(f"Question: ground_glass_has_consolidation")
    print(f"Answer: ['no_consolidation']")

    result2 = engine.answer(
        question_id='ground_glass_has_consolidation',
        key='associated_findings',
        value=['no_consolidation']
    )

    print(f"\nResponse:")
    print(f"  known_facts after answer:")
    for key, value in result2['known_facts'].items():
        print(f"    {key}: {value}")

    print(f"\n  next_question: {result2['next_question']}")
    print(f"  conversation_status: {result2['conversation_status']}")

    # Verify test 2
    test2_pass = (
        result2['next_question'] is None and
        result2['conversation_status'] == 'complete' and
        result2['known_facts'].get('associated_findings') == ['no_consolidation']
    )

    status2 = '✓ PASS' if test2_pass else '✗ FAIL'
    print(f"\nTest 2: {status2}")

    # Test 3: Fresh start with reticulation
    print(f"\n[TEST 3] START: Reticulation Case")
    text3 = "В нижних долях двусторонне ретикуляция"
    print(f"Input: {text3}")

    engine.reset()  # Start fresh
    result3 = engine.start(text3)

    print(f"\nResponse:")
    print(f"  known_facts:")
    for key, value in result3['known_facts'].items():
        print(f"    {key}: {value}")

    print(f"\n  next_question:")
    if result3['next_question']:
        nq = result3['next_question']
        print(f"    question_id: {nq['question_id']}")
        print(f"    text: {nq['text']}")

    # Verify test 3
    test3_pass = (
        result3['known_facts'].get('pattern') == 'reticulation' and
        result3['next_question'] and
        result3['next_question']['question_id'] == 'reticulation_has_traction_bronchiectasis'
    )

    status3 = '✓ PASS' if test3_pass else '✗ FAIL'
    print(f"\nTest 3: {status3}")

    # Test 4: start() with all facts already known
    print(f"\n[TEST 4] START: Complete Case (all facts known)")
    text4 = "В нижних долях двусторонне ретикуляция и тракционные бронхоэктазы"
    print(f"Input: {text4}")

    engine.reset()  # Start fresh
    result4 = engine.start(text4)

    print(f"\nResponse:")
    print(f"  known_facts:")
    for key, value in result4['known_facts'].items():
        print(f"    {key}: {value}")

    print(f"\n  next_question: {result4['next_question']}")

    # Verify test 4
    test4_pass = (
        result4['known_facts'].get('pattern') == 'reticulation' and
        result4['known_facts'].get('associated_findings') == ['traction_bronchiectasis'] and
        result4['next_question'] is None
    )

    status4 = '✓ PASS' if test4_pass else '✗ FAIL'
    print(f"\nTest 4: {status4}")

    # Test 5: diagnose() method
    print(f"\n[TEST 5] DIAGNOSE: Trigger diagnostic engine")
    engine.reset()  # Start fresh

    # Start conversation
    text5 = "Вижу локальный очаг матового стекла в средней доле правого легкого"
    result5a = engine.start(text5)
    print(f"Input: {text5}")

    # Answer consolidation question
    result5b = engine.answer(
        question_id='ground_glass_has_consolidation',
        key='associated_findings',
        value=['no_consolidation']
    )
    print(f"Answer: no_consolidation")

    # Call diagnose()
    result5 = engine.diagnose()

    print(f"\nDiagnosis response:")
    print(f"  status: {result5['diagnosis']['status']}")
    print(f"  diagnostic_payload.pattern: {result5['diagnostic_payload'].get('pattern')}")
    print(f"  diagnostic_payload.location_context.laterality: {result5['diagnostic_payload']['location_context'].get('laterality')}")
    print(f"  diagnostic_payload.location_context.distribution: {result5['diagnostic_payload']['location_context'].get('distribution')}")
    print(f"  diagnostic_payload.location_context.extent: {result5['diagnostic_payload']['location_context'].get('extent')}")

    # Verify test 5
    test5_pass = (
        result5['diagnosis']['status'] == 'ok' and
        result5['diagnostic_payload'].get('pattern') == 'ground_glass' and
        result5['diagnostic_payload']['location_context'].get('laterality') == 'right' and
        result5['diagnostic_payload']['location_context'].get('distribution') == 'middle' and
        result5['diagnostic_payload']['location_context'].get('extent') == 'focal'
    )

    status5 = '✓ PASS' if test5_pass else '✗ FAIL'
    print(f"\nTest 5: {status5}")

    # Test 6: answer_text() with natural language
    print(f"\n[TEST 6] ANSWER_TEXT: Natural Language Answer")
    engine.reset()

    text6a = "Вижу локальный очаг матового стекла в средней доле правого легкого"
    result6a = engine.start(text6a)
    print(f"Start: {text6a}")

    text6b = "Нет, консолидации не вижу"
    print(f"Answer (text): {text6b}")

    result6 = engine.answer_text(text6b)

    print(f"\nResponse:")
    print(f"  answered_text: {result6['answered_text']}")
    print(f"  known_facts.associated_findings: {result6['known_facts'].get('associated_findings')}")
    print(f"  next_question: {result6['next_question']}")
    print(f"  conversation_status: {result6['conversation_status']}")

    test6_pass = (
        result6['known_facts'].get('associated_findings') == ['no_consolidation'] and
        result6['next_question'] is None and
        result6['conversation_status'] == 'complete'
    )

    status6 = '✓ PASS' if test6_pass else '✗ FAIL'
    print(f"\nTest 6: {status6}")

    # Test 7: answer_text() with severity modifier
    print(f"\n[TEST 7] ANSWER_TEXT: With Severity Modifier")
    engine.reset()

    text7a = "Вижу локальный очаг матового стекла в средней доле правого легкого"
    result7a = engine.start(text7a)
    print(f"Start: {text7a}")

    text7b = "Есть небольшой участок консолидации"
    print(f"Answer (text): {text7b}")

    result7 = engine.answer_text(text7b)

    print(f"\nResponse:")
    print(f"  answered_text: {result7['answered_text']}")
    print(f"  known_facts.associated_findings: {result7['known_facts'].get('associated_findings')}")
    print(f"  known_facts.severity: {result7['known_facts'].get('severity')}")

    test7_pass = (
        result7['known_facts'].get('associated_findings') == ['consolidation'] and
        result7['known_facts'].get('severity') == 'mild'
    )

    status7 = '✓ PASS' if test7_pass else '✗ FAIL'
    print(f"\nTest 7: {status7}")

    # Test 8: Clinical case creation in start()
    print(f"\n[TEST 8] CLINICAL CASE: Created in start()")
    engine.reset()

    text8 = "Вижу локальный очаг матового стекла в средней доле правого легкого"
    result8 = engine.start(text8)

    print(f"Input: {text8}")
    print(f"\nCase info:")
    print(f"  case_id: {result8.get('case', {}).get('case_id')}")
    print(f"  findings_count: {len(result8.get('case', {}).get('findings', []))}")

    case = engine.get_case()
    if case:
        print(f"  first finding pattern: {case.findings[0].pattern if case.findings else None}")
        test8_pass = (
            len(case.findings) == 1 and
            case.findings[0].pattern == 'ground_glass'
        )
    else:
        test8_pass = False

    status8 = '✓ PASS' if test8_pass else '✗ FAIL'
    print(f"\nTest 8: {status8}")

    # Test 9: Clinical case updated in answer_text()
    print(f"\n[TEST 9] CLINICAL CASE: Updated in answer_text()")
    text9 = "Нет, консолидации не вижу"
    print(f"Answer: {text9}")

    result9 = engine.answer_text(text9)

    print(f"\nCase info after answer:")
    print(f"  findings_count: {len(result9.get('case', {}).get('findings', []))}")
    print(f"  global_facts: {result9.get('case', {}).get('global_facts', {})}")

    case = engine.get_case()
    if case:
        test9_pass = (
            'no_consolidation' in case.global_facts.get('associated_findings', []) or
            'associated_findings' in case.global_facts
        )
    else:
        test9_pass = False

    status9 = '✓ PASS' if test9_pass else '✗ FAIL'
    print(f"\nTest 9: {status9}")

    # Test 10: Clinical case reset
    print(f"\n[TEST 10] CLINICAL CASE: Reset clears case")
    engine.reset()

    case = engine.get_case()
    test10_pass = case is None

    status10 = '✓ PASS' if test10_pass else '✗ FAIL'
    print(f"Test 10: {status10}")

    # Summary
    print("\n" + "="*80)
    all_pass = all([test1_pass, test2_pass, test3_pass, test4_pass, test5_pass, test6_pass, test7_pass, test8_pass, test9_pass, test10_pass])
    if all_pass:
        print("ALL TESTS: ✓ PASS")
    else:
        print("SOME TESTS: ✗ FAIL")
    print("="*80 + "\n")


if __name__ == "__main__":
    self_test()
