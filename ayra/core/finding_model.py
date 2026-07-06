"""Finding Model v1.0 - Structured Representation of Radiological Findings

PHASE 14 STEP 1: Create data model for findings that preserves relationships
between pattern, location, distribution, extent, and characteristics.

This model does NOT change graph reasoning. It structures data for:
1. Parser → Finding conversion (future)
2. Multi-finding studies
3. Tracking relationships within a single lesion
4. Eventual engine enhancement (without modifying current engine)
"""

from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Set
from datetime import datetime
import uuid

# Import anatomy mapping
from .lung_anatomy import get_segment_lobe, get_segment_zone, normalize_segment


@dataclass
class Finding:
    """Represents a single radiological finding (lesion/opacity).

    A finding is a cohesive radiological entity with:
    - Pattern (what it looks like: ground_glass, consolidation, etc.)
    - Location (where it is: right upper lobe, etc.)
    - Distribution (spatial property: subpleural, basal, etc.)
    - Characteristics (features: air_bronchogram, traction, etc.)
    - Negations (what it does NOT have)

    All of these remain tied together, preserving meaning.
    """

    finding_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])

    # Core morphology
    pattern: Optional[str] = None

    # Anatomical location
    laterality: Optional[str] = None  # "right", "left", "bilateral"
    lobe: Optional[str] = None        # "upper", "middle", "lower"
    segment: Optional[str] = None     # Subsegmental if available

    # Spatial properties
    distributions: List[str] = field(default_factory=list)
    extent: Optional[str] = None      # "focal", "multifocal", "diffuse"

    # Associated features
    characteristics: List[str] = field(default_factory=list)
    negations: List[str] = field(default_factory=list)

    # Metadata
    confidence: Dict[str, float] = field(default_factory=dict)
    raw_text: Optional[str] = None
    source: str = "parser"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def __post_init__(self):
        """Auto-derive lobe from segment after initialization."""
        # If segment is specified but lobe is not, derive lobe from segment
        if self.segment and not self.lobe:
            derived_lobe = get_segment_lobe(self.segment)
            if derived_lobe:
                self.lobe = derived_lobe

    def to_active_nodes(self) -> Set[str]:
        """Convert finding to graph-compatible active nodes.

        Returns set of node IDs that can be passed directly to
        ClinicalGraphEngine.choose_next_question(current_findings=...)

        Mapping rules:
        - lobe: upper → upper_lobe_distribution, lower → lower_lobe_distribution
        - extent: focal → focal_distribution, multifocal → multifocal_distribution
        - laterality: right, left, bilateral (as-is)
        - segment: S1-S10 (as-is)
        """
        nodes = set()

        # Add pattern
        if self.pattern:
            nodes.add(self.pattern)

        # Add laterality
        if self.laterality:
            nodes.add(self.laterality)

        # Add segment (if specified, before lobe)
        if self.segment:
            nodes.add(self.segment)

        # Add lobe (map to graph node)
        if self.lobe:
            lobe_map = {
                "upper": "upper_lobe_distribution",
                "middle": "middle_lobe_distribution",
                "lower": "lower_lobe_distribution",
            }
            graph_node = lobe_map.get(self.lobe, self.lobe)
            nodes.add(graph_node)

        # Add distributions (already in graph format)
        nodes.update(self.distributions)

        # Add extent (map to graph node)
        if self.extent:
            extent_map = {
                "focal": "focal_distribution",
                "multifocal": "multifocal_distribution",
                "diffuse": "diffuse_distribution",
            }
            graph_node = extent_map.get(self.extent, self.extent)
            nodes.add(graph_node)

        # Add characteristics
        nodes.update(self.characteristics)

        # Add negations
        nodes.update(self.negations)

        return nodes

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return asdict(self)

    def __repr__(self) -> str:
        """Human-readable representation."""
        parts = []
        if self.pattern:
            parts.append(self.pattern)
        if self.laterality:
            parts.append(self.laterality)
        if self.lobe:
            parts.append(f"{self.lobe}_lobe")
        if self.extent:
            parts.append(self.extent)

        desc = " ".join(parts) if parts else "Unknown finding"
        return f"Finding({self.finding_id[:4]}: {desc})"


@dataclass
class Study:
    """Represents a complete CT study with multiple findings.

    A study groups findings that belong to the same imaging study,
    preserving individual finding relationships while allowing
    analysis of the entire study.
    """

    study_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    findings: List[Finding] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def add_finding(self, finding: Finding) -> None:
        """Add a finding to the study.

        Args:
            finding: Finding object to add
        """
        self.findings.append(finding)

    def get_finding(self, finding_id: str) -> Optional[Finding]:
        """Get a finding by ID.

        Args:
            finding_id: Finding ID to retrieve

        Returns:
            Finding object or None if not found
        """
        for finding in self.findings:
            if finding.finding_id == finding_id:
                return finding
        return None

    def all_active_nodes(self) -> Set[str]:
        """Get union of all active nodes from all findings.

        Returns set of all graph-compatible nodes across the study.
        This is equivalent to:
        engine.select_next_question(current_findings=study.all_active_nodes())
        """
        nodes = set()
        for finding in self.findings:
            nodes.update(finding.to_active_nodes())
        return nodes

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "study_id": self.study_id,
            "findings": [f.to_dict() for f in self.findings],
            "created_at": self.created_at,
        }

    def __repr__(self) -> str:
        """Human-readable representation."""
        return f"Study({self.study_id[:4]}: {len(self.findings)} findings)"


# Convenience functions
def create_finding(
    pattern: Optional[str] = None,
    laterality: Optional[str] = None,
    lobe: Optional[str] = None,
    distributions: Optional[List[str]] = None,
    extent: Optional[str] = None,
    characteristics: Optional[List[str]] = None,
    negations: Optional[List[str]] = None,
    **kwargs
) -> Finding:
    """Create a Finding with default values.

    Args:
        pattern: CT pattern (ground_glass, consolidation, etc.)
        laterality: "right", "left", "bilateral"
        lobe: "upper", "middle", "lower"
        distributions: list of distribution nodes
        extent: "focal", "multifocal", "diffuse"
        characteristics: list of characteristic nodes
        negations: list of negation nodes
        **kwargs: additional Finding arguments

    Returns:
        Finding object
    """
    return Finding(
        pattern=pattern,
        laterality=laterality,
        lobe=lobe,
        distributions=distributions or [],
        extent=extent,
        characteristics=characteristics or [],
        negations=negations or [],
        **kwargs
    )


def create_study() -> Study:
    """Create a new Study.

    Returns:
        Study object
    """
    return Study()
