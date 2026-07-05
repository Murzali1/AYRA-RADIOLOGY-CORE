"""Hypothesis Engine V2 — Open diagnostic direction analysis

Philosophy: Don't guess diagnosis. Find what NEEDS to be seen next.

Instead of ranking hypotheses with probabilities,
identifies open diagnostic directions and the most valuable discriminating observation.

Core workflow:
Clinical Case → Clinical Facts → Open Directions → Critical Observation → Question
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from collections import Counter
from .diagnostic_directions import DiagnosticDirection, DiagnosticAnalysis, DIAGNOSTIC_DIRECTIONS_MAP
from .clinical_case import ClinicalCase


class HypothesisEngineV2:
    """Diagnostic direction analyzer

    Does NOT:
    - Assign probabilities
    - Rank diagnoses
    - Claim to know diagnosis

    DOES:
    - Identify open diagnostic directions
    - Find critical unresolved observations
    - Suggest most valuable missing fact
    - Explain why this observation matters
    """

    def __init__(self):
        """Initialize engine with diagnostic direction map"""
        self.directions_map = DIAGNOSTIC_DIRECTIONS_MAP

    def analyze(self, case_or_facts) -> DiagnosticAnalysis:
        """Analyze open diagnostic directions for given case

        Args:
            case_or_facts: Either ClinicalCase or dict of known facts

        Returns:
            DiagnosticAnalysis with open directions and critical observation
        """
        # Extract known facts
        if isinstance(case_or_facts, ClinicalCase):
            known_facts = case_or_facts.to_known_facts()
        else:
            known_facts = case_or_facts

        # Normalize facts
        facts = self._normalize_facts(known_facts)
        all_facts = self._extract_all_facts(facts)

        # Identify open directions
        open_directions = self._identify_open_directions(all_facts)

        # Find critical observation (Stage 1C: adaptive value-based selection)
        critical_obs = self._find_critical_observation(open_directions, all_facts)

        # Build rationale
        rationale = self._build_rationale(open_directions, critical_obs)

        # Build summary
        summary = self._build_summary(open_directions, critical_obs)

        return DiagnosticAnalysis(
            open_directions=open_directions,
            most_critical_observation=critical_obs,
            observation_rationale=rationale,
            reasoning_summary=summary
        )

    def _identify_open_directions(self, known_facts: set) -> List[DiagnosticDirection]:
        """Identify which diagnostic directions remain open

        A direction is OPEN if:
        - It has supporting facts present, OR
        - It has no conflicting facts present

        Args:
            known_facts: Set of all known clinical facts

        Returns:
            List of open DiagnosticDirection objects
        """
        open_directions = []

        for direction_id, rules in self.directions_map.items():
            # Check for conflicting facts
            conflicting = []
            for conflict_pattern in rules.get('conflicting_patterns', []):
                if conflict_pattern in known_facts:
                    conflicting.append(conflict_pattern)

            # If all facts are conflicting, direction is closed
            if len(conflicting) == len(rules.get('conflicting_patterns', [])):
                continue

            # Check for supporting facts
            supporting = []
            for support_pattern in rules.get('supporting_patterns', []):
                if support_pattern in known_facts:
                    supporting.append(support_pattern)

            # Direction is open if it has supporting facts OR no clear conflicts
            if supporting or not conflicting:
                # Identify unresolved observations
                unresolved = []
                for marker in rules.get('discrimination_markers', []):
                    if marker not in known_facts:
                        unresolved.append(marker)

                # Calculate discrimination value (higher = more ambiguous)
                discrimination_value = len(unresolved) / max(len(rules.get('discrimination_markers', [])), 1)

                direction = DiagnosticDirection(
                    direction_id=direction_id,
                    clinical_entities=rules.get('clinical_entities', []),
                    supporting_facts=supporting,
                    conflicting_facts=conflicting,
                    unresolved_observations=unresolved,
                    discrimination_value=discrimination_value,
                )

                open_directions.append(direction)

        # Sort by discrimination value (most ambiguous first)
        open_directions.sort(key=lambda d: -d.discrimination_value)

        return open_directions

    def _find_critical_observation(self, directions: List[DiagnosticDirection], known_facts: set = None) -> Optional[str]:
        """Find most valuable observation, excluding already-known facts

        STAGE 1C: Conservative adaptive selection

        Strategy:
        1. Count observation frequency across open directions
        2. EXCLUDE observations that are already known (or their negations)
        3. Return the most common observation among remaining candidates

        This preserves clinical validity while avoiding redundant questions.

        Args:
            directions: List of open DiagnosticDirection objects
            known_facts: Set of already-known clinical facts

        Returns:
            Most critical unresolved observation or None
        """
        if not directions:
            return None

        if known_facts is None:
            known_facts = set()

        # Negative pairs: if one is known, the other should not be asked
        NEGATIVE_PAIRS = {
            'consolidation': 'no_consolidation',
            'reticulation': 'no_reticulation',
            'honeycombing': 'no_honeycombing',
            'air_trapping': 'no_air_trapping',
            'tree_in_bud': 'no_tree_in_bud',
            'traction_bronchiectasis': 'no_traction_bronchiectasis',
            'pleural_effusion': 'no_pleural_effusion',
            'centrilobular_nodules': 'no_centrilobular_nodules',
            'air_bronchogram': 'no_air_bronchogram',
        }

        # Count observation frequency (only for unresolved, non-known observations)
        obs_counter = Counter()

        for direction in directions:
            for obs in direction.unresolved_observations:
                # Skip if already known (positive)
                if obs in known_facts:
                    continue

                # Skip if negative pair is known
                neg_pair = NEGATIVE_PAIRS.get(obs)
                if neg_pair and neg_pair in known_facts:
                    continue

                # Count this observation (it's a valid unresolved fact)
                obs_counter[obs] += 1

        if not obs_counter:
            return None

        # Return the most common observation among valid candidates
        most_common = obs_counter.most_common(1)[0][0]
        return most_common

    def _build_rationale(self, directions: List[DiagnosticDirection], observation: Optional[str]) -> Optional[str]:
        """Build clinical rationale for why observation is critical

        Args:
            directions: List of open directions
            observation: Critical observation to explain

        Returns:
            Rationale string or None
        """
        if not observation or not directions:
            return None

        # Find directions where this observation would discriminate
        relevant_directions = []
        for direction in directions:
            if observation in direction.unresolved_observations:
                relevant_directions.append(direction)

        if not relevant_directions:
            return None

        # Build rationale
        if len(relevant_directions) >= 2:
            entities = set()
            for direction in relevant_directions[:2]:  # Top 2
                entities.update(direction.clinical_entities)
            entities_str = ' vs '.join(entities)
            return f"Для разделения {entities_str} критично определить наличие {observation}."
        else:
            entities = ', '.join(relevant_directions[0].clinical_entities)
            return f"Для подтверждения {entities} необходимо увидеть {observation}."

    def _build_summary(self, directions: List[DiagnosticDirection], observation: Optional[str]) -> str:
        """Build human-readable reasoning summary

        Args:
            directions: List of open directions
            observation: Critical observation

        Returns:
            Summary string
        """
        if not directions:
            return "Недостаточно информации для анализа."

        if len(directions) == 1:
            entities = ', '.join(directions[0].clinical_entities)
            return f"Возможно: {entities}. Следующий шаг: {observation}."

        # Multiple directions
        top_entities = set()
        for direction in directions[:3]:
            top_entities.update(direction.clinical_entities)

        entities_str = ', '.join(list(top_entities)[:3])
        return f"Открытые направления: {entities_str}. Критическое наблюдение: {observation}."

    def _normalize_facts(self, facts: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize facts from various sources

        Args:
            facts: Dictionary of known facts

        Returns:
            Normalized facts dictionary
        """
        normalized = {}

        # Pattern
        if 'pattern' in facts:
            normalized['pattern'] = facts['pattern']
        elif 'patterns' in facts and facts['patterns']:
            normalized['patterns'] = facts['patterns']

        # Location facts
        if 'side' in facts:
            normalized['side'] = facts['side']
        if 'lobe' in facts:
            normalized['lobe'] = facts['lobe']
        if 'distribution' in facts:
            normalized['distribution'] = facts['distribution']

        # Extent
        if 'extent' in facts:
            normalized['extent'] = facts['extent']

        # Associated findings
        if 'associated_findings' in facts:
            af = facts['associated_findings']
            if isinstance(af, list):
                normalized['associated_findings'] = af
            else:
                normalized['associated_findings'] = [af]

        # Characteristics
        if 'characteristics' in facts:
            normalized['characteristics'] = facts['characteristics']

        return normalized

    def _extract_all_facts(self, facts: Dict[str, Any]) -> set:
        """Extract all facts from normalized dict

        Args:
            facts: Normalized facts dictionary

        Returns:
            Set of all fact names
        """
        all_facts = set()

        # Pattern
        if 'pattern' in facts:
            all_facts.add(facts['pattern'])

        # Multiple patterns
        if 'patterns' in facts:
            for pattern in facts['patterns']:
                all_facts.add(pattern)

        # Side/laterality
        if 'side' in facts:
            side = facts['side']
            all_facts.add(side)
            if side == 'bilateral':
                all_facts.add('bilateral')
            elif side in ['right', 'left']:
                all_facts.add('unilateral')

        # Lobe
        if 'lobe' in facts:
            lobe = facts['lobe']
            all_facts.add(lobe)
            if lobe in ['upper', 'middle']:
                all_facts.add('upper_lobe')

        # Distribution
        if 'distribution' in facts:
            all_facts.add(facts['distribution'])

        # Extent
        if 'extent' in facts:
            all_facts.add(facts['extent'])

        # Associated findings
        if 'associated_findings' in facts:
            for finding in facts['associated_findings']:
                if finding and not finding.startswith('no_'):
                    all_facts.add(finding)

        # Characteristics
        if 'characteristics' in facts:
            for key in facts['characteristics'].keys():
                all_facts.add(key)

        return all_facts


