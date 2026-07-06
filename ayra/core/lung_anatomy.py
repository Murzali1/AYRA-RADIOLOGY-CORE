"""Lung Anatomy Mapping

PHASE 14 STEP 4: Complete anatomical mapping between lung segments and graph nodes.

Responsibilities:
- Define segments (S1-S10, right and left)
- Map segments to lobes
- Map segments to zones
- No medical interpretation
- No reasoning
- Pure anatomy data
"""

from typing import Dict, Optional, List

# ============================================================================
# RIGHT LUNG SEGMENTS
# ============================================================================

RIGHT_SEGMENTS = {
    "S1": {
        "name": "Right Apical Segment",
        "lobe": "upper",
        "zone": "apical",
        "subsegments": None,
    },
    "S2": {
        "name": "Right Posterior Segment",
        "lobe": "upper",
        "zone": "posterior",
        "subsegments": None,
    },
    "S3": {
        "name": "Right Anterior Segment",
        "lobe": "upper",
        "zone": "anterior",
        "subsegments": None,
    },
    "S4": {
        "name": "Right Superior Segment (Middle Lobe)",
        "lobe": "middle",
        "zone": "superior",
        "subsegments": None,
    },
    "S5": {
        "name": "Right Inferior Segment (Middle Lobe)",
        "lobe": "middle",
        "zone": "inferior",
        "subsegments": None,
    },
    "S6": {
        "name": "Right Superior Basal Segment",
        "lobe": "lower",
        "zone": "basal",
        "subsegments": None,
    },
    "S7": {
        "name": "Right Medial Basal Segment",
        "lobe": "lower",
        "zone": "basal",
        "subsegments": None,
    },
    "S8": {
        "name": "Right Anterior Basal Segment",
        "lobe": "lower",
        "zone": "basal",
        "subsegments": None,
    },
    "S9": {
        "name": "Right Lateral Basal Segment",
        "lobe": "lower",
        "zone": "basal",
        "subsegments": None,
    },
    "S10": {
        "name": "Right Posterior Basal Segment",
        "lobe": "lower",
        "zone": "basal",
        "subsegments": None,
    },
}

# ============================================================================
# LEFT LUNG SEGMENTS
# ============================================================================

LEFT_SEGMENTS = {
    "S1": {
        "name": "Left Apical Segment",
        "lobe": "upper",
        "zone": "apical",
        "subsegments": None,
    },
    "S2": {
        "name": "Left Posterior Segment",
        "lobe": "upper",
        "zone": "posterior",
        "subsegments": None,
    },
    "S3": {
        "name": "Left Anterior Segment",
        "lobe": "upper",
        "zone": "anterior",
        "subsegments": None,
    },
    "S4": {
        "name": "Left Superior Lingular Segment",
        "lobe": "upper",
        "zone": "lingula",
        "subsegments": None,
    },
    "S5": {
        "name": "Left Inferior Lingular Segment",
        "lobe": "upper",
        "zone": "lingula",
        "subsegments": None,
    },
    "S6": {
        "name": "Left Superior Basal Segment",
        "lobe": "lower",
        "zone": "basal",
        "subsegments": None,
    },
    "S7": {
        "name": "Left Medial Basal Segment",
        "lobe": "lower",
        "zone": "basal",
        "subsegments": None,
    },
    "S8": {
        "name": "Left Anterior Basal Segment",
        "lobe": "lower",
        "zone": "basal",
        "subsegments": None,
    },
    "S9": {
        "name": "Left Lateral Basal Segment",
        "lobe": "lower",
        "zone": "basal",
        "subsegments": None,
    },
    "S10": {
        "name": "Left Posterior Basal Segment",
        "lobe": "lower",
        "zone": "basal",
        "subsegments": None,
    },
}

# ============================================================================
# SEGMENT TO LOBE MAPPING (Quick Lookup)
# ============================================================================

SEGMENT_TO_LOBE = {
    # Right segments
    "S1": "upper",
    "S2": "upper",
    "S3": "upper",
    "S4": "middle",
    "S5": "middle",
    "S6": "lower",
    "S7": "lower",
    "S8": "lower",
    "S9": "lower",
    "S10": "lower",
}

# ============================================================================
# SEGMENT TO ZONE MAPPING (Quick Lookup)
# ============================================================================

SEGMENT_TO_ZONE = {
    # Right segments
    "S1": "apical",
    "S2": "posterior",
    "S3": "anterior",
    "S4": "superior",  # middle lobe
    "S5": "inferior",  # middle lobe
    "S6": "basal",
    "S7": "basal",
    "S8": "basal",
    "S9": "basal",
    "S10": "basal",
}

