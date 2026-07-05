"""Diagnostic Bridge — Convert dialogue state to diagnostic engine format

Bridges ConversationEngine output (ClinicalKnowledgeState) to diagnose() input.
Pure data transformation without triggering diagnostics directly.
"""

from typing import Dict, Any, Optional, List
from .knowledge_state import ClinicalKnowledgeState
from .ayra_core import diagnose, DiagnosticResponse


class DiagnosticBridge:
    """Convert ClinicalKnowledgeState to diagnose() payload format

    Maps dialogue engine output to clinical diagnostic engine input.
    Pure transformation layer — no clinical logic.
    """

    # Laterality mapping: side → laterality
    LATERALITY_MAP = {
        'right': 'right',
        'left': 'left',
        'bilateral': 'bilateral',
    }

    # Distribution mapping: lobe → distribution
    DISTRIBUTION_MAP = {
        'upper': 'upper',
        'middle': 'middle',
        'lower': 'lower',
    }

    # Axial distribution mapping: distribution → axial_distribution
    AXIAL_DISTRIBUTION_MAP = {
        'subpleural': 'subpleural',
        'central': 'central',
        'peripheral': 'peripheral',
        'peribronchovascular': 'peribronchovascular',
        'centrilobular': 'centrilobular',
        'basal': 'lower',
        'apical': 'upper',
    }

    # Associated findings mapping
    ASSOCIATED_FINDINGS_MAP = {
        'consolidation': ('has_consolidation', True),
        'no_consolidation': ('has_consolidation', False),
        'traction_bronchiectasis': ('traction_bronchiectasis', True),
        'no_traction_bronchiectasis': ('traction_bronchiectasis', False),
        'air_bronchogram': ('air_bronchogram', True),
        'no_air_bronchogram': ('air_bronchogram', False),
        'fibrosis': ('fibrosis', True),
        'no_fibrosis': ('fibrosis', False),
    }

    def __init__(self):
        """Initialize diagnostic bridge"""
        pass

    def build_diagnose_payload(self, state: ClinicalKnowledgeState) -> Dict[str, Any]:
        """Convert ClinicalKnowledgeState to diagnose() payload

        Args:
            state: ClinicalKnowledgeState from conversation engine

        Returns:
            Dict with pattern, location_context, and characteristics
        """
        if not state or not state.known_facts:
            return {
                'pattern': None,
                'location_context': {},
                'characteristics': {},
            }

        # Extract pattern (required)
        pattern = state.known_facts.get('pattern')
        if not pattern:
            return {
                'pattern': None,
                'location_context': {},
                'characteristics': {},
            }

        # Build location_context
        location_context = self._build_location_context(state.known_facts)

        # Build characteristics
        characteristics = self._build_characteristics(state.known_facts)

        return {
            'pattern': pattern,
            'location_context': location_context,
            'characteristics': characteristics,
        }

    def _build_location_context(self, known_facts: Dict[str, Any]) -> Dict[str, Any]:
        """Build location_context from known facts

        Args:
            known_facts: Facts from ClinicalKnowledgeState

        Returns:
            Location context dict
        """
        location_context = {}

        # Laterality: side → laterality
        side = known_facts.get('side')
        if side and side in self.LATERALITY_MAP:
            location_context['laterality'] = self.LATERALITY_MAP[side]

        # Distribution: lobe → distribution
        lobe = known_facts.get('lobe')
        if lobe and lobe in self.DISTRIBUTION_MAP:
            location_context['distribution'] = self.DISTRIBUTION_MAP[lobe]

        # Extent: direct pass-through
        extent = known_facts.get('extent')
        if extent:
            location_context['extent'] = extent

        # Axial distribution: distribution → axial_distribution
        distribution = known_facts.get('distribution')
        if distribution and distribution in self.AXIAL_DISTRIBUTION_MAP:
            location_context['axial_distribution'] = self.AXIAL_DISTRIBUTION_MAP[distribution]

        return location_context

    def _build_characteristics(self, known_facts: Dict[str, Any]) -> Dict[str, Any]:
        """Build characteristics from known facts

        Args:
            known_facts: Facts from ClinicalKnowledgeState

        Returns:
            Characteristics dict
        """
        characteristics = {}

        # Get associated_findings list
        associated_findings = known_facts.get('associated_findings', [])
        if not isinstance(associated_findings, list):
            associated_findings = [associated_findings]

        # Map each finding to characteristic
        for finding in associated_findings:
            if finding in self.ASSOCIATED_FINDINGS_MAP:
                char_key, char_value = self.ASSOCIATED_FINDINGS_MAP[finding]
                characteristics[char_key] = char_value

        return characteristics

    def diagnose_from_state(self, state: ClinicalKnowledgeState) -> DiagnosticResponse:
        """Perform diagnosis from ClinicalKnowledgeState

        Args:
            state: ClinicalKnowledgeState from conversation engine

        Returns:
            DiagnosticResponse from diagnostic engine
        """
        # Build payload
        payload = self.build_diagnose_payload(state)

        # Call diagnostic engine
        response = diagnose(
            pattern=payload['pattern'],
            location_context=payload['location_context'],
            characteristics=payload['characteristics'],
        )

        return response


