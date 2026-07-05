"""Free Text Parser — Extract structured findings from radiologist's free text

Deterministic rule-based parser for Russian radiological descriptions.
No LLM, no external APIs, pure text matching with morphological variants.
"""

from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Set
import re


@dataclass
class StructuredFinding:
    """Structured finding extracted from free text radiological description"""

    # Primary finding
    pattern: Optional[str] = None

    # Location
    side: Optional[str] = None                 # right, left, bilateral
    lobe: Optional[str] = None                 # upper, middle, lower
    segment: Optional[str] = None              # S1-S10, None if not specified

    # Extent
    extent: Optional[str] = None               # focal, multifocal, diffuse

    # Distribution
    distribution: Optional[str] = None         # subpleural, peribronchovascular, basal, apical, central, peripheral

    # Associated findings
    associated_findings: List[str] = field(default_factory=list)

    # Raw text
    raw_text: Optional[str] = None

    def to_dict(self) -> Dict:
        """Convert to dictionary for API serialization"""
        return asdict(self)

    def is_valid(self) -> bool:
        """Check if finding contains at least pattern and side"""
        return bool(self.pattern and self.side)


class FreeTextParser:
    """Parse Russian radiological descriptions into structured findings"""

    # Pattern synonyms (Russian radiological terms)
    # Order matters: specific patterns first, general patterns last
    # More specific phrases (multiple words) should come before single words
    # Note: Include multiple Russian cases (nominative, genitive, locative, instrumental)
    PATTERNS = {
        'ground_glass': [
            'матового стекла',  # genitive case (most common in descriptions)
            'матовом стекле',   # locative case
            'матовым стеклом',  # instrumental case
            'матовое стекло',   # nominative case
            'участок матового стекла',
            'матовость',
            'матовостью',
            'гсо',  # abbreviation
        ],
        'tree_in_bud': [
            'дерева в почках',  # genitive case
            'дерево в почках',  # nominative case
            'дерева в бутоне',  # genitive case
            'дерево в бутоне',  # nominative case
            'tree in bud',
            'tib',
        ],
        'honeycombing': [
            'сотовое легкое',
            'сотовой перестройки',
            'сотовая перестройка',
            'honeycombing',
            'соты',
        ],
        'reticulation': [
            'ретикулярные изменения',
            'ретикуляция',
            'сетчатые изменения',
            'ретикулярные',
            'сетчатость',
        ],
        'consolidation': [
            'консолидация',
            'уплотнение',
            'консолидированные',
            'инфильтративные',
            'инфильтрация',  # less specific, must come after others
        ],
        'nodule': [
            'узелок',
            'узлами',
            'узел',
        ],
        'cavity': [
            'кавернозный',
            'деструкция',
            'каверна',
            'полость',
        ],
        'air_trapping': [
            'воздушная ловушка',
            'мозаичная вентиляция',
            'мозаичный паттерн',
            'air trapping',
        ],
        'pleural_effusion': [
            'плевральный выпот',
            'жидкость в плевре',
            'экссудат',
        ],
    }

    # Extent synonyms
    EXTENT = {
        'focal': [
            'локальный',
            'локально',
            'единичный',
            'небольшой участок',
            'фокальный',
            'очаг',
        ],
        'multifocal': [
            'множественные',
            'несколько участков',
            'множественный',
            'мультифокальный',
        ],
        'diffuse': [
            'диффузно',
            'распространенно',
            'обширно',
            'диффузные',
            'диффузный',
        ],
    }

    # Side synonyms (anatomical)
    SIDE = {
        'right': [
            'справа',
            'правого легкого',
            'в правом легком',
            'правый',
            'правое легкое',
            'справной стороне',
        ],
        'left': [
            'слева',
            'левого легкого',
            'в левом легком',
            'левый',
            'левое легкое',
            'левой стороне',
        ],
        'bilateral': [
            'с обеих сторон',
            'двусторонне',
            'в обоих легких',
            'билатерально',
            'билатеральный',
            'с двух сторон',
        ],
    }

    # Lobe synonyms
    LOBE = {
        'upper': [
            'верхняя доля',
            'верхней доле',
            'верхнюю долю',
            'верхних долях',
            'верхняя',
            'краниальные отделы',
        ],
        'middle': [
            'средняя доля',
            'средней доле',
            'среднюю долю',
            'средних долей',
            'средняя',
        ],
        'lower': [
            'нижняя доля',
            'нижней доле',
            'нижнюю долю',
            'нижних долях',
            'нижняя',
            'базальные отделы',
        ],
    }

    # Segment recognition (S1-S10, s1-s10, с1-с10, С1-С10, sегмент 1, etc.)
    # Must match "10" before "1" to avoid S10 being matched as S1
    SEGMENT_PATTERN = re.compile(
        r'(?:sегмент\s+)?(?:[sс]|[sс]egment)?\s*([1-9]|10)\b',
        re.IGNORECASE
    )

    # Distribution synonyms
    DISTRIBUTION = {
        'subpleural': [
            'субплеврально',
            'субплевральных отделах',
            'субплевральных',
            'субплеврально',
            'субплевральное',
        ],
        'peribronchovascular': [
            'перибронховаскулярно',
            'перибронхиально',
            'перибронховаскулярных',
            'перибронхиальное',
        ],
        'basal': [
            'базально',
            'базальных отделах',
            'базальное',
            'базальной доле',
        ],
        'apical': [
            'апикально',
            'верхушечно',
            'апикальных',
            'верхушечных отделах',
        ],
        'central': [
            'центрально',
            'прикорневых отделах',
            'центральное',
            'прикорневая зона',
        ],
        'peripheral': [
            'периферически',
            'периферических отделах',
            'периферический',
            'периферийно',
        ],
    }

    # Associated findings
    ASSOCIATED = {
        'traction_bronchiectasis': [
            'тракционные бронхоэктазы',
        ],
        'bronchiectasis': [
            'бронхоэктатический',
            'бронхоэктазы',
        ],
        'air_bronchogram': [
            'воздушная бронхограмма',
            'air bronchogram',
            'аб-грамма',
        ],
        'fibrosis': [
            'фиброзные изменения',
            'фиброз',
            'фибротический',
        ],
    }

    def __init__(self):
        """Initialize parser with compiled patterns"""
        # Normalize all patterns to lowercase for matching
        self.patterns_lower = {
            pattern: [term.lower() for term in terms]
            for pattern, terms in self.PATTERNS.items()
        }
        self.extent_lower = {
            ext: [term.lower() for term in terms]
            for ext, terms in self.EXTENT.items()
        }
        self.side_lower = {
            side: [term.lower() for term in terms]
            for side, terms in self.SIDE.items()
        }
        self.lobe_lower = {
            lobe: [term.lower() for term in terms]
            for lobe, terms in self.LOBE.items()
        }
        self.distribution_lower = {
            dist: [term.lower() for term in terms]
            for dist, terms in self.DISTRIBUTION.items()
        }
        self.associated_lower = {
            finding: [term.lower() for term in terms]
            for finding, terms in self.ASSOCIATED.items()
        }

    def parse(self, text: str) -> StructuredFinding:
        """Parse free text radiological description into structured finding"""

        if not text or not isinstance(text, str):
            return StructuredFinding(raw_text=text)

        # Normalize text: lowercase, remove extra spaces
        normalized = text.lower().strip()

        finding = StructuredFinding(raw_text=text)

        # Extract pattern (primary)
        finding.pattern = self._extract_pattern(normalized)

        # Extract location
        finding.side = self._extract_side(normalized)
        finding.lobe = self._extract_lobe(normalized)
        finding.segment = self._extract_segment(normalized)

        # Extract extent
        finding.extent = self._extract_extent(normalized)

        # Extract distribution
        finding.distribution = self._extract_distribution(normalized)

        # Extract associated findings
        finding.associated_findings = self._extract_associated_findings(normalized)

        return finding

    def _extract_pattern(self, text: str) -> Optional[str]:
        """Extract primary pattern from text

        Prioritizes longer, more specific terms over shorter, generic ones.
        Returns the pattern with the longest matching term.
        """
        best_pattern = None
        best_length = 0

        # Check all patterns and find the longest matching term
        for pattern, terms in self.patterns_lower.items():
            for term in terms:
                if term in text and len(term) > best_length:
                    best_pattern = pattern
                    best_length = len(term)

        return best_pattern

    def _extract_side(self, text: str) -> Optional[str]:
        """Extract anatomical side (laterality)"""
        for side, terms in self.side_lower.items():
            for term in terms:
                if term in text:
                    return side
        return None

    def _extract_lobe(self, text: str) -> Optional[str]:
        """Extract lung lobe"""
        for lobe, terms in self.lobe_lower.items():
            for term in terms:
                if term in text:
                    return lobe
        return None

    def _extract_segment(self, text: str) -> Optional[str]:
        """Extract segment (S1-S10, including morphological variants)"""
        # Try to match pattern S1-S10
        matches = self.SEGMENT_PATTERN.findall(text)
        if matches:
            segment_num = matches[0]
            return f"S{segment_num}"

        # Try Russian segment names (первый - десятый)
        segment_names = {
            'первый': '1', 'второй': '2', 'третий': '3', 'четвертый': '4',
            'пятый': '5', 'шестой': '6', 'седьмой': '7', 'восьмой': '8',
            'девятый': '9', 'десятый': '10'
        }
        for name, num in segment_names.items():
            if name in text and 'сегмент' in text:
                return f"S{num}"

        return None

    def _extract_extent(self, text: str) -> Optional[str]:
        """Extract extent (focal, multifocal, diffuse)"""
        for extent, terms in self.extent_lower.items():
            for term in terms:
                if term in text:
                    return extent
        return None

    def _extract_distribution(self, text: str) -> Optional[str]:
        """Extract distribution pattern (subpleural, etc.)"""
        for dist, terms in self.distribution_lower.items():
            for term in terms:
                if term in text:
                    return dist
        return None

    def _extract_associated_findings(self, text: str) -> List[str]:
        """Extract associated findings"""
        findings = []
        for finding, terms in self.associated_lower.items():
            for term in terms:
                if term in text:
                    findings.append(finding)
                    break
        return findings


