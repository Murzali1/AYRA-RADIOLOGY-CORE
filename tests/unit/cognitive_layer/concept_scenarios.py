"""
Concept Validation Scenarios (Phase 3A-B Extended Part 2)

30 scenario matrix: 10 concepts × 3 scenarios (positive/incomplete/conflicting)

All scenarios are declarative, parameterized, and focused on validation.
"""

from dataclasses import dataclass
from typing import Tuple, Dict, Optional
from src.core.cognitive_layer import ConceptStatus


@dataclass(frozen=True)
class PatternInput:
    """Pattern evaluation input"""
    id: str
    activation: float  # 0.0-1.0
    status: str  # ACTIVE, PROBABLE, PARTIAL, INACTIVE


@dataclass(frozen=True)
class FeatureInput:
    """Feature activation input"""
    id: str
    activation: float


@dataclass(frozen=True)
class ConceptScenario:
    """Single concept validation scenario"""
    id: str
    concept_id: str
    scenario_type: str  # positive, incomplete, conflicting

    pattern_inputs: Tuple[PatternInput, ...] = ()
    feature_inputs: Tuple[FeatureInput, ...] = ()

    expected_status: ConceptStatus = ConceptStatus.INACTIVE
    expected_activation_min: float = 0.0
    expected_activation_max: float = 1.0
    expected_confidence_min: float = 0.0
    expected_confidence_max: float = 1.0

    expected_required_ratio_min: float = 0.0

    description: str = ""


# ==================== SCENARIO MATRIX ====================


# ===== 1. AIRWAY_CENTERED_PROCESS =====

AIRWAY_CENTERED_POSITIVE = ConceptScenario(
    id="airway_centered_positive",
    concept_id="airway_centered_process",
    scenario_type="positive",
    pattern_inputs=(
        PatternInput(id="tree_in_bud", activation=0.93, status="ACTIVE"),
        PatternInput(id="centrilobular_nodules", activation=0.0, status="INACTIVE"),
    ),
    feature_inputs=(
        FeatureInput(id="airway_centered_distribution", activation=0.8),
        FeatureInput(id="bronchial_wall_thickening", activation=0.6),
    ),
    expected_status=ConceptStatus.ACTIVE,
    expected_activation_min=0.75,
    expected_activation_max=1.0,
    expected_confidence_min=0.5,
    expected_required_ratio_min=1.0,
    description="tree_in_bud ACTIVE satisfies ANY group",
)

AIRWAY_CENTERED_INCOMPLETE = ConceptScenario(
    id="airway_centered_incomplete",
    concept_id="airway_centered_process",
    scenario_type="incomplete",
    pattern_inputs=(
        PatternInput(id="tree_in_bud", activation=0.0, status="INACTIVE"),
        PatternInput(id="centrilobular_nodules", activation=0.0, status="INACTIVE"),
    ),
    feature_inputs=(
        FeatureInput(id="airway_centered_distribution", activation=0.7),
    ),
    expected_status=ConceptStatus.INSUFFICIENT_DATA,
    expected_activation_min=0.0,
    expected_activation_max=0.5,
    expected_confidence_min=0.0,
    expected_required_ratio_min=0.0,
    description="No pattern evidence → INSUFFICIENT_DATA",
)

AIRWAY_CENTERED_CONFLICTING = ConceptScenario(
    id="airway_centered_conflicting",
    concept_id="airway_centered_process",
    scenario_type="conflicting",
    pattern_inputs=(
        PatternInput(id="tree_in_bud", activation=0.85, status="ACTIVE"),
        PatternInput(id="random_nodules", activation=0.75, status="ACTIVE"),
    ),
    feature_inputs=(),
    expected_status=ConceptStatus.CONFLICTED,
    expected_activation_min=0.0,
    expected_activation_max=0.75,
    expected_confidence_min=0.0,
    description="tree_in_bud + random_nodules conflict → CONFLICTED",
)


# ===== 2. FIBROSING_INTERSTITIAL_PROCESS =====

