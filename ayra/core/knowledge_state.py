"""Clinical Knowledge State — Track current case understanding

Maintains patient/case state without triggering diagnostics.
Records what is known, unknown, asked, answered, and confidence levels.
"""

from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, List, Any, Set
from datetime import datetime
from .free_text_parser import StructuredFinding


@dataclass
class ClinicalKnowledgeState:
    """State of current clinical case knowledge

    Tracks findings, questions, answers, and confidence levels.
    This is a memory structure, not a diagnostic engine.
    """

    # Core finding
    finding: Optional[StructuredFinding] = None

    # Known clinical facts (key → value)
    known_facts: Dict[str, Any] = field(default_factory=dict)

    # Unknown facts that are needed (list of keys)
    unknown_facts: List[str] = field(default_factory=list)

    # Questions that have been asked (list of question IDs)
    asked_questions: List[str] = field(default_factory=list)

    # Answers received (question_id → {key: value})
    answers: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    # Confidence levels for known facts (key → confidence score 0.0-1.0)
    confidence: Dict[str, float] = field(default_factory=dict)

    # Raw history of updates (for audit trail)
    raw_history: List[Dict[str, Any]] = field(default_factory=list)

    # Metadata
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    @classmethod
    def from_finding(cls, finding: StructuredFinding) -> 'ClinicalKnowledgeState':
        """Create knowledge state from parsed finding

        All non-None fields from finding are converted to known_facts.

        Args:
            finding: StructuredFinding from free text parser

        Returns:
            ClinicalKnowledgeState with finding and initial known_facts
        """
        state = cls(finding=finding)

        # Extract known facts from finding
        # Only non-None values are considered known
        if finding.pattern:
            state.known_facts['pattern'] = finding.pattern
            state.confidence['pattern'] = 1.0

        if finding.side:
            state.known_facts['side'] = finding.side
            state.confidence['side'] = 1.0

        if finding.lobe:
            state.known_facts['lobe'] = finding.lobe
            state.confidence['lobe'] = 1.0

        if finding.segment:
            state.known_facts['segment'] = finding.segment
            state.confidence['segment'] = 1.0

        if finding.extent:
            state.known_facts['extent'] = finding.extent
            state.confidence['extent'] = 1.0

        if finding.distribution:
            state.known_facts['distribution'] = finding.distribution
            state.confidence['distribution'] = 1.0

        if finding.associated_findings:
            state.known_facts['associated_findings'] = finding.associated_findings
            state.confidence['associated_findings'] = 1.0

        # Log initial state
        state._log_update(
            action='create_from_finding',
            known_facts=state.known_facts.copy()
        )

        return state

    def update_fact(
        self,
        key: str,
        value: Any,
        source: str = 'user',
        confidence: float = 1.0
    ) -> None:
        """Update a known fact

        Args:
            key: Fact identifier (e.g., 'pattern', 'side', 'distribution')
            value: Fact value
            source: Source of update ('user', 'parser', 'inference', etc.)
            confidence: Confidence level 0.0-1.0
        """
        self.known_facts[key] = value
        self.confidence[key] = confidence
        self.updated_at = datetime.now().isoformat()

        # Remove from unknown if it was there
        if key in self.unknown_facts:
            self.unknown_facts.remove(key)

        self._log_update(
            action='update_fact',
            key=key,
            value=value,
            source=source,
            confidence=confidence
        )

    def mark_question_asked(self, question_id: str) -> None:
        """Record that a question has been asked

        Args:
            question_id: Identifier of the question asked
        """
        if question_id not in self.asked_questions:
            self.asked_questions.append(question_id)

        self._log_update(
            action='mark_question_asked',
            question_id=question_id
        )

    def add_answer(self, question_id: str, key: str, value: Any) -> None:
        """Record an answer to a question

        Updates both answers and known_facts.

        Args:
            question_id: ID of the question being answered
            key: Fact key being answered (e.g., 'associated_findings')
            value: Answer value
        """
        # Store answer in answers dict
        if question_id not in self.answers:
            self.answers[question_id] = {}

        self.answers[question_id][key] = value

        # Also update known_facts
        self.update_fact(
            key=key,
            value=value,
            source=f'answer_to_{question_id}',
            confidence=0.9  # Answers are high confidence but not absolute
        )

        self._log_update(
            action='add_answer',
            question_id=question_id,
            key=key,
            value=value
        )

    def is_known(self, key: str) -> bool:
        """Check if a fact is known

        Args:
            key: Fact identifier

        Returns:
            True if fact is in known_facts, False otherwise
        """
        return key in self.known_facts

    def get_missing(self, required_keys: List[str]) -> List[str]:
        """Get list of required keys that are missing

        Args:
            required_keys: List of required fact keys

        Returns:
            List of keys that are not in known_facts
        """
        missing = []
        for key in required_keys:
            if key not in self.known_facts:
                if key not in self.unknown_facts:
                    self.unknown_facts.append(key)
                missing.append(key)

        return missing

    def to_dict(self) -> Dict[str, Any]:
        """Convert state to dictionary

        Returns:
            Dictionary representation for serialization
        """
        return {
            'finding': self.finding.to_dict() if self.finding else None,
            'known_facts': self.known_facts.copy(),
            'unknown_facts': self.unknown_facts.copy(),
            'asked_questions': self.asked_questions.copy(),
            'answers': self.answers.copy(),
            'confidence': self.confidence.copy(),
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'raw_history_count': len(self.raw_history),
        }

    def _log_update(self, **kwargs) -> None:
        """Log an update to raw history for audit trail

        Args:
            **kwargs: Update details
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            **kwargs
        }
        self.raw_history.append(log_entry)


def self_test():
    """Test knowledge state with free text parser integration"""

    # Import parser for this test
    from .free_text_parser import FreeTextParser

    print("\n" + "="*80)
    print("AYRA CLINICAL KNOWLEDGE STATE — SELF TEST")
    print("="*80)

    # Step 1: Parse free text
    parser = FreeTextParser()
    text = "Вижу локальный очаг матового стекла в средней доле правого легкого"

    print(f"\n[STEP 1] Parse free text")
    print(f"Input: {text}")

    finding = parser.parse(text)
    print(f"\nParsed finding:")
    print(f"  pattern: {finding.pattern}")
    print(f"  side: {finding.side}")
    print(f"  lobe: {finding.lobe}")
    print(f"  extent: {finding.extent}")
    print(f"  distribution: {finding.distribution}")
    print(f"  associated_findings: {finding.associated_findings}")

    # Step 2: Create knowledge state
    print(f"\n[STEP 2] Create knowledge state from finding")
    state = ClinicalKnowledgeState.from_finding(finding)

    # Step 3: Verify known facts
    print(f"\n[STEP 3] Verify known_facts")
    print(f"  known_facts: {state.known_facts}")

    checks = [
        ('pattern', 'ground_glass'),
        ('side', 'right'),
        ('lobe', 'middle'),
        ('extent', 'focal'),
    ]

    all_pass = True
    for key, expected in checks:
        actual = state.known_facts.get(key)
        match = actual == expected
        status = '✓' if match else '✗'
        print(f"  {key}: {actual} {status} (expected: {expected})")
        if not match:
            all_pass = False

    # Step 4: Verify distribution is NOT known
    print(f"\n[STEP 4] Verify distribution is NOT in known_facts")
    has_distribution = state.is_known('distribution')
    status = '✓' if not has_distribution else '✗'
    print(f"  distribution known: {has_distribution} {status} (expected: False)")
    if has_distribution:
        all_pass = False

    # Step 5: Add answer to question
    print(f"\n[STEP 5] Add answer to question")
    print(f"  question_id: 'has_consolidation'")
    print(f"  key: 'associated_findings'")
    print(f"  value: ['consolidation']")

    state.add_answer(
        question_id='has_consolidation',
        key='associated_findings',
        value=['consolidation']
    )

    # Step 6: Verify associated_findings updated
    print(f"\n[STEP 6] Verify associated_findings updated")
    associated_findings = state.known_facts.get('associated_findings')
    print(f"  associated_findings: {associated_findings}")

    expected_associated = ['consolidation']
    match = associated_findings == expected_associated
    status = '✓' if match else '✗'
    print(f"  matches expected: {match} {status}")
    if not match:
        all_pass = False

    # Verify in answers
    print(f"\n[STEP 7] Verify answer recorded")
    print(f"  answers: {state.answers}")
    has_answer = 'has_consolidation' in state.answers
    status = '✓' if has_answer else '✗'
    print(f"  'has_consolidation' in answers: {has_answer} {status}")
    if not has_answer:
        all_pass = False

    # Verify confidence
    print(f"\n[STEP 8] Verify confidence levels")
    print(f"  confidence: {state.confidence}")

    # Verify history
    print(f"\n[STEP 9] Verify audit history")
    print(f"  raw_history entries: {len(state.raw_history)}")
    print(f"  history:")
    for i, entry in enumerate(state.raw_history, 1):
        action = entry.get('action', 'unknown')
        print(f"    {i}. {action}")

    # Verify missing facts
    print(f"\n[STEP 10] Check missing facts")
    required = ['pattern', 'side', 'lobe', 'extent', 'distribution', 'consolidation']
    missing = state.get_missing(required)
    print(f"  required: {required}")
    print(f"  missing: {missing}")

    expected_missing = ['distribution', 'consolidation']
    match = set(missing) == set(expected_missing)
    status = '✓' if match else '✗'
    print(f"  matches expected: {match} {status}")
    if not match:
        all_pass = False

    # Final verdict
    print("\n" + "="*80)
    if all_pass:
        print("ALL CHECKS: ✓ PASS")
    else:
        print("SOME CHECKS: ✗ FAIL")
    print("="*80 + "\n")


if __name__ == "__main__":
    self_test()
