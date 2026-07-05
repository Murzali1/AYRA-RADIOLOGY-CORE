"""Clinical Constraints for Ground Glass Scenario Generation

Defines rules for clinically plausible scenarios to avoid impossible or contradictory combinations.
"""

from typing import List, Dict, Any, Tuple


class ClinicalConstraints:
    """Validates scenario combinations against clinical rules"""

    # Base options
    LATERALITIES = ['right', 'left', 'bilateral']
    LOBES = ['upper', 'middle', 'lower']
    EXTENTS = ['focal', 'multifocal', 'diffuse']
    DISTRIBUTIONS = ['subpleural', 'peripheral', 'central', 'peribronchovascular', 'basal', 'apical']

    # Associated findings (pairs of yes/no)
    FINDING_PAIRS = [
        ('consolidation', 'no_consolidation'),
        ('reticulation', 'no_reticulation'),
        ('traction_bronchiectasis', 'no_traction_bronchiectasis'),
        ('air_trapping', 'no_air_trapping'),
        ('centrilobular_nodules', 'no_centrilobular_nodules'),
        ('tree_in_bud', 'no_tree_in_bud'),
        ('air_bronchogram', 'no_air_bronchogram'),
        ('pleural_effusion', 'no_pleural_effusion'),
        ('honeycombing', 'no_honeycombing'),
    ]

    @staticmethod
    def validate_scenario(scenario: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate if scenario meets clinical constraints

        Returns:
            (is_valid, reason)
        """
        findings = scenario.get('associated_findings', [])

        # Rule 1: No contradictory pairs
        contradiction = ClinicalConstraints._check_contradictory_pairs(findings)
        if contradiction:
            return False, f"Contradictory pair: {contradiction}"

        # Rule 2: Not too many associated findings (max 4)
        if len(findings) > 4:
            return False, f"Too many associated findings ({len(findings)} > 4)"

        # Rule 3: honeycombing should have reticulation or traction
        if 'honeycombing' in findings:
            if 'reticulation' not in findings and 'traction_bronchiectasis' not in findings:
                return False, "honeycombing without reticulation or traction_bronchiectasis"

        # Rule 4: traction_bronchiectasis should have reticulation or honeycombing
        if 'traction_bronchiectasis' in findings:
            if 'reticulation' not in findings and 'honeycombing' not in findings:
                return False, "traction_bronchiectasis without reticulation or honeycombing"

        # Rule 5: air_bronchogram should have consolidation
        if 'air_bronchogram' in findings:
            if 'consolidation' not in findings:
                return False, "air_bronchogram without consolidation"

        # Rule 6: tree_in_bud shouldn't mix with honeycombing on Stage 1
        if 'tree_in_bud' in findings and 'honeycombing' in findings:
            return False, "tree_in_bud mixed with honeycombing (suggests different diagnoses)"

        # Rule 7: air_trapping should allow bilateral/multifocal
        if 'air_trapping' in findings:
            extent = scenario.get('extent')
            if extent == 'focal':
                return False, "air_trapping with focal extent (uncommon)"

        # Rule 8: extent must be single
        if 'focal' in scenario.get('extent', '') and 'diffuse' in scenario.get('extent', ''):
            return False, "Both focal and diffuse extent (impossible)"

        # Rule 9: No too extreme combinations
        if len(findings) >= 4 and scenario.get('extent') == 'diffuse':
            return False, "Diffuse + many findings = too complex for Stage 1"

        return True, "Valid"

    @staticmethod
    def _check_contradictory_pairs(findings: List[str]) -> str:
        """Check if findings contain contradictory pairs

        Returns:
            Contradictory pair or empty string
        """
        for positive, negative in ClinicalConstraints.FINDING_PAIRS:
            if positive in findings and negative in findings:
                return f"{positive}/{negative}"
        return ""

    @staticmethod
    def calculate_plausibility_score(scenario: Dict[str, Any]) -> float:
        """Calculate plausibility score (0-10) based on clinical patterns

        Higher score = more clinically plausible combination
        """
        score = 5.0  # Base score
        findings = scenario.get('associated_findings', [])
        extent = scenario.get('extent')
        laterality = scenario.get('laterality')
        lobe = scenario.get('lobe')

        # Adjust for classic patterns
        if laterality == 'bilateral' and lobe == 'lower' and extent != 'focal':
            if 'reticulation' in findings or 'traction_bronchiectasis' in findings:
                score += 2.0  # Classic ILD pattern

        if 'honeycombing' in findings:
            if laterality == 'bilateral' and lobe == 'lower':
                score += 1.5  # Classic UIP pattern
            if 'traction_bronchiectasis' in findings:
                score += 1.0  # Confirms fibrosis

        if 'consolidation' in findings and 'air_bronchogram' in findings:
            score += 1.5  # Classic OP/Infection pattern

        if 'air_trapping' in findings:
            if laterality == 'bilateral' and 'centrilobular_nodules' in findings:
                score += 1.5  # Classic HP pattern

        if 'tree_in_bud' in findings:
            if laterality != 'bilateral' or extent == 'focal':
                score += 0.5  # Tree-in-bud can be focal

        # Reduce score for unlikely combinations
        if len(findings) == 0:
            score -= 1.0  # Pure GGO needs context

        if extent == 'diffuse' and len(findings) > 3:
            score -= 0.5  # Very complex

        if 'pleural_effusion' in findings and 'honeycombing' in findings:
            score -= 0.5  # Pleural effusion rare with chronic fibrosis

        # Clamp to 1-10
        score = max(1.0, min(10.0, score))

        return round(score, 1)

    @staticmethod
    def get_reason(scenario: Dict[str, Any], plausibility_score: float) -> str:
        """Generate human-readable reason for scenario plausibility"""
        findings = scenario.get('associated_findings', [])
        extent = scenario.get('extent')
        laterality = scenario.get('laterality')
        lobe = scenario.get('lobe')

        if plausibility_score >= 8:
            if laterality == 'bilateral' and lobe == 'lower':
                if 'honeycombing' in findings:
                    return "Classic UIP pattern (bilateral lower + honeycombing + fibrosis)"
                if 'traction_bronchiectasis' in findings or 'reticulation' in findings:
                    return "Classic ILD pattern (bilateral lower + fibrosis markers)"
            if 'consolidation' in findings and 'air_bronchogram' in findings:
                return "Classic OP/Infection pattern"
            return "High clinical plausibility"

        elif plausibility_score >= 6:
            if 'air_trapping' in findings:
                return "HP-suggestive pattern (air trapping present)"
            if 'consolidation' in findings:
                return "Inflammatory pattern (consolidation present)"
            return "Moderate clinical plausibility"

        else:
            return "Low plausibility - isolated finding or unusual combination"
