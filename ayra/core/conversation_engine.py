"""Conversation Engine — Unified dialogue layer for clinical case interaction

ARCHITECTURE V4 — Open Diagnostic Direction Navigation

Flow:
  Clinical Language Engine → Clinical Case → HypothesisEngineV2 →
  Open Directions + Critical Observation → Question Selection →
  Doctor Answer → Update Case → Re-analyze

Integrates:
  - FreeTextParser: Parse radiologist free text
  - ClinicalLanguageEngine: Understand natural language answers
  - ClinicalCase: Multi-finding case model
  - HypothesisEngineV2: Identify open directions, critical observations
  - QuestionPlanner: Convert observations to natural language questions (fallback)
"""

from typing import Optional, Dict, Any
from .free_text_parser import FreeTextParser, StructuredFinding
from .knowledge_state import ClinicalKnowledgeState
from .question_planner import QuestionPlanner, NextQuestion
from .clinical_language_engine import ClinicalLanguageEngine
from .clinical_case import ClinicalCase, Finding
from .hypothesis_engine_v2 import HypothesisEngineV2
from .diagnostic_directions import DiagnosticAnalysis


class ConversationEngine:
    """Unified conversational interface for clinical case interaction (Architecture V4)

    Manages dialogue flow using open diagnostic directions:
    1. start(text) → Parse + Create Case → Analyze directions → Select observation
    2. answer(text) → Update Case → Re-analyze directions → Select next observation

    Primary source of question logic: HypothesisEngineV2.analyze()
    Fallback: QuestionPlanner (legacy pattern-based selection)
    """

    def __init__(self):
        """Initialize conversation engine with V4 components"""
        self.parser = FreeTextParser()
        self.hypothesis_engine = HypothesisEngineV2()  # PRIMARY: Open directions
        self.planner = QuestionPlanner()  # FALLBACK: Pattern-based (legacy)
        self.language_engine = ClinicalLanguageEngine()
        self.state: Optional[ClinicalKnowledgeState] = None
        self.case: Optional[ClinicalCase] = None
        self.current_question: Optional[NextQuestion] = None
        self.last_analysis: Optional[DiagnosticAnalysis] = None

    def start(self, text: str) -> Dict[str, Any]:
        """Start new case conversation from free text

        V4 Flow:
        1. Parse radiologist's text description
        2. Create ClinicalCase from finding
        3. Analyze case with HypothesisEngineV2 to identify open directions
        4. Extract most critical observation
        5. Return findings, open directions, and next question

        Args:
            text: Free text radiological description in Russian

        Returns:
            Dict with:
            - 'case': ClinicalCase with structured findings
            - 'analysis': DiagnosticAnalysis with open directions
            - 'next_observation': Critical observation needed
            - 'next_question': NextQuestion text for physician
            - 'reasoning': Why this observation matters
        """
        # Step 1: Parse text
        finding = self.parser.parse(text)

        # Step 2: Create knowledge state (for backward compatibility)
        self.state = ClinicalKnowledgeState.from_finding(finding)

        # Step 3: Create clinical case (V4 primary model)
        self.case = ClinicalCase.from_structured_finding(finding)

        # Step 4: ANALYZE with HypothesisEngineV2 (PRIMARY source)
        self.last_analysis = self.hypothesis_engine.analyze(self.case)

        # Step 5: Generate next question from critical observation
        next_question = self._observation_to_question(
            self.last_analysis.most_critical_observation
        )
        self.current_question = next_question

        # Step 6: Format response
        return {
            'case': self.case.to_dict(),
            'known_facts': self.state.known_facts.copy(),
            'analysis': self.last_analysis.to_dict() if self.last_analysis else None,
            'next_observation': self.last_analysis.most_critical_observation if self.last_analysis else None,
            'next_question': {
                'question_id': next_question.question_id,
                'text': next_question.text,
                'target_key': next_question.target_key,
                'options': next_question.options,
                'reason': next_question.reason,
                'priority': next_question.priority,
            } if next_question else None,
            'reasoning': self.last_analysis.observation_rationale if self.last_analysis else None,
            'open_directions': [d.direction_id for d in self.last_analysis.open_directions] if self.last_analysis else [],
        }

    def answer(self, question_id: str, key: str, value: Any) -> Dict[str, Any]:
        """Process structured answer and select next observation (V4)

        Flow:
        1. Record answer in case and state
        2. Re-analyze case with HypothesisEngineV2 (PRIMARY)
        3. Extract new critical observation
        4. Convert to question if needed, else use fallback
        5. Return updated case and next question

        Args:
            question_id: ID of question being answered
            key: Fact key being answered (e.g., 'associated_findings')
            value: Answer value (e.g., 'consolidation' or 'no_consolidation')

        Returns:
            Dict with updated case, analysis, and next question
        """
        if not self.case:
            return {
                'error': 'No active conversation. Call start() first.',
                'known_facts': {},
                'next_question': None,
            }

        # Step 1: Record answer in case
        if key not in self.case.global_facts:
            self.case.global_facts[key] = []
        if not isinstance(self.case.global_facts[key], list):
            self.case.global_facts[key] = [self.case.global_facts[key]]
        self.case.global_facts[key].append(value)

        # Also record in legacy state for compatibility
        if self.state:
            self.state.add_answer(question_id, key, value)
            self.state.mark_question_asked(question_id)

        # Step 2: RE-ANALYZE with HypothesisEngineV2 (PRIMARY)
        self.last_analysis = self.hypothesis_engine.analyze(self.case)

        # Step 3: Generate next question from critical observation
        next_question = self._observation_to_question(
            self.last_analysis.most_critical_observation
        ) if self.last_analysis else None
        self.current_question = next_question

        # Step 4: Format response
        return {
            'case': self.case.to_dict(),
            'known_facts': self.state.known_facts.copy() if self.state else {},
            'answered_fact': {
                'question_id': question_id,
                'key': key,
                'value': value,
            },
            'analysis': self.last_analysis.to_dict() if self.last_analysis else None,
            'next_observation': self.last_analysis.most_critical_observation if self.last_analysis else None,
            'next_question': {
                'question_id': next_question.question_id,
                'text': next_question.text,
                'target_key': next_question.target_key,
                'options': next_question.options,
                'reason': next_question.reason,
                'priority': next_question.priority,
            } if next_question else None,
            'reasoning': self.last_analysis.observation_rationale if self.last_analysis else None,
            'open_directions': [d.direction_id for d in self.last_analysis.open_directions] if self.last_analysis else [],
            'conversation_status': 'complete' if not next_question else 'continue',
        }

    def answer_text(self, text: str) -> Dict[str, Any]:
        """Process natural language answer using V4 analysis

        Doctor answers in plain Russian text. System re-analyzes with HypothesisEngineV2.

        Flow (V4):
        1. Verify case exists
        2. Use language engine to understand text
        3. Update clinical case with extracted facts
        4. RE-ANALYZE with HypothesisEngineV2 (PRIMARY)
        5. Extract critical observation from analysis
        6. Convert observation to question

        Args:
            text: Natural language answer in Russian (e.g., "Нет", "Консолидации не вижу")

        Returns:
            Dict with updated case, analysis, and next question
        """
        if not self.case:
            return {
                'error': 'No active conversation. Call start() first.',
                'known_facts': {},
                'next_question': None,
            }

        if not self.current_question:
            return {
                'error': 'No current question. Conversation may be complete.',
                'known_facts': self.state.known_facts.copy() if self.state else {},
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

        # Step 3: Update clinical case with extracted facts (PRIMARY V4)
        if understanding.extracted_facts:
            for key, value in understanding.extracted_facts.items():
                self.case.global_facts[key] = value

        # Also update legacy state for compatibility
        if self.state:
            for key, value in understanding.extracted_facts.items():
                self.state.add_answer(
                    question_id=question_context['question_id'],
                    key=key,
                    value=value
                )
            self.state.mark_question_asked(question_context['question_id'])

        # Step 4: RE-ANALYZE with HypothesisEngineV2 (PRIMARY SOURCE)
        self.last_analysis = self.hypothesis_engine.analyze(self.case)

        # Step 5: Generate next question from critical observation
        next_question = self._observation_to_question(
            self.last_analysis.most_critical_observation
        ) if self.last_analysis else None
        self.current_question = next_question

        # Step 6: Format response
        return {
            'case': self.case.to_dict(),
            'known_facts': self.state.known_facts.copy() if self.state else {},
            'answered_text': text,
            'language_understanding': understanding.to_dict(),
            'analysis': self.last_analysis.to_dict() if self.last_analysis else None,
            'next_observation': self.last_analysis.most_critical_observation if self.last_analysis else None,
            'next_question': {
                'question_id': next_question.question_id,
                'text': next_question.text,
                'target_key': next_question.target_key,
                'options': next_question.options,
                'reason': next_question.reason,
                'priority': next_question.priority,
            } if next_question else None,
            'reasoning': self.last_analysis.observation_rationale if self.last_analysis else None,
            'open_directions': [d.direction_id for d in self.last_analysis.open_directions] if self.last_analysis else [],
            'conversation_status': 'complete' if not next_question else 'continue',
        }

    def _observation_to_question(self, observation: Optional[str]) -> Optional[NextQuestion]:
        """Convert critical observation into natural language question

        Maps observation names (e.g., 'consolidation', 'honeycombing') to questions.
        Falls back to QuestionPlanner if observation not in mapping.

        Args:
            observation: Critical observation name (e.g., 'consolidation')

        Returns:
            NextQuestion or None if no observation or question generation fails
        """
        if not observation:
            return None

        # V4 Direct mapping: observation → question
        observation_to_question_map = {
            'consolidation': {
                'question_id': 'v4_consolidation',
                'text': 'Обнаруживается ли консолидация?',
                'target_key': 'associated_findings',
                'options': ['consolidation', 'no_consolidation'],
                'reason': f'Критическое наблюдение для дифференциации: {observation}',
                'priority': 100,
            },
            'honeycombing': {
                'question_id': 'v4_honeycombing',
                'text': 'Видна ли сотовая перестройка (honeycombing)?',
                'target_key': 'associated_findings',
                'options': ['honeycombing', 'no_honeycombing'],
                'reason': f'Критическое наблюдение для дифференциации: {observation}',
                'priority': 100,
            },
            'traction_bronchiectasis': {
                'question_id': 'v4_traction_bronchiectasis',
                'text': 'Есть ли тракционные бронхоэктазы?',
                'target_key': 'associated_findings',
                'options': ['traction_bronchiectasis', 'no_traction_bronchiectasis'],
                'reason': f'Критическое наблюдение для дифференциации: {observation}',
                'priority': 100,
            },
            'air_bronchogram': {
                'question_id': 'v4_air_bronchogram',
                'text': 'Видна ли воздушная бронхограмма в консолидации?',
                'target_key': 'associated_findings',
                'options': ['air_bronchogram', 'no_air_bronchogram'],
                'reason': f'Критическое наблюдение для дифференциации: {observation}',
                'priority': 100,
            },
            'air_trapping': {
                'question_id': 'v4_air_trapping',
                'text': 'Обнаруживается ли ловушка воздуха?',
                'target_key': 'associated_findings',
                'options': ['air_trapping', 'no_air_trapping'],
                'reason': f'Критическое наблюдение для дифференциации: {observation}',
                'priority': 100,
            },
        }

        # Get question from mapping or return None
        if observation in observation_to_question_map:
            template = observation_to_question_map[observation]
            return NextQuestion(**template)

        # Fallback: return None (physician should call answer_text() instead)
        return None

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
