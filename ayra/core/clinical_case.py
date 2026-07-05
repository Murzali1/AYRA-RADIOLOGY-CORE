"""Clinical Case — Multi-finding case model

Represents a clinical case as collection of radiological findings.
Backward compatible with StructuredFinding and KnowledgeState.
Pure data model — no diagnostics.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
from .free_text_parser import StructuredFinding


@dataclass
class Finding:
    """Single radiological finding within a case

    Attributes:
        finding_id: Unique identifier for this finding
        pattern: Pattern type (e.g., ground_glass, reticulation, honeycombing)
        side: Laterality (right, left, bilateral)
        lobe: Lobe location (upper, middle, lower)
        segment: Segment if specified
        extent: Extent (focal, multifocal, extensive)
        distribution: Distribution type (subpleural, central, basal, etc.)
        associated_findings: List of associated secondary findings
        characteristics: Additional characteristics (severity, etc.)
        confidence: Confidence scores for each extracted fact
        source_text: Original text this finding came from
        source: Source of finding (initial_description, answer, correction, etc.)
    """
    finding_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    pattern: Optional[str] = None
    side: Optional[str] = None
    lobe: Optional[str] = None
    segment: Optional[str] = None
    extent: Optional[str] = None
    distribution: Optional[str] = None
    associated_findings: List[str] = field(default_factory=list)
    characteristics: Dict[str, Any] = field(default_factory=dict)
    confidence: Dict[str, float] = field(default_factory=dict)
    source_text: Optional[str] = None
    source: str = 'unknown'

    def to_dict(self) -> Dict[str, Any]:
        """Convert finding to dictionary"""
        return {
            'finding_id': self.finding_id,
            'pattern': self.pattern,
            'side': self.side,
            'lobe': self.lobe,
            'segment': self.segment,
            'extent': self.extent,
            'distribution': self.distribution,
            'associated_findings': self.associated_findings,
            'characteristics': self.characteristics,
            'confidence': self.confidence,
            'source_text': self.source_text,
            'source': self.source,
        }


@dataclass
class ClinicalCase:
    """Clinical case representing multiple radiological findings

    Attributes:
        case_id: Unique identifier for this case
        findings: List of findings in this case
        global_facts: Global facts that apply to entire case
        history: Audit trail of changes
        created_at: Timestamp of case creation
        updated_at: Timestamp of last update
    """
    case_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    findings: List[Finding] = field(default_factory=list)
    global_facts: Dict[str, Any] = field(default_factory=dict)
    history: List[Dict[str, Any]] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def add_finding(self, finding: Finding) -> None:
        """Add a new finding to the case

        Args:
            finding: Finding to add
        """
        self.findings.append(finding)
        self.updated_at = datetime.now().isoformat()
        self._log_change('add_finding', {'finding_id': finding.finding_id})

    def merge_finding(self, finding: Finding) -> None:
        """Merge finding with existing findings in case

        For now, just adds the finding (no merging logic yet).
        Can be enhanced later with intelligent merging.

        Args:
            finding: Finding to merge
        """
        self.add_finding(finding)

    @classmethod
    def from_structured_finding(cls, structured_finding: StructuredFinding) -> 'ClinicalCase':
        """Create ClinicalCase from legacy StructuredFinding

        Converts old StructuredFinding model to new Finding model.

        Args:
            structured_finding: StructuredFinding from FreeTextParser

        Returns:
            ClinicalCase with one Finding
        """
        case = cls()

        # Create Finding from StructuredFinding
        finding = Finding(
            pattern=structured_finding.pattern,
            side=structured_finding.side,
            lobe=structured_finding.lobe,
            segment=structured_finding.segment,
            extent=structured_finding.extent,
            distribution=structured_finding.distribution,
            associated_findings=structured_finding.associated_findings or [],
            source='initial_description'
        )

        # Set confidence scores
        if structured_finding.pattern:
            finding.confidence['pattern'] = 1.0
        if structured_finding.side:
            finding.confidence['side'] = 1.0
        if structured_finding.lobe:
            finding.confidence['lobe'] = 1.0
        if structured_finding.segment:
            finding.confidence['segment'] = 1.0
        if structured_finding.extent:
            finding.confidence['extent'] = 1.0
        if structured_finding.distribution:
            finding.confidence['distribution'] = 1.0
        if structured_finding.associated_findings:
            finding.confidence['associated_findings'] = 1.0

        case.add_finding(finding)
        return case

    def to_known_facts(self) -> Dict[str, Any]:
        """Convert case to known facts dict (compatible with KnowledgeState)

        For single finding: returns pattern, side, lobe, extent, distribution, associated_findings
        For multiple findings: returns patterns list, findings_count, and main finding info

        Returns:
            Dict compatible with KnowledgeState.known_facts
        """
        known_facts = {}

        if not self.findings:
            return known_facts

        # If only one finding, return it in legacy format
        if len(self.findings) == 1:
            finding = self.findings[0]
            if finding.pattern:
                known_facts['pattern'] = finding.pattern
            if finding.side:
                known_facts['side'] = finding.side
            if finding.lobe:
                known_facts['lobe'] = finding.lobe
            if finding.segment:
                known_facts['segment'] = finding.segment
            if finding.extent:
                known_facts['extent'] = finding.extent
            if finding.distribution:
                known_facts['distribution'] = finding.distribution
            if finding.associated_findings:
                known_facts['associated_findings'] = finding.associated_findings
            if finding.characteristics:
                known_facts.update(finding.characteristics)
            return known_facts

        # If multiple findings, return summary + first finding for compatibility
        patterns = []
        all_associated = []

        for i, finding in enumerate(self.findings):
            if finding.pattern:
                patterns.append(finding.pattern)
            if finding.associated_findings:
                all_associated.extend(finding.associated_findings)

            # Add first/main finding in legacy format for compatibility
            if i == 0:
                if finding.pattern:
                    known_facts['pattern'] = finding.pattern
                if finding.side:
                    known_facts['side'] = finding.side
                if finding.lobe:
                    known_facts['lobe'] = finding.lobe
                if finding.extent:
                    known_facts['extent'] = finding.extent
                if finding.distribution:
                    known_facts['distribution'] = finding.distribution

        # Add multi-finding summary
        if patterns:
            known_facts['patterns'] = patterns
        if len(self.findings) > 1:
            known_facts['findings_count'] = len(self.findings)
        if all_associated:
            known_facts['associated_findings'] = list(set(all_associated))

        return known_facts

    def to_dict(self) -> Dict[str, Any]:
        """Convert case to dictionary

        Returns:
            Dictionary representation of entire case
        """
        return {
            'case_id': self.case_id,
            'findings': [f.to_dict() for f in self.findings],
            'global_facts': self.global_facts,
            'history': self.history,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
        }

    def _log_change(self, action: str, details: Dict[str, Any]) -> None:
        """Log a change to history

        Args:
            action: Type of change
            details: Details of change
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'action': action,
            **details
        }
        self.history.append(log_entry)