def self_test():
    """Test hypothesis engine V2"""

    print("\n" + "="*80)
    print("AYRA HYPOTHESIS ENGINE V2 — SELF TEST")
    print("="*80)

    engine = HypothesisEngineV2()

    # Test 1: Ground glass case
    print(f"\n[TEST 1] Ground Glass Case")
    facts1 = {
        'pattern': 'ground_glass',
        'side': 'bilateral',
        'lobe': 'lower',
        'extent': 'multifocal',
        'associated_findings': ['no_honeycombing']
    }

    print(f"Facts: {facts1}")
    result1 = engine.analyze(facts1)

    print(f"\nOpen Directions ({len(result1.open_directions)}):")
    for direction in result1.open_directions:
        print(f"  - {direction.direction_id}")
        print(f"    Entities: {', '.join(direction.clinical_entities)}")
        print(f"    Unresolved: {', '.join(direction.unresolved_observations[:2])}")

    print(f"\nCritical Observation: {result1.most_critical_observation}")
    print(f"Rationale: {result1.observation_rationale}")

    test1_pass = (
        len(result1.open_directions) > 0 and
        result1.most_critical_observation is not None
    )

    status1 = '✓ PASS' if test1_pass else '✗ FAIL'
    print(f"\nTest 1: {status1}")

    # Test 2: Reticulation + traction bronchiectasis
    print(f"\n[TEST 2] Reticulation + Traction Bronchiectasis")
    facts2 = {
        'pattern': 'reticulation',
        'side': 'bilateral',
        'lobe': 'lower',
        'distribution': 'subpleural',
        'associated_findings': ['traction_bronchiectasis']
    }

    print(f"Facts: {facts2}")
    result2 = engine.analyze(facts2)

    print(f"\nOpen Directions ({len(result2.open_directions)}):")
    for direction in result2.open_directions[:2]:
        print(f"  - {direction.direction_id}: {', '.join(direction.clinical_entities)}")

    print(f"\nCritical Observation: {result2.most_critical_observation}")

    # UIP direction should be highly open (needs honeycombing to resolve)
    uip_direction = next((d for d in result2.open_directions if 'uip' in d.clinical_entities), None)
    test2_pass = (
        uip_direction is not None and
        'honeycombing' in uip_direction.unresolved_observations and
        result2.most_critical_observation == 'honeycombing'
    )

    status2 = '✓ PASS' if test2_pass else '✗ FAIL'
    print(f"\nTest 2: {status2}")

    # Test 3: Tree-in-bud + consolidation
    print(f"\n[TEST 3] Tree-in-bud + Consolidation")
    facts3 = {
        'pattern': 'tree_in_bud',
        'side': 'right',
        'associated_findings': ['consolidation']
    }

    print(f"Facts: {facts3}")
    result3 = engine.analyze(facts3)

    print(f"\nOpen Directions: {len(result3.open_directions)}")
    print(f"Critical Observation: {result3.most_critical_observation}")
    print(f"Rationale: {result3.observation_rationale}")

    test3_pass = (
        len(result3.open_directions) > 0 and
        result3.most_critical_observation is not None
    )

    status3 = '✓ PASS' if test3_pass else '✗ FAIL'
    print(f"\nTest 3: {status3}")

    # Summary
    print("\n" + "="*80)
    all_pass = all([test1_pass, test2_pass, test3_pass])
    if all_pass:
        print("ALL TESTS: ✓ PASS")
    else:
        print("SOME TESTS: ✗ FAIL")
    print("="*80 + "\n")


if __name__ == "__main__":
    self_test()
