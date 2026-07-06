"""Clinical Parser v2.0 - Convert Russian CT descriptions to Finding objects.

PHASE 14 STEP 2: Convert free-form Russian clinical text into Study objects
containing multiple Finding objects.

Parser Philosophy:
- Maps language → structured findings (pattern, location, distribution, extent)
- Does NOT diagnose
- Does NOT select questions
- Output: Study with Finding objects that preserve finding relationships
- Finding.to_active_nodes() produces engine-compatible node sets
"""

import re
from typing import Dict, List, Set, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
import json

# Import Finding and Study from finding_model
from .finding_model import Finding, Study, create_finding, create_study

# Import lung anatomy
from .lung_anatomy import normalize_segment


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
            r"матов\w+\s+стекл\w*",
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
            r"дерев\w+\s+в\s+почк",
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
            r"сотов\w+\s+перестройк\w*",
            r"honeycomb",
            r"соты",
        ],
        "traction_bronchiectasis": [
            r"тракцион",
            r"бронхоэктаз",
            r"traction.*bronchi",
        ],
        "air_trapping": [
            r"воздушн\w+\s+ловушк\w*",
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
        "air_bronchogram": [
            r"воздушн\w+\s+бронхограмм\w*",
            r"air.?bronchogram",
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
            r"базал\w*",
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

    def _segment_text(self, text: str) -> List[str]:
        """Segment text into individual findings.

        Heuristics for segmentation:
        1. Split on conjunctions ('и', 'а') that separate findings
        2. Split on location changes (справа→слева, верхние→нижние)
        3. Split on major punctuation (periods, semicolons)

        Args:
            text: Full clinical text

        Returns:
            List of finding text segments
        """
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()

        segments = []

        # Split on period or semicolon followed by capital letter (sentence boundary)
        parts = re.split(r'[.;]\s+(?=[А-Я])', text)

        for part in parts:
            if not part.strip():
                continue

            # Further split long segments on location changes
            # Pattern: when we see both справа and слева in same segment,
            # likely two separate findings
            if re.search(r'справа', part, re.IGNORECASE) and \
               re.search(r'слева', part, re.IGNORECASE):
                # Try to split at conjunction
                subparts = re.split(r',\s+', part)
                segments.extend([sp.strip() for sp in subparts if sp.strip()])
            else:
                segments.append(part.strip())

        return [s for s in segments if s]

    def parse_to_study(self, text: str) -> Study:
        """Parse clinical text into a Study with multiple Findings.

        Args:
            text: Free-form Russian clinical description

        Returns:
            Study object containing Finding objects
        """
        study = create_study()

        # Segment text into individual findings
        segments = self._segment_text(text)

        # Parse each segment into a Finding
        for segment in segments:
            finding = self._segment_to_finding(segment)
            if finding:
                study.add_finding(finding)

        return study

    def _segment_to_finding(self, segment: str) -> Optional[Finding]:
        """Convert a text segment to a Finding object.

        Args:
            segment: Text representing a single finding

        Returns:
            Finding object or None if no pattern found
        """
        # Normalize
        segment = self._normalize_text(segment)

        # Extract components
        pattern = self._extract_single_keyword(segment, self.pattern_regexes)
        if not pattern:
            return None  # No pattern = not a finding

        laterality = self._extract_single_keyword(segment, self.laterality_regexes)
        lobe = self._extract_lobe(segment)
        segment_id = self._extract_segment(segment)  # NEW: Extract segment
        distributions = self._extract_all_keywords(segment, self.distribution_regexes)
        extent = self._extract_single_keyword(segment, self.extent_regexes)
        characteristics = self._extract_all_keywords(segment, self.pattern_regexes)
        negations = self._extract_all_keywords(segment, self.negation_regexes)

        # Build confidence scores
        confidence = {}
        if pattern:
            confidence[pattern] = 0.85
        if laterality:
            confidence[laterality] = 0.90
        if lobe:
            confidence[lobe] = 0.80
        if segment_id:
            confidence[segment_id] = 0.95  # Segments very reliable

        # Create Finding (segment will auto-derive lobe if not already set)
        finding = Finding(
            pattern=pattern,
            laterality=laterality,
            lobe=lobe,
            segment=segment_id,  # NEW: Add segment
            distributions=distributions,
            extent=extent,
            characteristics=[c for c in characteristics if c != pattern],
            negations=negations,
            confidence=confidence,
            raw_text=segment,
            source="parser"
        )

        return finding

    def _extract_single_keyword(
        self, text: str, regex_dict: Dict[str, List]
    ) -> Optional[str]:
        """Extract first matching keyword."""
        for node_name, regexes in regex_dict.items():
            for regex in regexes:
                if regex.search(text):
                    return node_name
        return None

    def _extract_all_keywords(
        self, text: str, regex_dict: Dict[str, List]
    ) -> List[str]:
        """Extract all matching keywords."""
        results = []
        for node_name, regexes in regex_dict.items():
            for regex in regexes:
                if regex.search(text):
                    results.append(node_name)
                    break  # Only add once per node
        return results

    def _extract_lobe(self, text: str) -> Optional[str]:
        """Extract lobe from text."""
        lobe_patterns = {
            "upper": [r"верхн", r"upper"],
            "middle": [r"средн", r"middle"],
            "lower": [r"нижн", r"lower"],
        }

        for lobe, patterns in lobe_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    return lobe

        return None

    def _extract_segment(self, text: str) -> Optional[str]:
        """Extract lung segment (S1-S10) from text.

        Handles formats:
        - S1, S2, ... S10
        - s1, s2 (lowercase)
        - С1, С2 (Cyrillic)
        - segment 1, seg 1, etc.
        """
        # Pattern to match various segment formats
        segment_patterns = [
            r"[sS][1-9]\b",  # S1-S9
            r"[sS]10\b",  # S10
            r"[сС][1-9]\b",  # Cyrillic S1-S9
            r"[сС]10\b",  # Cyrillic S10
            r"(?:segment|seg|segment|сегмент|сег)\s*[1-9](?![0-9])",  # segment 1-9
            r"(?:segment|seg|segment|сегмент|сег)\s*10\b",  # segment 10
        ]

        for pattern in segment_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                segment_raw = match.group()
                # Normalize to S# format
                normalized = normalize_segment(segment_raw)
                if normalized:
                    return normalized

        return None


def parse_clinical_text(text: str) -> ParserResult:
    """Parse clinical text (convenience function).

    Args:
        text: Russian clinical description

    Returns:
        ParserResult with active nodes and metadata
    """
    parser = ClinicalParser()
    return parser.parse(text)


def parse_to_study(text: str) -> Study:
    """Parse clinical text into Study with Findings (convenience function).

    Args:
        text: Russian clinical description

    Returns:
        Study object containing Finding objects
    """
    parser = ClinicalParser()
    return parser.parse_to_study(text)