def self_test():
    """Test parser with example radiologist descriptions"""

    parser = FreeTextParser()

    test_cases = [
        {
            'text': 'Вижу локальный очаг матового стекла в средней доле правого легкого.',
            'expected': {
                'pattern': 'ground_glass',
                'extent': 'focal',
                'side': 'right',
                'lobe': 'middle',
                'segment': None,
                'distribution': None,
            }
        },
        {
            'text': 'В S10 с обеих сторон определяются участки дерева в почках и слабо выраженная инфильтрация субплеврально.',
            'expected': {
                'pattern': 'tree_in_bud',
                'side': 'bilateral',
                'lobe': None,
                'segment': 'S10',
                'extent': None,
                'distribution': 'subpleural',
            }
        },
        {
            'text': 'В нижних долях двусторонне ретикуляция и тракционные бронхоэктазы.',
            'expected': {
                'pattern': 'reticulation',
                'side': 'bilateral',
                'lobe': 'lower',
                'segment': None,
                'extent': None,
                'distribution': None,
            }
        },
    ]

    print("\n" + "="*80)
    print("AYRA FREE TEXT PARSER — SELF TEST")
    print("="*80)

    for i, test in enumerate(test_cases, 1):
        text = test['text']
        expected = test['expected']

        result = parser.parse(text)

        print(f"\n[TEST {i}]")
        print(f"Input:  {text}")
        print(f"\nExtracted:")
        print(f"  pattern:       {result.pattern} {'✓' if result.pattern == expected['pattern'] else '✗ (expected: ' + str(expected['pattern']) + ')'}")
        print(f"  side:          {result.side} {'✓' if result.side == expected['side'] else '✗ (expected: ' + str(expected['side']) + ')'}")
        print(f"  lobe:          {result.lobe} {'✓' if result.lobe == expected['lobe'] else '✗ (expected: ' + str(expected['lobe']) + ')'}")
        print(f"  segment:       {result.segment} {'✓' if result.segment == expected['segment'] else '✗ (expected: ' + str(expected['segment']) + ')'}")
        print(f"  extent:        {result.extent} {'✓' if result.extent == expected['extent'] else '✗ (expected: ' + str(expected['extent']) + ')'}")
        print(f"  distribution:  {result.distribution} {'✓' if result.distribution == expected['distribution'] else '✗ (expected: ' + str(expected['distribution']) + ')'}")
        if result.associated_findings:
            print(f"  associated:    {', '.join(result.associated_findings)}")

        is_valid = result.is_valid()
        print(f"\nValid finding: {'Yes' if is_valid else 'No'} {('✓' if is_valid else '✗')}")

    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80 + "\n")


if __name__ == "__main__":
    self_test()