# ============================================================================
# LOBES (Right/Left)
# ============================================================================

LOBES = {
    "right": {
        "upper": ["S1", "S2", "S3"],
        "middle": ["S4", "S5"],
        "lower": ["S6", "S7", "S8", "S9", "S10"],
    },
    "left": {
        "upper": ["S1", "S2", "S3", "S4", "S5"],
        "lower": ["S6", "S7", "S8", "S9", "S10"],
    },
}

# ============================================================================
# ZONES (Anatomical regions)
# ============================================================================

ZONES = {
    "apical": ["S1"],
    "posterior": ["S2"],
    "anterior": ["S3"],
    "superior": ["S4"],  # middle lobe
    "inferior": ["S5"],  # middle lobe
    "lingula": ["S4", "S5"],  # left upper
    "basal": ["S6", "S7", "S8", "S9", "S10"],
}


# ============================================================================
# FUNCTIONS
# ============================================================================


def get_segment_lobe(segment: str, laterality: Optional[str] = None) -> Optional[str]:
    """Get lobe for a segment.

    Args:
        segment: Segment identifier (S1, S2, etc.)
        laterality: Optional laterality (right/left) for validation

    Returns:
        Lobe name (upper/middle/lower) or None if not found
    """
    segment = segment.upper() if segment else None
    if not segment or segment not in SEGMENT_TO_LOBE:
        return None
    return SEGMENT_TO_LOBE[segment]


def get_segment_zone(segment: str) -> Optional[str]:
    """Get anatomical zone for a segment.

    Args:
        segment: Segment identifier (S1, S2, etc.)

    Returns:
        Zone name (apical/posterior/basal/etc.) or None if not found
    """
    segment = segment.upper() if segment else None
    if not segment or segment not in SEGMENT_TO_ZONE:
        return None
    return SEGMENT_TO_ZONE[segment]


def is_valid_segment(segment: str, laterality: Optional[str] = None) -> bool:
    """Check if segment is valid.

    Args:
        segment: Segment identifier
        laterality: Optional laterality for validation

    Returns:
        True if segment is valid
    """
    segment = segment.upper() if segment else None
    if not segment or segment not in SEGMENT_TO_LOBE:
        return False
    return True


def get_lobe_segments(
    lobe: str, laterality: str = "right"
) -> Optional[List[str]]:
    """Get all segments in a lobe.

    Args:
        lobe: Lobe name (upper/middle/lower)
        laterality: Laterality (right/left)

    Returns:
        List of segment names or None if not found
    """
    laterality = laterality.lower() if laterality else "right"
    if laterality not in LOBES:
        return None
    if lobe not in LOBES[laterality]:
        return None
    return LOBES[laterality][lobe]


def get_segment_metadata(segment: str, laterality: str = "right") -> Optional[Dict]:
    """Get full metadata for a segment.

    Args:
        segment: Segment identifier (S1, S2, etc.)
        laterality: Laterality (right/left)

    Returns:
        Metadata dict or None if not found
    """
    segment = segment.upper() if segment else None
    if not segment:
        return None

    laterality = laterality.lower() if laterality else "right"

    if laterality == "right" and segment in RIGHT_SEGMENTS:
        return RIGHT_SEGMENTS[segment]
    elif laterality == "left" and segment in LEFT_SEGMENTS:
        return LEFT_SEGMENTS[segment]

    return None


def normalize_segment(segment_str: str) -> Optional[str]:
    """Normalize various segment formats to standard S# format.

    Handles:
    - S1, S2, ... S10
    - s1, s2, ... s10
    - С1, С2 (Cyrillic C)
    - segment 1, segment 2, etc.
    - seg1, seg2, etc.

    Args:
        segment_str: Raw segment string

    Returns:
        Normalized segment (S1-S10) or None if invalid
    """
    if not segment_str:
        return None

    segment_str = segment_str.strip()

    # Remove common prefixes
    prefixes = ["segment", "seg", "s", "с"]  # с is Cyrillic C
    lower_str = segment_str.lower()

    for prefix in prefixes:
        if lower_str.startswith(prefix):
            # Extract what's after the prefix
            remainder = segment_str[len(prefix) :].strip()
            segment_str = remainder
            break

    # Normalize Cyrillic C (С) to English S
    segment_str = segment_str.replace("С", "S").replace("с", "S")

    # Extract number (handle 1-2 digits)
    segment_num = None
    digits = ""
    for char in segment_str:
        if char.isdigit():
            digits += char
        elif digits:
            break  # Stop when we hit non-digit after digits

    if digits:
        segment_num = int(digits)

    # Validate
    if segment_num is None or segment_num < 1 or segment_num > 10:
        return None

    return f"S{segment_num}"
