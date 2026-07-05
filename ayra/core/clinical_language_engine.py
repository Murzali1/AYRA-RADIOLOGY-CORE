"""Clinical Language Engine — Unified language understanding for Ayra

Rule-based understanding of Russian medical descriptions and answers.
Modes: INITIAL_DESCRIPTION, QUESTION_ANSWER.
No LLM, no APIs — pure text parsing with clinical context.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List, Set
from enum import Enum
from .free_text_parser import FreeTextParser


class UnderstandingMode(Enum):
    """Understanding modes"""
    INITIAL_DESCRIPTION = "initial_description"
    QUESTION_ANSWER = "question_answer"


@dataclass
class LanguageUnderstandingResult:
    """Result of clinical language understanding

    Attributes:
        mode: Understanding mode (initial_description or question_answer)
        raw_text: Original input text
        extracted_facts: Facts extracted from text
        intent: Clinical intent (e.g., 'describe_finding', 'answer_yes', 'express_uncertainty')
        confidence: Confidence scores for extracted facts
        uncertainty: True if text expresses uncertainty
        negation: True if text contains negation
        unknown: True if text indicates inability to assess
    """
    mode: str
    raw_text: str
    extracted_facts: Dict[str, Any] = field(default_factory=dict)
    intent: Optional[str] = None
    confidence: Dict[str, float] = field(default_factory=dict)
    uncertainty: bool = False
    negation: bool = False
    unknown: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary"""
        return {
            'mode': self.mode,
            'raw_text': self.raw_text,
            'extracted_facts': self.extracted_facts,
            'intent': self.intent,
            'confidence': self.confidence,
            'uncertainty': self.uncertainty,
            'negation': self.negation,
            'unknown': self.unknown,
        }


