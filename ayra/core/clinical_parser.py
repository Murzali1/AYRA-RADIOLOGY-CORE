"""Clinical Parser v1.0 - Convert Russian CT descriptions to graph nodes.

PHASE 13: Convert free-form Russian clinical text into graph-compatible node sets.

Parser Philosophy:
- Maps language → graph nodes
- Does NOT diagnose
- Does NOT select questions
- Output directly usable by ClinicalGraphEngine.choose_next_question(set(active_nodes))
"""

import re
from typing import Dict, List, Set, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
import json


@dataclass
class ParserResult:
    """Result from parsing clinical text."""
    active_nodes: Set[str]
    raw_findings: Dict[str, any]
    confidence_scores: Dict[str, float]
    unparsed_text: str
    parser_version: str = "1.0"

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "active_nodes": sorted(list(self.active_nodes)),
            "raw_findings": self.raw_findings,
            "confidence_scores": self.confidence_scores,
            "unparsed_text": self.unparsed_text,
            "parser_version": self.parser_version,
        }


class ClinicalParser:
    """Parse Russian clinical CT descriptions into graph nodes."""

    # Pattern definitions (Russian keywords mapped to graph nodes)
    PATTERN_KEYWORDS = {
        "ground_glass": [
            r"матов\w+\s+стекло",
            r"ground.?glass",
            r"ggo",
            r"ггo",
        ],
        "reticulation": [
            r"ретикуляци",
            r"ретикулярн",
            r"сетчат",
        ],
        "tree_in_bud": [
            r"дерево\s+в\s+почк",
            r"tree.in.bud",
            r"tree.?in.?bud",
            r"древовидн",
        ],
        "consolidation": [
            r"консолидац",
            r"уплотнен",
            r"плотная.*тень",
            r"consolidat",
        ],
        "honeycombing": [
            r"сотова[я|я]\s+перестройк",
            r"honeycomb",
            r"соты",
        ],
        "traction_bronchiectasis": [
            r"тракцион",
            r"бронхоэктаз",
            r"traction.*bronchi",
        ],
        "air_trapping": [
            r"воздушн[ые|ые]\s+ловушк",
            r"мозаичн",
            r"air.?trap",
        ],
        "centrilobular_nodules": [
            r"центрилобулярн",
            r"centrilobular",
        ],
        "cavitation": [
            r"полост[и|и]\s+распада",
            r"каверн",
            r"cavit",
        ],
        "lymphadenopathy": [
            r"лимфаденопати",
            r"лимфоузл",
            r"lymphaden",
        ],
        "pleural_effusion": [
            r"плевральный\s+выпот",
            r"выпот",
            r"pleural.*effus",
        ],
    }

    LATERALITY_KEYWORDS = {
        "right": [r"справа", r"правого", r"правый", r"right\b"],
        "left": [r"слева", r"левого", r"левый", r"left\b"],
        "bilateral": [r"двусторонн", r"обоих", r"bilateral", r"s.s"],
    }

    DISTRIBUTION_KEYWORDS = {
        "upper_lobe_distribution": [
            r"верхн[ие|его|ая|ых].*дол",
            r"апикальн",
            r"upper.?lobe",
        ],
        "lower_lobe_distribution": [
            r"нижн[ие|его|ая|ых].*дол(?!и.*базал)",
            r"lower.?lobe",
        ],
        "subpleural_distribution": [
            r"субплевраль",
            r"subpleural",
        ],
        "central_distribution": [
            r"централь",
            r"периброн",
            r"перибронховаскуляр",
            r"central",
        ],
        "peripheral_distribution": [
            r"периферич",
            r"peripheral",
        ],
        "basal_predominance": [
            r"базально",
            r"базальное\s+преобладани",
            r"basal",
        ],
    }

    EXTENT_KEYWORDS = {
        "focal_distribution": [
            r"очаг",
            r"фокальн",
            r"локальн",
            r"focal",
        ],
        "multifocal_distribution": [
            r"мультифокальн",
            r"множественн",
            r"multifocal",
        ],
        "diffuse_distribution": [
            r"диффузн",
            r"распространен",
            r"diffuse",
        ],
    }

    NEGATION_KEYWORDS = {
        "no_honeycombing": [
            r"без\s+сотовой",
            r"сотовой\s+нет",
            r"no.*honeycomb",
        ],
        "no_tree_in_bud": [
            r"без\s+дерева.*почк",
            r"дерева.*почк.*нет",
            r"no.*tree",
        ],
        "no_consolidation": [
            r"без\s+консолидац",
            r"консолидац.*нет",
            r"no.*consolidat",
        ],
        "no_cavitation": [
            r"каверн.*нет",
            r"без\s+полост",
            r"полост.*нет",
            r"no.*cavit",
        ],
        "no_pleural_effusion": [
            r"без\s+выпота",
            r"выпот.*нет",
            r"no.*effus",
        ],
        "no_lymphadenopathy": [
            r"без\s+лимфаденопати",
            r"лимфаденопати.*нет",
            r"no.*lymphaden",
        ],
    }

    def __init__(self):
        """Initialize parser with keyword patterns."""
        # Compile all regex patterns for efficiency
        self.pattern_regexes = self._compile_dict(self.PATTERN_KEYWORDS)
        self.laterality_regexes = self._compile_dict(self.LATERALITY_KEYWORDS)
        self.distribution_regexes = self._compile_dict(self.DISTRIBUTION_KEYWORDS)
        self.extent_regexes = self._compile_dict(self.EXTENT_KEYWORDS)
        self.negation_regexes = self._compile_dict(self.NEGATION_KEYWORDS)

    def _compile_dict(self, keyword_dict: Dict[str, List[str]]) -> Dict[str, List]:
        """Compile regex patterns."""
        compiled = {}
        for key, patterns in keyword_dict.items():
            compiled[key] = [re.compile(p, re.IGNORECASE | re.MULTILINE) for p in patterns]
        return compiled

    def parse(self, text: str) -> ParserResult:
        """Parse clinical text into graph nodes.

        Args:
            text: Free-form Russian clinical description

        Returns:
            ParserResult with active_nodes, raw_findings, confidence scores
        """
        # Normalize text
        text = self._normalize_text(text)

        active_nodes = set()
        raw_findings = {
            "patterns": {},
            "laterality": {},
            "distribution": {},
            "extent": {},
            "negations": {},
        }
        confidence_scores = {}

        # Extract patterns
        patterns = self._extract_keywords(text, self.pattern_regexes)
        for pattern, found in patterns.items():
            if found:
                active_nodes.add(pattern)
                raw_findings["patterns"][pattern] = True
                confidence_scores[pattern] = 0.85

        # Extract laterality
        laterality = self._extract_keywords(text, self.laterality_regexes)
        for side, found in laterality.items():
            if found:
                active_nodes.add(side)
                raw_findings["laterality"][side] = True
                confidence_scores[side] = 0.90

        # Extract distribution
        distribution = self._extract_keywords(text, self.distribution_regexes)
        for dist, found in distribution.items():
            if found:
                active_nodes.add(dist)
                raw_findings["distribution"][dist] = True
                confidence_scores[dist] = 0.80

        # Extract extent
        extent = self._extract_keywords(text, self.extent_regexes)
        for ext, found in extent.items():
            if found:
                active_nodes.add(ext)
                raw_findings["extent"][ext] = True
                confidence_scores[ext] = 0.75

        # Extract negations
        negations = self._extract_keywords(text, self.negation_regexes)
        for negation, found in negations.items():
            if found:
                active_nodes.add(negation)
                raw_findings["negations"][negation] = True
                confidence_scores[negation] = 0.80

        # Calculate unparsed text
        unparsed = self._find_unparsed_text(text, active_nodes)

        return ParserResult(
            active_nodes=active_nodes,
            raw_findings=raw_findings,
            confidence_scores=confidence_scores,
            unparsed_text=unparsed,
        )

    def _normalize_text(self, text: str) -> str:
        """Normalize text for parsing."""
        # Convert to lowercase for matching (but preserve original for context)
        text = text.lower()
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        return text

    def _extract_keywords(
        self, text: str, regex_dict: Dict[str, List]
    ) -> Dict[str, bool]:
        """Extract keywords using regex patterns.

        Args:
            text: Text to search
            regex_dict: Dict of {node_name: [compiled_regexes]}

        Returns:
            Dict of {node_name: bool} indicating if found
        """
        results = {}
        for node_name, regexes in regex_dict.items():
            found = False
            for regex in regexes:
                if regex.search(text):
                    found = True
                    break
            results[node_name] = found
        return results

    def _find_unparsed_text(self, text: str, active_nodes: Set[str]) -> str:
        """Find text that wasn't mapped to any node.

        Args:
            text: Original text
            active_nodes: Nodes that were extracted

        Returns:
            Unparsed text fragments
        """
        # For now, return empty string (full implementation would track
        # which parts of text were consumed)
        return ""


def parse_clinical_text(text: str) -> ParserResult:
    """Parse clinical text (convenience function).

    Args:
        text: Russian clinical description

    Returns:
        ParserResult with active nodes and metadata
    """
    parser = ClinicalParser()
    return parser.parse(text)