def self_test():
    """Test diagnostic bridge with conversation engine"""

    from .conversation_engine import ConversationEngine

    print("\n" + "="*80)
    print("AYRA DIAGNOSTIC BRIDGE — SELF TEST")
    print("="*80)

    bridge = DiagnosticBridge()
    engine = ConversationEngine()

    # Test 1: Start conversation with ground glass
    print(f"\n[TEST 1] START: Ground Glass Case")
    text1 = "Вижу локальный очаг матового стекла в средней доле правого легкого"
    print(f"Input: {text1}")

    result1 = engine.start(text1)
    print(f"\nConversation state:")
    print(f"  pattern: {result1['known_facts'].get('pattern')}")
    print(f"  side: {result1['known_facts'].get('side')}")
    print(f"  lobe: {result1['known_facts'].get('lobe')}")
    print(f"  extent: {result1['known_facts'].get('extent')}")

    # Test 2: Answer consolidation question
    print(f"\n[TEST 2] ANSWER: No Consolidation")
    result2 = engine.answer(
        question_id='ground_glass_has_consolidation',
        key='associated_findings',
        value=['no_consolidation']
    )

    print(f"State after answer:")
    print(f"  associated_findings: {result2['known_facts'].get('associated_findings')}")

    # Test 3: Build payload
    print(f"\n[TEST 3] BUILD PAYLOAD")
    state = engine.get_state()

    payload = bridge.build_diagnose_payload(state)
    print(f"\nGenerated payload:")
    print(f"  pattern: {payload['pattern']}")
    print(f"  location_context: {payload['location_context']}")
    print(f"  characteristics: {payload['characteristics']}")

    # Verify payload
    test3_pass = (
        payload['pattern'] == 'ground_glass' and
        payload['location_context'].get('laterality') == 'right' and
        payload['location_context'].get('distribution') == 'middle' and
        payload['location_context'].get('extent') == 'focal' and
        payload['characteristics'].get('has_consolidation') == False
    )

    status3 = '✓ PASS' if test3_pass else '✗ FAIL'
    print(f"\nPayload validation: {status3}")

    # Test 4: Call diagnose_from_state
    print(f"\n[TEST 4] DIAGNOSE_FROM_STATE")
    try:
        response = bridge.diagnose_from_state(state)

        print(f"\nDiagnostic response:")
        print(f"  status: {response.status}")
        print(f"  syndromes: {response.syndrome_detected}")
        print(f"  differentials: {len(response.differential)} diagnoses")

        test4_pass = response.status == 'ok'
        status4 = '✓ PASS' if test4_pass else '✗ FAIL'
        print(f"\nDiagnose call: {status4}")

    except Exception as e:
        print(f"\n  Error: {str(e)}")
        test4_pass = False
        status4 = f'✗ FAIL: {str(e)}'
        print(f"\nDiagnose call: {status4}")

    # Summary
    print("\n" + "="*80)
    all_pass = all([test3_pass, test4_pass])
    if all_pass:
        print("ALL TESTS: ✓ PASS")
    else:
        print("SOME TESTS: ✗ FAIL")
    print("="*80 + "\n")


if __name__ == "__main__":
    self_test()
