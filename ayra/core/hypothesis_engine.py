"""Hypothesis Engine — Diagnostic reasoning and hypothesis generation

Rule-based diagnostic hypothesis scoring without LLM/APIs.
Evaluates clinical hypotheses against known facts.
Suggests best discriminating questions.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from collections import Counter
from .clinical_case import ClinicalCase


@dataclass
class Hypothesis:
    """Diagnostic hypothesis

    Attributes:
        diagnosis: Diagnosis code (e.g., organizing_pneumonia, nsip, uip)
        label_ru: Russian label
        score: Raw score from evidence
        probability: Probability (0.0-1.0) normalized across all hypotheses
        supporting_facts: List of facts supporting this hypothesis
        conflicting_facts: List of facts conflicting with this hypothesis
        missing_facts: Key missing facts needed to confirm/exclude
        next_discriminators: Best questions to ask next
    """
    diagnosis: str
    label_ru: str
    score: int = 0
    probability: float = 0.0
    supporting_facts: List[str] = field(default_factory=list)
    conflicting_facts: List[str] = field(default_factory=list)
    missing_facts: List[str] = field(default_factory=list)
    next_discriminators: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert hypothesis to dictionary"""
        return {
            'diagnosis': self.diagnosis,
            'label_ru': self.label_ru,
            'score': self.score,
            'probability': self.probability,
            'supporting_facts': self.supporting_facts,
            'conflicting_facts': self.conflicting_facts,
            'missing_facts': self.missing_facts,
            'next_discriminators': self.next_discriminators,
        }


