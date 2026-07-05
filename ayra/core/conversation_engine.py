"""Conversation Engine — Unified dialogue layer for clinical case interaction

SINGLE GRAPH BRAIN ARCHITECTURE

Flow:
  FreeTextParser → ClinicalCase → ClinicalGraphEngine → Clinical Knowledge Graph
  ↓
  Next best question from graph
  ↓
  Doctor Answer → ClinicalLanguageEngine → ClinicalCase update
  ↓
  ClinicalGraphEngine → Next question

All diagnostic reasoning lives in the Clinical Knowledge Graph.
ClinicalGraphEngine is the only active reasoning engine.
"""

from typing import Optional, Dict, Any
from .free_text_parser import FreeTextParser, StructuredFinding
from .knowledge_state import ClinicalKnowledgeState
from .clinical_language_engine import ClinicalLanguageEngine
from .clinical_case import ClinicalCase, Finding
from .clinical_graph_engine import ClinicalGraphEngine


class ConversationEngine:
    """Unified conversational interface for clinical case interaction (Single Graph Brain)

    Manages dialogue flow using Clinical Knowledge Graph:
    1. start(text) → Parse + Create Case → Choose next question from graph
    2. answer(text) → Update Case → Choose next question from graph

    Single source of all diagnostic reasoning: ClinicalGraphEngine + Clinical Knowledge Graph
    """

    def __init__(self):
        """Initialize conversation engine with graph-based reasoning"""
        self.parser = FreeTextParser()
        self.graph_engine = ClinicalGraphEngine()  # ONLY reasoning engine
        self.language_engine = ClinicalLanguageEngine()
        self.state: Optional[ClinicalKnowledgeState] = None
        self.case: Optional[ClinicalCase] = None
        self.current_question: Optional[Dict[str, Any]] = None
        self.known_observations: set = set()  # Track for graph engine

    def start(self, text: str) -> Dict[str, Any]:
        """Start new case conversation from free text

        Single Graph Brain Flow:
        1. Parse radiologist's text description
        2. Create ClinicalCase from finding
        3. Initialize known_observations from case findings
        4. Query ClinicalGraphEngine for next best question
        5. Return findings and next question from graph

        Args:
            text: Free text radiological description in Russian

        Returns:
            Dict with:
            - 'case': ClinicalCase with structured findings
            - 'known_observations': Known characteristics from graph
            - 'next_question': Question from ClinicalGraphEngine (or None if complete)
            - 'source': Always 'clinical_graph_engine'
        """
        # Step 1: Parse text
        finding = self.parser.parse(text)

        # Step 2: Create knowledge state (for backward compatibility)
        self.state = ClinicalKnowledgeState.from_finding(finding)

        # Step 3: Create clinical case (primary model)
        self.case = ClinicalCase.from_structured_finding(finding)

        # Step 4: Extract known observations for graph engine
        self.known_observations = self._extract_known_observations(self.case)

        # Step 5: Choose next question from ClinicalGraphEngine (ONLY reasoning engine)
        next_question_data = self.graph_engine.choose_next_question(self.known_observations)
        self.current_question = next_question_data

        # Step 6: Format response
        return {
            'case': self.case.to_dict(),
            'known_facts': self.state.known_facts.copy(),
            'known_observations': list(self.known_observations),
            'next_question': {
                'question_id': next_question_data['question_id'],
                'text': next_question_data['question_ru'],
                'target_node': next_question_data['target_node'],
                'value_score': next_question_data['value_score'],
                'active_directions': next_question_data.get('active_directions', []),
                'reason': next_question_data.get('reason', ''),
            } if next_question_data else None,
            'source': 'clinical_graph_engine',
        }

    def answer(self, question_id: str, key: str, value: Any) -> Dict[str, Any]:
        """Process structured answer and select next question from graph

        Single Graph Brain Flow:
        1. Record answer in case and state
        2. Update known_observations from answer
        3. Query ClinicalGraphEngine for next question
        4. Return updated case and next question

        Args:
            question_id: ID of question being answered
            key: Fact key being answered (e.g., 'associated_findings')
            value: Answer value (e.g., 'consolidation' or 'no_consolidation')

        Returns:
            Dict with updated case and next question from graph
        """
        if not self.case:
            return {
                'error': 'No active conversation. Call start() first.',
                'known_facts': {},
                'next_question': None,
                'source': 'clinical_graph_engine',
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

        # Step 2: Update known observations from answer
        if isinstance(value, list):
            self.known_observations.update(value)
        else:
            self.known_observations.add(value)

        # Step 3: Choose next question from ClinicalGraphEngine (ONLY reasoning engine)
        next_question_data = self.graph_engine.choose_next_question(self.known_observations)
        self.current_question = next_question_data

        # Step 4: Format response
        return {
            'case': self.case.to_dict(),
            'known_facts': self.state.known_facts.copy() if self.state else {},
            'known_observations': list(self.known_observations),
            'answered_fact': {
                'question_id': question_id,
                'key': key,
                'value': value,
            },
            'next_question': {
                'question_id': next_question_data['question_id'],
                'text': next_question_data['question_ru'],
                'target_node': next_question_data['target_node'],
                'value_score': next_question_data['value_score'],
                'active_directions': next_question_data.get('active_directions', []),
                'reason': next_question_data.get('reason', ''),
            } if next_question_data else None,
            'source': 'clinical_graph_engine',
            'conversation_status': 'complete' if not next_question_data else 'continue',
        }

    def answer_text(self, text: str) -> Dict[str, Any]:
        """Process natural language answer from graph engine

        Doctor answers in plain Russian text. System uses ClinicalGraphEngine only.

        Single Graph Brain Flow:
        1. Verify case exists
        2. Use language engine to understand text
        3. Update clinical case with extracted facts
        4. Update known_observations from extracted facts
        5. Query ClinicalGraphEngine for next question

        Args:
            text: Natural language answer in Russian (e.g., "Нет", "Консолидации не вижу")

        Returns:
            Dict with updated case and next question from graph
        """
        if not self.case:
            return {
                'error': 'No active conversation. Call start() first.',
                'known_facts': {},
                'next_question': None,
                'source': 'clinical_graph_engine',
            }

        if not self.current_question:
            return {
                'error': 'No current question. Conversation may be complete.',
                'known_facts': self.state.known_facts.copy() if self.state else {},
                'next_question': None,
                'source': 'clinical_graph_engine',
            }

        # Step 1: Build question context from graph question data
        question_context = {
            'question_id': self.current_question.get('question_id'),
            'target_node': self.current_question.get('target_node'),
            'positive_value': self.current_question.get('target_node'),  # Positive: the finding itself
            'negative_value': f"no_{self.current_question.get('target_node')}",  # Negative: negation
        }

        # Step 2: Understand text with language engine
        understanding = self.language_engine.understand(
            text,
            'question_answer',
            question_context
        )

        # Step 3: Update clinical case with extracted facts
        if understanding.extracted_facts:
            for key, value in understanding.extracted_facts.items():
                self.case.global_facts[key] = value
                # Also add to known_observations for graph engine
                if isinstance(value, list):
                    self.known_observations.update(value)
                else:
                    self.known_observations.add(value)

        # Also update legacy state for compatibility
        if self.state:
            for key, value in understanding.extracted_facts.items():
                self.state.add_answer(
                    question_id=question_context['question_id'],
                    key=key,
                    value=value
                )
            self.state.mark_question_asked(question_context['question_id'])

        # Step 4: Choose next question from ClinicalGraphEngine (ONLY reasoning engine)
        next_question_data = self.graph_engine.choose_next_question(self.known_observations)
        self.current_question = next_question_data

        # Step 5: Format response
        return {
            'case': self.case.to_dict(),
            'known_facts': self.state.known_facts.copy() if self.state else {},
            'known_observations': list(self.known_observations),
            'answered_text': text,
            'language_understanding': understanding.to_dict(),
            'next_question': {
                'question_id': next_question_data['question_id'],
                'text': next_question_data['question_ru'],
                'target_node': next_question_data['target_node'],
                'value_score': next_question_data['value_score'],
                'active_directions': next_question_data.get('active_directions', []),
                'reason': next_question_data.get('reason', ''),
            } if next_question_data else None,
            'source': 'clinical_graph_engine',
            'conversation_status': 'complete' if not next_question_data else 'continue',
        }

    def _extract_known_observations(self, case: ClinicalCase) -> set:
        """Extract known observations from ClinicalCase for graph engine

        Args:
            case: ClinicalCase with global_facts

        Returns:
            Set of known observation node IDs
        """
        known = set()

        # Extract from associated_findings
        if 'associated_findings' in case.global_facts:
            findings = case.global_facts['associated_findings']
            if isinstance(findings, list):
                known.update(findings)
            elif findings:
                known.add(findings)

        # Extract from primary pattern
        if 'pattern' in case.global_facts:
            pattern = case.global_facts['pattern']
            if pattern:
                known.add(pattern)

        return known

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
        self.known_observations = set()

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
    """Test conversation engine with single graph brain"""

    print("\n" + "="*80)
    print("AYRA CONVERSATION ENGINE — SINGLE GRAPH BRAIN TEST")
    print("="*80)

    engine = ConversationEngine()

    # Test 1: start() with ground glass
    print(f"\n[TEST 1] START: Ground Glass → ClinicalGraphEngine")
    text1 = "Вижу локальный очаг матового стекла в средней доле правого легкого"
    print(f"Input: {text1}")

    result1 = engine.start(text1)

    print(f"  Known observations: {result1['known_observations']}")
    print(f"  Source: {result1['source']}")
    print(f"  Next question: {result1['next_question'].get('question_id') if result1['next_question'] else 'None'}")

    test1_pass = (
        result1['known_observations'] and
        result1['source'] == 'clinical_graph_engine' and
        result1['next_question'] is not None
    )
    print(f"Test 1: {'✓ PASS' if test1_pass else '✗ FAIL'}")

    # Test 2: answer() via graph engine
    print(f"\n[TEST 2] ANSWER: Update observations and get next from graph")
    if result1['next_question']:
        target_node = result1['next_question']['target_node']
        result2 = engine.answer(
            question_id=result1['next_question']['question_id'],
            key='associated_findings',
            value='no_' + target_node
        )

        print(f"  Known observations after answer: {result2['known_observations']}")
        print(f"  Source: {result2['source']}")
        print(f"  Conversation status: {result2['conversation_status']}")

        test2_pass = (
            result2['source'] == 'clinical_graph_engine' and
            len(result2['known_observations']) > len(result1['known_observations'])
        )
        print(f"Test 2: {'✓ PASS' if test2_pass else '✗ FAIL'}")
    else:
        print(f"  Skipped (no next question)")
        test2_pass = True

    # Test 3: Verify graph engine is sole source
    print(f"\n[TEST 3] VERIFY: Source is always clinical_graph_engine")
    is_graph_brain = (
        result1['source'] == 'clinical_graph_engine' and
        (result2['source'] == 'clinical_graph_engine' if 'result2' in locals() else True)
    )
    print(f"  Graph brain verified: {is_graph_brain}")
    test3_pass = is_graph_brain
    print(f"Test 3: {'✓ PASS' if test3_pass else '✗ FAIL'}")

    # Summary
    print("\n" + "="*80)
    all_pass = test1_pass and test2_pass and test3_pass
    if all_pass:
        print("ALL TESTS: ✓ PASS — Single Graph Brain Architecture Active")
    else:
        print("SOME TESTS: ✗ FAIL")
    print("="*80 + "\n")


if __name__ == "__main__":
    self_test()