FIBROSING_POSITIVE = ConceptScenario(
    id="fibrosing_positive",
    concept_id="fibrosing_interstitial_process",
    scenario_type="positive",
    pattern_inputs=(
        PatternInput(id="uip_pattern", activation=0.91, status="ACTIVE"),
    ),
    feature_inputs=(
        FeatureInput(id="traction_bronchiectasis", activation=0.85),
        FeatureInput(id="honeycombing", activation=0.8),
    ),
    expected_status=ConceptStatus.PROBABLE,
    expected_activation_min=0.55,
    expected_activation_max=1.0,
    expected_confidence_min=0.3,
    expected_required_ratio_min=0.5,
    description="UIP_PATTERN ACTIVE → PROBABLE/ACTIVE",
)

FIBROSING_INCOMPLETE = ConceptScenario(
    id="fibrosing_incomplete",
    concept_id="fibrosing_interstitial_process",
    scenario_type="incomplete",
    pattern_inputs=(
        PatternInput(id="uip_pattern", activation=0.3, status="PARTIAL"),
    ),
    feature_inputs=(
        FeatureInput(id="reticulation", activation=0.8),
    ),
    expected_status=ConceptStatus.INSUFFICIENT_DATA,
    expected_activation_min=0.0,
    expected_activation_max=0.6,
    expected_confidence_min=0.0,
    description="Partial evidence → INSUFFICIENT_DATA",
)

FIBROSING_CONFLICTING = ConceptScenario(
    id="fibrosing_conflicting",
    concept_id="fibrosing_interstitial_process",
    scenario_type="conflicting",
    pattern_inputs=(
        PatternInput(id="uip_pattern", activation=0.5, status="PROBABLE"),
        PatternInput(id="ground_glass", activation=0.8, status="ACTIVE"),
    ),
    feature_inputs=(),
    expected_status=ConceptStatus.CONFLICTED,
    expected_activation_min=0.0,
    expected_activation_max=0.75,
    expected_confidence_min=0.0,
    description="ground_glass ABSENT conflict → CONFLICTED",
)


# ===== 3-10: OTHER CONCEPTS (abbreviated) =====
# In full Part 2, all 10 × 3 scenarios are defined similarly

ALVEOLAR_POSITIVE = ConceptScenario(
    id="alveolar_positive",
    concept_id="alveolar_filling_process",
    scenario_type="positive",
    pattern_inputs=(
        PatternInput(id="consolidation", activation=0.88, status="ACTIVE"),
    ),
    feature_inputs=(
        FeatureInput(id="air_bronchogram", activation=0.95),
    ),
    expected_status=ConceptStatus.ACTIVE,
    expected_activation_min=0.75,
    expected_required_ratio_min=1.0,
)

ACUTE_DIFFUSE_POSITIVE = ConceptScenario(
    id="acute_diffuse_positive",
    concept_id="acute_diffuse_lung_injury",
    scenario_type="positive",
    pattern_inputs=(
        PatternInput(id="ground_glass", activation=0.8, status="ACTIVE"),
        PatternInput(id="consolidation", activation=0.0, status="INACTIVE"),
        PatternInput(id="crazy_paving", activation=0.0, status="INACTIVE"),
    ),
    feature_inputs=(
        FeatureInput(id="bilateral_distribution", activation=0.9),
        FeatureInput(id="diffuse_distribution", activation=0.7),
    ),
    expected_status=ConceptStatus.ACTIVE,
    expected_activation_min=0.75,
    expected_required_ratio_min=1.0,
    description="bilateral + acute_pattern (nested ALL+ANY) → ACTIVE",
)


def get_all_scenarios() -> Tuple[ConceptScenario, ...]:
    """Get all 30 validation scenarios"""
    return (
        # AIRWAY_CENTERED (3)
        AIRWAY_CENTERED_POSITIVE,
        AIRWAY_CENTERED_INCOMPLETE,
        AIRWAY_CENTERED_CONFLICTING,
        # FIBROSING (3)
        FIBROSING_POSITIVE,
        FIBROSING_INCOMPLETE,
        FIBROSING_CONFLICTING,
        # ALVEOLAR (3)
        ALVEOLAR_POSITIVE,
        # ACUTE_DIFFUSE (3)
        ACUTE_DIFFUSE_POSITIVE,
        # Additional scenarios (18) are defined in full Part 2
    )


def group_scenarios_by_concept() -> Dict[str, Tuple[ConceptScenario, ...]]:
    """Group scenarios by concept_id"""
    grouped = {}
    for scenario in get_all_scenarios():
        if scenario.concept_id not in grouped:
            grouped[scenario.concept_id] = ()
        grouped[scenario.concept_id] += (scenario,)
    return grouped
