"""
Pattern Definitions for Lung CT Analysis (Phase B: PATTERN Layer)

Three reference patterns for B3 implementation:
- TREE_IN_BUD_PATTERN
- RANDOM_NODULE_PATTERN
- UIP_PATTERN
"""

from .types import PatternDefinition, PatternFeatureRequirement


# TREE_IN_BUD_PATTERN
TREE_IN_BUD_PATTERN = PatternDefinition(
    id="tree_in_bud",
    label="Tree-in-Bud Pattern",
    description="Centrilobular nodules with branching opacities suggesting small airway disease",
    required_features=(
        PatternFeatureRequirement(
            feature_id="centrilobular_nodules",
            weight=0.6,
            minimum_activation=0.5,
            critical=True,
            required_distribution="centrilobular",
            reason="Essential for tree-in-bud identification",
        ),
        PatternFeatureRequirement(
            feature_id="branching_opacities",
            weight=0.6,
            minimum_activation=0.5,
            critical=True,
            required_distribution="centrilobular",
            reason="Defines Y-shaped branching vessels",
        ),
    ),
    supporting_features=(
        PatternFeatureRequirement(
            feature_id="airway_centered_distribution",
            weight=0.8,
            minimum_activation=0.3,
            critical=False,
            reason="Airway-centric location increases confidence",
        ),
        PatternFeatureRequirement(
            feature_id="bronchial_wall_thickening",
            weight=0.4,
            minimum_activation=0.3,
            critical=False,
            reason="Suggests airway inflammation",
        ),
        PatternFeatureRequirement(
            feature_id="mucus_impaction",
            weight=0.4,
            minimum_activation=0.3,
            critical=False,
            reason="Indicates airway obstruction",
        ),
    ),
    conflicting_features=(
        PatternFeatureRequirement(
            feature_id="random_nodule_distribution",
            weight=0.7,
            minimum_activation=0.5,
            critical=False,
            reason="Random distribution contradicts airway-centric pattern",
        ),
        PatternFeatureRequirement(
            feature_id="perilymphatic_distribution",
            weight=0.7,
            minimum_activation=0.5,
            critical=False,
            reason="Perilymphatic distribution excludes airway-centric disease",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# RANDOM_NODULE_PATTERN
RANDOM_NODULE_PATTERN = PatternDefinition(
    id="random_nodules",
    label="Random Nodule Pattern",
    description="Multiple nodules without preferential distribution suggesting hematogenous spread",
    required_features=(
        PatternFeatureRequirement(
            feature_id="multiple_nodules",
            weight=0.7,
            minimum_activation=0.5,
            critical=True,
            reason="Multiple nodules are essential criterion",
        ),
        PatternFeatureRequirement(
            feature_id="random_distribution",
            weight=0.7,
            minimum_activation=0.5,
            critical=True,
            required_distribution="random",
            reason="Random (haphazard) distribution is defining feature",
        ),
    ),
    supporting_features=(
        PatternFeatureRequirement(
            feature_id="uniform_size_distribution",
            weight=0.5,
            minimum_activation=0.3,
            critical=False,
            reason="Uniform size suggests simultaneous seeding",
        ),
        PatternFeatureRequirement(
            feature_id="diffuse_bilateral_distribution",
            weight=0.6,
            minimum_activation=0.3,
            critical=False,
            reason="Bilateral involvement indicates systemic process",
        ),
        PatternFeatureRequirement(
            feature_id="pleural_surface_involvement",
            weight=0.4,
            minimum_activation=0.2,
            critical=False,
            reason="Pleural nodules common in hematogenous disease",
        ),
    ),
    conflicting_features=(
        PatternFeatureRequirement(
            feature_id="airway_centered_distribution",
            weight=0.7,
            minimum_activation=0.5,
            critical=False,
            reason="Airway-centric distribution excludes random pattern",
        ),
        PatternFeatureRequirement(
            feature_id="clear_perilymphatic_distribution",
            weight=0.7,
            minimum_activation=0.5,
            critical=False,
            reason="Perilymphatic distribution contradicts random pattern",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# UIP_PATTERN
UIP_PATTERN = PatternDefinition(
    id="uip_pattern",
    label="UIP (Usual Interstitial Pneumonia) Pattern",
    description="Morphological pattern with reticulation, traction bronchiectasis, and honeycombing",
    required_features=(
        PatternFeatureRequirement(
            feature_id="reticulation",
            weight=0.7,
            minimum_activation=0.5,
            critical=True,
            reason="Reticular opacities are foundational UIP feature",
        ),
        PatternFeatureRequirement(
            feature_id="subpleural_distribution",
            weight=0.7,
            minimum_activation=0.5,
            critical=True,
            required_location="subpleural",
            reason="Subpleural predominance is mandatory for UIP",
        ),
        PatternFeatureRequirement(
            feature_id="basal_predominance",
            weight=0.6,
            minimum_activation=0.5,
            critical=True,
            required_location="basal",
            reason="Lower lobe predominance defines UIP distribution",
        ),
    ),
    supporting_features=(
        PatternFeatureRequirement(
            feature_id="traction_bronchiectasis",
            weight=0.8,
            minimum_activation=0.3,
            critical=False,
            reason="TBE strongly indicates IPF-like disease",
        ),
        PatternFeatureRequirement(
            feature_id="honeycombing",
            weight=0.9,
            minimum_activation=0.2,
            critical=False,
            reason="Honeycombing is hallmark of end-stage fibrosis",
        ),
        PatternFeatureRequirement(
            feature_id="architectural_distortion",
            weight=0.7,
            minimum_activation=0.3,
            critical=False,
            reason="Distorted architecture indicates significant remodeling",
        ),
    ),
    conflicting_features=(
        PatternFeatureRequirement(
            feature_id="predominant_ground_glass",
            weight=0.6,
            minimum_activation=0.6,
            critical=False,
            reason="Predominant GGO suggests acute/active disease, not UIP",
        ),
        PatternFeatureRequirement(
            feature_id="profuse_micronodules",
            weight=0.7,
            minimum_activation=0.5,
            critical=False,
            reason="Micronodular pattern suggests different diagnosis",
        ),
        PatternFeatureRequirement(
            feature_id="extensive_consolidation",
            weight=0.6,
            minimum_activation=0.6,
            critical=False,
            reason="Widespread consolidation suggests infection/pneumonia",
        ),
        PatternFeatureRequirement(
            feature_id="marked_upper_lobe_predominance",
            weight=0.5,
            minimum_activation=0.6,
            critical=False,
            required_location="upper_lobe",
            reason="Upper lobe disease contradicts UIP pattern",
        ),
        PatternFeatureRequirement(
            feature_id="peribronchovascular_predominance",
            weight=0.5,
            minimum_activation=0.5,
            critical=False,
            reason="Peribronchovascular distribution contradicts UIP",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.85,
)


def get_default_pattern_registry() -> dict:
    """Get built-in patterns for lung CT analysis"""
    return {
        pattern.id: pattern
        for pattern in [
            TREE_IN_BUD_PATTERN,
            RANDOM_NODULE_PATTERN,
            UIP_PATTERN,
        ]
    }