class ClinicalLanguageEngine:
    """Unified clinical language understanding engine

    Understands Russian medical descriptions and answers without external APIs.
    Pure rule-based text parsing with clinical context awareness.
    """

    # YES patterns
    YES_PATTERNS = {
        'да', 'есть', 'определяется', 'имеется', 'присутствует', 'вижу',
        'выявляется', 'обнаруживается', 'заметно', 'видно'
    }

    # NO patterns
    NO_PATTERNS = {
        'нет', 'не вижу', 'не определяется', 'отсутствует', 'без признаков',
        'не выявляется', 'не обнаруживается', 'не видно', 'нет признаков',
        'нет данных', 'не обнаружено'
    }

    # UNCERTAIN patterns
    UNCERTAIN_PATTERNS = {
        'не уверен', 'сомнительно', 'возможно', 'под вопросом',
        'затрудняюсь', 'неясно', 'неопределенный', 'спорный'
    }

    # UNKNOWN patterns
    UNKNOWN_PATTERNS = {
        'не оценивается', 'не могу оценить', 'плохо видно', 'артефакты',
        'артефакт', 'шум', 'движение', 'не удается оценить', 'невозможно оценить'
    }

    # SEVERITY patterns
    SEVERITY_PATTERNS = {
        'mild': {
            'небольшой', 'слабо выраженный', 'минимальный', 'умеренный',
            'слабый', 'легкий', 'маленький', 'незначительный'
        },
        'moderate': {
            'умеренный', 'местами', 'среднего размера', 'средне', 'в умеренном количестве'
        },
        'severe': {
            'выраженный', 'значительный', 'массивный', 'интенсивный',
            'выраженная', 'обширный', 'большой', 'тяжелый'
        }
    }

    def __init__(self):
        """Initialize clinical language engine"""
        self.parser = FreeTextParser()

    def understand(
        self,
        text: str,
        mode: str,
        question_context: Optional[Dict[str, Any]] = None
    ) -> LanguageUnderstandingResult:
        """Understand clinical language in given mode

        Args:
            text: Input text (Russian)
            mode: Understanding mode ('initial_description' or 'question_answer')
            question_context: Context for question_answer mode (question_id, target_key, etc.)

        Returns:
            LanguageUnderstandingResult with extracted facts
        """
        text = text.strip()

        if mode == UnderstandingMode.INITIAL_DESCRIPTION.value or \
           mode == 'initial_description':
            return self._understand_initial_description(text)

        elif mode == UnderstandingMode.QUESTION_ANSWER.value or \
             mode == 'question_answer':
            return self._understand_question_answer(text, question_context)

        else:
            return LanguageUnderstandingResult(
                mode=mode,
                raw_text=text,
                intent='unknown_mode'
            )

    def _understand_initial_description(self, text: str) -> LanguageUnderstandingResult:
        """Understand initial clinical description

        Uses FreeTextParser to extract structured finding.
        """
        # Parse with FreeTextParser
        finding = self.parser.parse(text)

        # Extract facts from finding
        extracted_facts = {}
        confidence = {}

        if finding.pattern:
            extracted_facts['pattern'] = finding.pattern
            confidence['pattern'] = 1.0

        if finding.side:
            extracted_facts['side'] = finding.side
            confidence['side'] = 1.0

        if finding.lobe:
            extracted_facts['lobe'] = finding.lobe
            confidence['lobe'] = 1.0

        if finding.segment:
            extracted_facts['segment'] = finding.segment
            confidence['segment'] = 1.0

        if finding.extent:
            extracted_facts['extent'] = finding.extent
            confidence['extent'] = 1.0

        if finding.distribution:
            extracted_facts['distribution'] = finding.distribution
            confidence['distribution'] = 1.0

        if finding.associated_findings:
            extracted_facts['associated_findings'] = finding.associated_findings
            confidence['associated_findings'] = 1.0

        return LanguageUnderstandingResult(
            mode='initial_description',
            raw_text=text,
            extracted_facts=extracted_facts,
            intent='describe_finding',
            confidence=confidence,
            uncertainty=False,
            negation=False,
            unknown=False
        )

    def _understand_question_answer(
        self,
        text: str,
        question_context: Optional[Dict[str, Any]] = None
    ) -> LanguageUnderstandingResult:
        """Understand question answer in clinical context

        Parses yes/no/uncertain/unknown answers with severity modifiers.
        """
        text_lower = text.lower()

        # Initialize result
        result = LanguageUnderstandingResult(
            mode='question_answer',
            raw_text=text,
            extracted_facts={},
            confidence={},
        )

        # Check for UNKNOWN first (highest priority)
        if self._has_unknown(text_lower):
            result.unknown = True
            result.intent = 'express_unknown'
            return result

        # Check for UNCERTAIN
        if self._has_uncertain(text_lower):
            result.uncertainty = True
            result.intent = 'express_uncertainty'
            return result

        # Check for NO patterns
        has_no = self._has_no(text_lower)

        # Check for YES patterns
        has_yes = self._has_yes(text_lower)

        # Determine primary response
        if has_no:
            result.negation = True
            result.intent = 'answer_no'
        elif has_yes:
            result.intent = 'answer_yes'
        else:
            # No clear yes/no — uncertainty
            result.uncertainty = True
            result.intent = 'unclear_answer'
            return result

        # If question_context provided, map to specific fact
        if question_context:
            target_key = question_context.get('target_key')

            if has_no:
                negative_value = question_context.get('negative_value')
                if negative_value:
                    if isinstance(negative_value, str):
                        result.extracted_facts[target_key] = [negative_value]
                    else:
                        result.extracted_facts[target_key] = [negative_value]
                    result.confidence[target_key] = 0.95
            else:
                positive_value = question_context.get('positive_value')
                if positive_value:
                    if isinstance(positive_value, str):
                        result.extracted_facts[target_key] = [positive_value]
                    else:
                        result.extracted_facts[target_key] = [positive_value]
                    result.confidence[target_key] = 0.95

            # Check for severity modifier
            severity = self._extract_severity(text_lower)
            if severity:
                result.extracted_facts['severity'] = severity
                result.confidence['severity'] = 0.85

        else:
            # No question context — just return yes/no intent
            if has_no:
                result.extracted_facts['answer'] = 'no'
            else:
                result.extracted_facts['answer'] = 'yes'

            result.confidence['answer'] = 0.9

        return result

    def _has_yes(self, text: str) -> bool:
        """Check if text contains YES pattern"""
        text_clean = self._clean_text(text)
        for pattern in self.YES_PATTERNS:
            if pattern in text_clean:
                return True
        return False

    def _has_no(self, text: str) -> bool:
        """Check if text contains NO pattern"""
        text_clean = self._clean_text(text)

        # Special handling for negation patterns
        for pattern in self.NO_PATTERNS:
            if pattern in text_clean:
                return True

        # Also check for "нет" + noun phrases
        if 'нет' in text_clean:
            return True

        return False

    def _has_uncertain(self, text: str) -> bool:
        """Check if text contains UNCERTAIN pattern"""
        text_clean = self._clean_text(text)
        for pattern in self.UNCERTAIN_PATTERNS:
            if pattern in text_clean:
                return True
        return False

    def _has_unknown(self, text: str) -> bool:
        """Check if text contains UNKNOWN pattern"""
        text_clean = self._clean_text(text)
        for pattern in self.UNKNOWN_PATTERNS:
            if pattern in text_clean:
                return True
        return False

    def _extract_severity(self, text: str) -> Optional[str]:
        """Extract severity modifier from text"""
        text_clean = self._clean_text(text)

        # Check for severity patterns in order of specificity (most specific first)
        # mild is most specific (has specific markers like "небольшой")
        # severe is least specific (more general markers)
        for severity in ['mild', 'moderate', 'severe']:
            patterns = self.SEVERITY_PATTERNS.get(severity, set())
            for pattern in patterns:
                if pattern in text_clean:
                    return severity

        return None

    def _clean_text(self, text: str) -> str:
        """Clean text for pattern matching"""
        # Remove extra whitespace
        text = ' '.join(text.split())
        # Convert to lowercase (already done by caller)
        return text