@dataclass
class ReasoningResult:
    """Result of diagnostic reasoning

    Attributes:
        hypotheses: All evaluated hypotheses sorted by probability
        top_hypothesis: Highest probability hypothesis (or None if tie/low confidence)
        suggested_question: Best question to ask next
        reasoning_summary: Brief summary of reasoning
    """
    hypotheses: List[Hypothesis] = field(default_factory=list)
    top_hypothesis: Optional[Hypothesis] = None
    suggested_question: Optional[Dict[str, Any]] = None
    reasoning_summary: str = ''

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary"""
        return {
            'hypotheses': [h.to_dict() for h in self.hypotheses],
            'top_hypothesis': self.top_hypothesis.to_dict() if self.top_hypothesis else None,
            'suggested_question': self.suggested_question,
            'reasoning_summary': self.reasoning_summary,
        }


class HypothesisEngine:
    """Rule-based diagnostic hypothesis engine

    Scores hypotheses against clinical facts without external APIs.
    Suggests best discriminating questions for next query.
    """

    # Diagnostic hypotheses with scoring rules
    HYPOTHESES = {
        'organizing_pneumonia': {
            'label_ru': 'Организующаяся пневмония',
            'supporting': {
                'ground_glass': 2,
                'consolidation': 4,
                'subpleural': 2,
                'focal': 1,
                'multifocal': 1,
            },
            'conflicting': {
                'honeycombing': -4,
                'traction_bronchiectasis': -2,
            },
            'missing': ['consolidation', 'air_bronchogram', 'migration'],
        },
        'nsip': {
            'label_ru': 'НСИП',
            'supporting': {
                'ground_glass': 3,
                'reticulation': 3,
                'bilateral': 2,
                'lower': 2,
                'subpleural_sparing': 4,
            },
            'conflicting': {
                'honeycombing': -4,
            },
            'missing': ['reticulation', 'traction_bronchiectasis', 'subpleural_sparing'],
        },
        'uip': {
            'label_ru': 'UIP-паттерн',
            'supporting': {
                'reticulation': 3,
                'traction_bronchiectasis': 4,
                'honeycombing': 6,
                'bilateral': 2,
                'lower': 3,
                'subpleural': 3,
            },
            'conflicting': {
                'diffuse_ground_glass': -3,
                'consolidation': -2,
            },
            'missing': ['honeycombing', 'traction_bronchiectasis', 'subpleural'],
        },
        'hypersensitivity_pneumonitis': {
            'label_ru': 'Гиперчувствительный пневмонит',
            'supporting': {
                'ground_glass': 2,
                'air_trapping': 5,
                'centrilobular_nodules': 4,
                'mosaic_attenuation': 4,
                'upper': 2,
            },
            'conflicting': {
                'honeycombing': -2,
            },
            'missing': ['air_trapping', 'mosaic_attenuation', 'centrilobular_nodules'],
        },
        'infection': {
            'label_ru': 'Инфекционный процесс',
            'supporting': {
                'consolidation': 4,
                'tree_in_bud': 5,
                'air_bronchogram': 2,
                'unilateral': 2,
                'pleural_effusion': 1,
            },
            'conflicting': {
                'honeycombing': -3,
            },
            'missing': ['tree_in_bud', 'consolidation', 'pleural_effusion'],
        },
    }

    def __init__(self):
        """Initialize hypothesis engine"""
        pass

    def reason(self, case_or_facts) -> ReasoningResult:
        """Generate diagnostic hypotheses for given case or facts

        Args:
            case_or_facts: Either ClinicalCase or dict of known facts

        Returns:
            ReasoningResult with ranked hypotheses and suggested question
        """
        # Extract known facts
        if isinstance(case_or_facts, ClinicalCase):
            known_facts = case_or_facts.to_known_facts()
        else:
            known_facts = case_or_facts

        # Normalize facts
        facts = self._normalize_facts(known_facts)

        # Score all hypotheses
        hypotheses = []
        total_positive_score = 0

        for diagnosis, rules in self.HYPOTHESES.items():
            hypothesis = self._score_hypothesis(
                diagnosis,
                rules['label_ru'],
                facts,
                rules['supporting'],
                rules['conflicting'],
                rules['missing']
            )
            hypotheses.append(hypothesis)
            if hypothesis.score > 0:
                total_positive_score += hypothesis.score

        # Normalize probabilities
        for hypothesis in hypotheses:
            if total_positive_score > 0:
                hypothesis.probability = hypothesis.score / total_positive_score if hypothesis.score > 0 else 0.0
            else:
                hypothesis.probability = 0.0

        # Sort by probability (descending)
        hypotheses.sort(key=lambda h: h.probability, reverse=True)

        # Get top hypothesis
        top_hypothesis = hypotheses[0] if hypotheses and hypotheses[0].probability > 0 else None

        # Suggest best question
        suggested_question = self.suggest_best_question(hypotheses)

        # Build reasoning summary
        summary = self._build_summary(hypotheses, suggested_question)

        return ReasoningResult(
            hypotheses=hypotheses,
            top_hypothesis=top_hypothesis,
            suggested_question=suggested_question,
            reasoning_summary=summary
        )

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

        # Characteristics (severity, etc.)
        if 'characteristics' in facts:
            normalized['characteristics'] = facts['characteristics']

        return normalized

    def _score_hypothesis(
        self,
        diagnosis: str,
        label_ru: str,
        facts: Dict[str, Any],
        supporting: Dict[str, int],
        conflicting: Dict[str, int],
        missing: List[str]
    ) -> Hypothesis:
        """Score a single hypothesis against facts

        Args:
            diagnosis: Diagnosis code
            label_ru: Russian label
            facts: Normalized facts
            supporting: Supporting fact scores
            conflicting: Conflicting fact scores
            missing: Missing key facts

        Returns:
            Scored Hypothesis
        """
        score = 0
        supporting_facts = []
        conflicting_facts = []

        # Check all facts
        all_facts = self._extract_all_facts(facts)

        # Score supporting facts
        for fact, points in supporting.items():
            if fact in all_facts:
                score += points
                supporting_facts.append(fact)

        # Score conflicting facts
        for fact, points in conflicting.items():
            if fact in all_facts:
                score += points  # Already negative
                conflicting_facts.append(fact)

        # Determine missing facts (from missing list that aren't yet found)
        missing_facts = []
        for fact in missing:
            if fact not in all_facts:
                missing_facts.append(fact)

        # Next discriminators (missing facts that could help distinguish)
        next_discriminators = missing_facts[:3] if missing_facts else []

        return Hypothesis(
            diagnosis=diagnosis,
            label_ru=label_ru,
            score=score,
            supporting_facts=supporting_facts,
            conflicting_facts=conflicting_facts,
            missing_facts=missing_facts,
            next_discriminators=next_discriminators,
        )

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
            elif side == 'right' or side == 'left':
                all_facts.add('unilateral')

        # Lobe
        if 'lobe' in facts:
            lobe = facts['lobe']
            all_facts.add(lobe)
            if lobe in ['upper', 'middle']:
                all_facts.add('upper')

        # Distribution
        if 'distribution' in facts:
            all_facts.add(facts['distribution'])

        # Extent
        if 'extent' in facts:
            all_facts.add(facts['extent'])

        # Associated findings
        if 'associated_findings' in facts:
            for finding in facts['associated_findings']:
                # Only add positive findings, not "no_X"
                if finding and not finding.startswith('no_'):
                    all_facts.add(finding)

        # Characteristics
        if 'characteristics' in facts:
            for key in facts['characteristics'].keys():
                all_facts.add(key)

        return all_facts

    def suggest_best_question(self, hypotheses: List[Hypothesis]) -> Optional[Dict[str, Any]]:
        """Suggest best discriminating question

        Finds missing facts that appear in top hypotheses with largest score differences.

        Args:
            hypotheses: List of hypotheses sorted by probability

        Returns:
            Suggested question dict or None
        """
        if len(hypotheses) < 2:
            return None

        # Get top 3 hypotheses
        top_3 = hypotheses[:3]
        top_diagnoses = set(h.diagnosis for h in top_3)

        # Collect all missing facts from top 3 with their frequencies
        missing_counter = Counter()
        for hypothesis in top_3:
            for missing in hypothesis.missing_facts:
                missing_counter[missing] += 1

        if not missing_counter:
            return None

        # Get most common missing fact
        best_fact = missing_counter.most_common(1)[0][0]

        # Map fact to question
        fact_to_question = {
            'consolidation': 'Есть ли консолидация?',
            'honeycombing': 'Обнаруживается ли сотовая перестройка?',
            'traction_bronchiectasis': 'Есть ли тракционные бронхоэктазы?',
            'air_bronchogram': 'Есть ли воздушная бронхограмма?',
            'tree_in_bud': 'Видны ли дерево в почках?',
            'pleural_effusion': 'Есть ли плевральный выпот?',
            'air_trapping': 'Признаки air-trapping?',
            'mosaic_attenuation': 'Мозаичное ослабление?',
            'centrilobular_nodules': 'Центрилобулярные узелки?',
            'subpleural_sparing': 'Щадит ли субплевральные отделы?',
        }

        question_text = fact_to_question.get(best_fact, f'Признак: {best_fact}?')

        return {
            'discriminator': best_fact,
            'question': question_text,
            'reason': f'Различает между {", ".join(top_diagnoses)}',
        }

    def _build_summary(self, hypotheses: List[Hypothesis], suggested_q: Optional[Dict]) -> str:
        """Build human-readable reasoning summary

        Args:
            hypotheses: Ranked hypotheses
            suggested_q: Suggested question if any

        Returns:
            Summary string
        """
        if not hypotheses:
            return "Недостаточно информации для диагностического вывода."

        top = hypotheses[0]
        if top.probability == 0:
            return "Диагностическая информация противоречива или недостаточна."

        summary = f"Наиболее вероятна {top.label_ru} ({top.probability*100:.0f}%). "

        if top.supporting_facts:
            summary += f"Поддерживают: {', '.join(top.supporting_facts)}. "

        if suggested_q:
            summary += f"Следующий вопрос: {suggested_q.get('discriminator')}"

        return summary


def self_test():
    """Test hypothesis engine"""

    print("\n" + "="*80)
    print("AYRA HYPOTHESIS ENGINE — SELF TEST")
    print("="*80)

    engine = HypothesisEngine()

    # Test 1: Ground glass case (should favor OP/HP)
    print(f"\n[TEST 1] Ground Glass Case")
    facts1 = {
        'pattern': 'ground_glass',
        'side': 'right',
        'lobe': 'middle',
        'extent': 'focal',
        'associated_findings': ['no_consolidation']
    }

    print(f"Facts: {facts1}")
    result1 = engine.reason(facts1)

    print(f"\nTop 3 Hypotheses:")
    for i, hyp in enumerate(result1.hypotheses[:3], 1):
        print(f"  {i}. {hyp.label_ru}: {hyp.probability*100:.1f}%")

    print(f"\nSuggested question: {result1.suggested_question.get('question') if result1.suggested_question else None}")

    test1_pass = (
        result1.top_hypothesis is not None and
        result1.suggested_question is not None and
        result1.top_hypothesis.probability > 0
    )

    status1 = '✓ PASS' if test1_pass else '✗ FAIL'
    print(f"\nTest 1: {status1}")

    # Test 2: Reticulation + traction bronchiectasis (should favor UIP)
    print(f"\n[TEST 2] Reticulation + Traction Bronchiectasis")
    facts2 = {
        'pattern': 'reticulation',
        'side': 'bilateral',
        'lobe': 'lower',
        'distribution': 'subpleural',
        'associated_findings': ['traction_bronchiectasis']
    }

    print(f"Facts: {facts2}")
    result2 = engine.reason(facts2)

    print(f"\nTop 3 Hypotheses:")
    for i, hyp in enumerate(result2.hypotheses[:3], 1):
        print(f"  {i}. {hyp.label_ru}: {hyp.probability*100:.1f}%")

    top_diagnosis = result2.top_hypothesis.diagnosis if result2.top_hypothesis else None
    test2_pass = (
        top_diagnosis == 'uip' and
        result2.top_hypothesis.probability > 0.3
    )

    status2 = '✓ PASS' if test2_pass else '✗ FAIL'
    print(f"\nTest 2: {status2}")

    # Test 3: Tree-in-bud + consolidation (should favor infection)
    print(f"\n[TEST 3] Tree-in-bud + Consolidation")
    facts3 = {
        'pattern': 'tree_in_bud',
        'side': 'right',
        'associated_findings': ['consolidation']
    }

    print(f"Facts: {facts3}")
    result3 = engine.reason(facts3)

    print(f"\nTop 3 Hypotheses:")
    for i, hyp in enumerate(result3.hypotheses[:3], 1):
        print(f"  {i}. {hyp.label_ru}: {hyp.probability*100:.1f}%")

    top_diagnosis = result3.top_hypothesis.diagnosis if result3.top_hypothesis else None
    test3_pass = (
        top_diagnosis == 'infection' and
        result3.top_hypothesis.probability > 0.3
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
