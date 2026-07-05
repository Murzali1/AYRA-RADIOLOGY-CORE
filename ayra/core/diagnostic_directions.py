"""Diagnostic Directions — Open clinical reasoning paths

Instead of closed hypotheses with probabilities,
represents open diagnostic directions that need discrimination.

Core concept:
- Don't guess diagnosis
- Identify what NEEDS to be seen next
- Find the most valuable missing observation
- Ask for it
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List, Set


@dataclass
class DiagnosticDirection:
    """Open diagnostic direction (not closed hypothesis)

    Attributes:
        direction_id: Unique identifier (e.g., 'uip_vs_nsip', 'op_vs_infection')
        clinical_entities: List of diagnoses this direction could lead to
        supporting_facts: Facts already visible that support this direction
        conflicting_facts: Facts that would exclude this direction
        unresolved_observations: Critical facts still needed to resolve
        discrimination_value: How much this direction needs discriminating
            (higher = more ambiguous, needs more data)
    """
    direction_id: str
    clinical_entities: List[str] = field(default_factory=list)
    supporting_facts: List[str] = field(default_factory=list)
    conflicting_facts: List[str] = field(default_factory=list)
    unresolved_observations: List[str] = field(default_factory=list)
    discrimination_value: float = 0.0

    def is_open(self) -> bool:
        """Check if this direction is still open (not excluded by conflicting facts)

        Returns:
            True if direction is still possible
        """
        # If no conflicting facts, it's open
        if not self.conflicting_facts:
            return True
        # If all unresolved observations are known, direction is resolved
        if not self.unresolved_observations:
            return False
        # Otherwise it's open
        return True

    def best_discriminator(self) -> Optional[str]:
        """Get most valuable observation to discriminate this direction

        Returns:
            Most important unresolved observation or None
        """
        return self.unresolved_observations[0] if self.unresolved_observations else None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'direction_id': self.direction_id,
            'clinical_entities': self.clinical_entities,
            'supporting_facts': self.supporting_facts,
            'conflicting_facts': self.conflicting_facts,
            'unresolved_observations': self.unresolved_observations,
            'discrimination_value': self.discrimination_value,
            'is_open': self.is_open(),
            'best_discriminator': self.best_discriminator(),
        }


@dataclass
class DiagnosticAnalysis:
    """Result of analyzing open diagnostic directions

    Attributes:
        open_directions: All open diagnostic directions
        most_critical_observation: Single most valuable observation needed now
        observation_rationale: Why this observation is critical
        reasoning_summary: Human-readable summary of reasoning
    """
    open_directions: List[DiagnosticDirection] = field(default_factory=list)
    most_critical_observation: Optional[str] = None
    observation_rationale: Optional[str] = None
    reasoning_summary: str = ''

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'open_directions': [d.to_dict() for d in self.open_directions],
            'most_critical_observation': self.most_critical_observation,
            'observation_rationale': self.observation_rationale,
            'reasoning_summary': self.reasoning_summary,
        }


# Pre-defined diagnostic directions (initial set)
DIAGNOSTIC_DIRECTIONS_MAP = {
    # ILD diagnosis branches
    'uip_fibrotic_disease': {
        'clinical_entities': ['uip', 'ipf'],
        'discrimination_markers': ['honeycombing', 'traction_bronchiectasis', 'subpleural_basal'],
        'supporting_patterns': ['reticulation', 'bilateral', 'lower'],
        'conflicting_patterns': ['consolidation', 'ground_glass_dominant'],
    },
    'nsip_inflammatory': {
        'clinical_entities': ['nsip', 'nsip_ild'],
        'discrimination_markers': ['reticulation', 'ground_glass', 'subpleural_sparing'],
        'supporting_patterns': ['ground_glass', 'bilateral'],
        'conflicting_patterns': ['honeycombing', 'consolidation'],
    },
    'op_organizing_pneumonia': {
        'clinical_entities': ['organizing_pneumonia', 'op'],
        'discrimination_markers': ['consolidation', 'air_bronchogram', 'migration'],
        'supporting_patterns': ['consolidation', 'focal_multifocal'],
        'conflicting_patterns': ['honeycombing', 'traction_bronchiectasis'],
    },
    'hp_hypersensitivity': {
        'clinical_entities': ['hypersensitivity_pneumonitis', 'hp'],
        'discrimination_markers': ['air_trapping', 'centrilobular_nodules', 'mosaic_attenuation'],
        'supporting_patterns': ['ground_glass', 'upper_lobe'],
        'conflicting_patterns': ['honeycombing'],
    },
    'infection_acute': {
        'clinical_entities': ['bacterial_pneumonia', 'viral_pneumonia', 'fungal_infection'],
        'discrimination_markers': ['tree_in_bud', 'consolidation', 'pleural_effusion'],
        'supporting_patterns': ['consolidation', 'unilateral'],
        'conflicting_patterns': ['honeycombing', 'bilateral_subpleural'],
    },
}