def self_test():
    """Test clinical language engine"""

    print("\n" + "="*80)
    print("AYRA CLINICAL LANGUAGE ENGINE — SELF TEST")
    print("="*80)

    engine = ClinicalLanguageEngine()

    # Test 1: INITIAL_DESCRIPTION
    print(f"\n[TEST 1] INITIAL_DESCRIPTION: Ground Glass Case")
    text1 = "Вижу локальный очаг матового стекла в средней доле правого легкого"
    print(f"Input: {text1}")

    result1 = engine.understand(text1, 'initial_description')

    print(f"\nResult:")
    print(f"  mode: {result1.mode}")
    print(f"  intent: {result1.intent}")
    print(f"  pattern: {result1.extracted_facts.get('pattern')}")
    print(f"  side: {result1.extracted_facts.get('side')}")
    print(f"  lobe: {result1.extracted_facts.get('lobe')}")
    print(f"  extent: {result1.extracted_facts.get('extent')}")

    test1_pass = (
        result1.extracted_facts.get('pattern') == 'ground_glass' and
        result1.extracted_facts.get('side') == 'right' and
        result1.extracted_facts.get('lobe') == 'middle' and
        result1.extracted_facts.get('extent') == 'focal'
    )

    status1 = '✓ PASS' if test1_pass else '✗ FAIL'
    print(f"\nTest 1: {status1}")

    # Test 2: QUESTION_ANSWER - Simple "No"
    print(f"\n[TEST 2] QUESTION_ANSWER: Simple No")
    question_context = {
        'question_id': 'ground_glass_has_consolidation',
        'target_key': 'associated_findings',
        'positive_value': 'consolidation',
        'negative_value': 'no_consolidation'
    }

    text2 = "Нет"
    print(f"Input: {text2}")
    print(f"Question context: {question_context['question_id']}")

    result2 = engine.understand(text2, 'question_answer', question_context)

    print(f"\nResult:")
    print(f"  intent: {result2.intent}")
    print(f"  negation: {result2.negation}")
    print(f"  associated_findings: {result2.extracted_facts.get('associated_findings')}")

    test2_pass = (
        result2.extracted_facts.get('associated_findings') == ['no_consolidation'] and
        result2.negation == True
    )

    status2 = '✓ PASS' if test2_pass else '✗ FAIL'
    print(f"\nTest 2: {status2}")

    # Test 3: QUESTION_ANSWER - Negation phrase
    print(f"\n[TEST 3] QUESTION_ANSWER: Negation Phrase")
    text3 = "Консолидации не вижу"
    print(f"Input: {text3}")

    result3 = engine.understand(text3, 'question_answer', question_context)

    print(f"\nResult:")
    print(f"  intent: {result3.intent}")
    print(f"  negation: {result3.negation}")
    print(f"  associated_findings: {result3.extracted_facts.get('associated_findings')}")

    test3_pass = (
        result3.extracted_facts.get('associated_findings') == ['no_consolidation'] and
        result3.negation == True
    )

    status3 = '✓ PASS' if test3_pass else '✗ FAIL'
    print(f"\nTest 3: {status3}")

    # Test 4: QUESTION_ANSWER - Yes with severity
    print(f"\n[TEST 4] QUESTION_ANSWER: Yes with Mild Severity")
    text4 = "Есть небольшой участок консолидации"
    print(f"Input: {text4}")

    result4 = engine.understand(text4, 'question_answer', question_context)

    print(f"\nResult:")
    print(f"  intent: {result4.intent}")
    print(f"  associated_findings: {result4.extracted_facts.get('associated_findings')}")
    print(f"  severity: {result4.extracted_facts.get('severity')}")

    test4_pass = (
        result4.extracted_facts.get('associated_findings') == ['consolidation'] and
        result4.extracted_facts.get('severity') == 'mild'
    )

    status4 = '✓ PASS' if test4_pass else '✗ FAIL'
    print(f"\nTest 4: {status4}")

    # Test 5: QUESTION_ANSWER - Uncertainty
    print(f"\n[TEST 5] QUESTION_ANSWER: Uncertainty")
    text5 = "Не уверен"
    print(f"Input: {text5}")

    result5 = engine.understand(text5, 'question_answer', question_context)

    print(f"\nResult:")
    print(f"  intent: {result5.intent}")
    print(f"  uncertainty: {result5.uncertainty}")

    test5_pass = result5.uncertainty == True

    status5 = '✓ PASS' if test5_pass else '✗ FAIL'
    print(f"\nTest 5: {status5}")

    # Test 6: QUESTION_ANSWER - Unknown
    print(f"\n[TEST 6] QUESTION_ANSWER: Unknown")
    text6 = "Не оценивается из-за артефактов"
    print(f"Input: {text6}")

    result6 = engine.understand(text6, 'question_answer', question_context)

    print(f"\nResult:")
    print(f"  intent: {result6.intent}")
    print(f"  unknown: {result6.unknown}")

    test6_pass = result6.unknown == True

    status6 = '✓ PASS' if test6_pass else '✗ FAIL'
    print(f"\nTest 6: {status6}")

    # Summary
    print("\n" + "="*80)
    all_pass = all([test1_pass, test2_pass, test3_pass, test4_pass, test5_pass, test6_pass])
    if all_pass:
        print("ALL TESTS: ✓ PASS")
    else:
        print("SOME TESTS: ✗ FAIL")
    print("="*80 + "\n")


if __name__ == "__main__":
    self_test()