def self_test():
    """Test clinical case model"""

    from .free_text_parser import FreeTextParser

    print("\n" + "="*80)
    print("AYRA CLINICAL CASE — SELF TEST")
    print("="*80)

    parser = FreeTextParser()

    # Test 1: Create case from single finding
    print(f"\n[TEST 1] CREATE CASE FROM STRUCTURED FINDING")
    text1 = "Вижу локальный очаг матового стекла в средней доле правого легкого"
    print(f"Input: {text1}")

    finding1 = parser.parse(text1)
    case = ClinicalCase.from_structured_finding(finding1)

    print(f"\nResult:")
    print(f"  case_id: {case.case_id}")
    print(f"  findings_count: {len(case.findings)}")
    print(f"  first finding pattern: {case.findings[0].pattern}")
    print(f"  first finding side: {case.findings[0].side}")
    print(f"  first finding lobe: {case.findings[0].lobe}")

    known_facts1 = case.to_known_facts()
    print(f"\nKnown facts:")
    print(f"  pattern: {known_facts1.get('pattern')}")
    print(f"  side: {known_facts1.get('side')}")
    print(f"  lobe: {known_facts1.get('lobe')}")
    print(f"  extent: {known_facts1.get('extent')}")

    test1_pass = (
        len(case.findings) == 1 and
        case.findings[0].pattern == 'ground_glass' and
        known_facts1.get('pattern') == 'ground_glass'
    )

    status1 = '✓ PASS' if test1_pass else '✗ FAIL'
    print(f"\nTest 1: {status1}")

    # Test 2: Add second finding
    print(f"\n[TEST 2] ADD SECOND FINDING")
    print(f"Creating second finding: reticulation")

    finding2 = Finding(
        pattern='reticulation',
        side='bilateral',
        lobe='lower',
        associated_findings=['traction_bronchiectasis'],
        source='answer'
    )

    case.add_finding(finding2)

    print(f"\nResult:")
    print(f"  findings_count: {len(case.findings)}")
    print(f"  first finding pattern: {case.findings[0].pattern}")
    print(f"  second finding pattern: {case.findings[1].pattern}")

    test2_pass = len(case.findings) == 2 and case.findings[1].pattern == 'reticulation'

    status2 = '✓ PASS' if test2_pass else '✗ FAIL'
    print(f"\nTest 2: {status2}")

    # Test 3: Check multi-finding known facts
    print(f"\n[TEST 3] MULTI-FINDING KNOWN FACTS")

    known_facts2 = case.to_known_facts()

    print(f"\nKnown facts:")
    print(f"  patterns: {known_facts2.get('patterns')}")
    print(f"  findings_count: {known_facts2.get('findings_count')}")
    print(f"  associated_findings: {known_facts2.get('associated_findings')}")
    print(f"  pattern (first): {known_facts2.get('pattern')}")
    print(f"  side (first): {known_facts2.get('side')}")

    test3_pass = (
        known_facts2.get('findings_count') == 2 and
        'ground_glass' in known_facts2.get('patterns', []) and
        'reticulation' in known_facts2.get('patterns', []) and
        'traction_bronchiectasis' in known_facts2.get('associated_findings', [])
    )

    status3 = '✓ PASS' if test3_pass else '✗ FAIL'
    print(f"\nTest 3: {status3}")

    # Test 4: Check case dict serialization
    print(f"\n[TEST 4] CASE SERIALIZATION")

    case_dict = case.to_dict()

    print(f"\nResult:")
    print(f"  case_id: {case_dict['case_id']}")
    print(f"  findings count: {len(case_dict['findings'])}")
    print(f"  history entries: {len(case_dict['history'])}")

    test4_pass = (
        case_dict['case_id'] == case.case_id and
        len(case_dict['findings']) == 2 and
        len(case_dict['history']) > 0
    )

    status4 = '✓ PASS' if test4_pass else '✗ FAIL'
    print(f"\nTest 4: {status4}")

    # Summary
    print("\n" + "="*80)
    all_pass = all([test1_pass, test2_pass, test3_pass, test4_pass])
    if all_pass:
        print("ALL TESTS: ✓ PASS")
    else:
        print("SOME TESTS: ✗ FAIL")
    print("="*80 + "\n")


if __name__ == "__main__":
    self_test()
