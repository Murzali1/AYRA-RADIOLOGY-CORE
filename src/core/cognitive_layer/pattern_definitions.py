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


# GROUND_GLASS_PATTERN
GROUND_GLASS_PATTERN = PatternDefinition(
    id="ground_glass",
    label="Ground Glass Opacity Pattern",
    description="Bilateral hazy opacities suggesting interstitial involvement",
    required_features=(
        PatternFeatureRequirement(
            feature_id="ground_glass_opacity",
            weight=1.0,
            minimum_activation=0.5,
            critical=True,
            reason="Ground glass opacity is essential criterion",
        ),
    ),
    supporting_features=(
        PatternFeatureRequirement(
            feature_id="bilateral_distribution",
            weight=0.6,
            minimum_activation=0.3,
            critical=False,
            reason="Bilateral involvement suggests systemic process",
        ),
        PatternFeatureRequirement(
            feature_id="diffuse_distribution",
            weight=0.5,
            minimum_activation=0.3,
            critical=False,
            reason="Diffuse pattern common in acute/viral pneumonia",
        ),
        PatternFeatureRequirement(
            feature_id="peripheral_distribution",
            weight=0.4,
            minimum_activation=0.2,
            critical=False,
            reason="Peripheral predominance common in viral/organizing pneumonia",
        ),
    ),
    conflicting_features=(
        PatternFeatureRequirement(
            feature_id="complete_airspace_replacement",
            weight=0.8,
            minimum_activation=0.6,
            critical=False,
            reason="Dense consolidation contradicts pure ground glass",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# CONSOLIDATION_PATTERN
CONSOLIDATION_PATTERN = PatternDefinition(
    id="consolidation",
    label="Consolidation Pattern",
    description="Dense opacification with airway bronchograms suggesting airspace disease",
    required_features=(
        PatternFeatureRequirement(
            feature_id="consolidation",
            weight=1.0,
            minimum_activation=0.5,
            critical=True,
            reason="Consolidation is defining feature",
        ),
    ),
    supporting_features=(
        PatternFeatureRequirement(
            feature_id="air_bronchogram",
            weight=0.8,
            minimum_activation=0.2,
            critical=False,
            reason="Air bronchograms indicate preserved airways",
        ),
        PatternFeatureRequirement(
            feature_id="segmental_distribution",
            weight=0.6,
            minimum_activation=0.3,
            critical=False,
            reason="Segmental pattern suggests infection or infarction",
        ),
        PatternFeatureRequirement(
            feature_id="lobar_distribution",
            weight=0.6,
            minimum_activation=0.3,
            critical=False,
            reason="Lobar consolidation typical of bacterial pneumonia",
        ),
    ),
    conflicting_features=(
        PatternFeatureRequirement(
            feature_id="purely_ground_glass_without_dense_component",
            weight=0.7,
            minimum_activation=0.5,
            critical=False,
            reason="Pure ground glass without consolidation contradicts diagnosis",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# CRAZY_PAVING_PATTERN
CRAZY_PAVING_PATTERN = PatternDefinition(
    id="crazy_paving",
    label="Crazy Paving Pattern",
    description="Ground glass with superimposed interlobular septal thickening",
    required_features=(
        PatternFeatureRequirement(
            feature_id="ground_glass_opacity",
            weight=0.6,
            minimum_activation=0.5,
            critical=True,
            reason="Ground glass component is mandatory",
        ),
        PatternFeatureRequirement(
            feature_id="interlobular_septal_thickening",
            weight=0.6,
            minimum_activation=0.5,
            critical=True,
            reason="Septal thickening creates 'crazy paving' appearance",
        ),
    ),
    supporting_features=(
        PatternFeatureRequirement(
            feature_id="intralobular_lines",
            weight=0.5,
            minimum_activation=0.3,
            critical=False,
            reason="Intralobular reticulation adds to pattern",
        ),
        PatternFeatureRequirement(
            feature_id="bilateral_distribution",
            weight=0.5,
            minimum_activation=0.3,
            critical=False,
            reason="Bilateral involvement common in acute interstitial pneumonia",
        ),
    ),
    conflicting_features=(
        PatternFeatureRequirement(
            feature_id="isolated_solid_nodule",
            weight=0.7,
            minimum_activation=0.5,
            critical=False,
            reason="Isolated nodule contradicts diffuse crazy paving",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# CENTRILOBULAR_NODULE_PATTERN
CENTRILOBULAR_NODULE_PATTERN = PatternDefinition(
    id="centrilobular_nodules",
    label="Centrilobular Nodule Pattern",
    description="Small nodules in centrilobular distribution suggesting small airway disease",
    required_features=(
        PatternFeatureRequirement(
            feature_id="small_nodules",
            weight=0.6,
            minimum_activation=0.5,
            critical=True,
            reason="Small nodules (1-5mm) are essential criterion",
        ),
        PatternFeatureRequirement(
            feature_id="centrilobular_distribution",
            weight=0.6,
            minimum_activation=0.5,
            critical=True,
            required_distribution="centrilobular",
            reason="Centrilobular location defines pattern",
        ),
    ),
    supporting_features=(
        PatternFeatureRequirement(
            feature_id="airway_centered_distribution",
            weight=0.7,
            minimum_activation=0.3,
            critical=False,
            reason="Airway-centric location strongly supports diagnosis",
        ),
        PatternFeatureRequirement(
            feature_id="bronchial_wall_thickening",
            weight=0.5,
            minimum_activation=0.3,
            critical=False,
            reason="Airway inflammation indicated by wall thickening",
        ),
    ),
    conflicting_features=(
        PatternFeatureRequirement(
            feature_id="random_distribution",
            weight=0.7,
            minimum_activation=0.5,
            critical=False,
            reason="Random distribution contradicts centrilobular pattern",
        ),
        PatternFeatureRequirement(
            feature_id="perilymphatic_distribution",
            weight=0.7,
            minimum_activation=0.5,
            critical=False,
            reason="Perilymphatic location excludes centrilobular disease",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# PERILYMPHATIC_NODULE_PATTERN
PERILYMPHATIC_NODULE_PATTERN = PatternDefinition(
    id="perilymphatic_nodules",
    label="Perilymphatic Nodule Pattern",
    description="Nodules distributed along pleura and bronchovascular structures",
    required_features=(
        PatternFeatureRequirement(
            feature_id="multiple_nodules",
            weight=0.6,
            minimum_activation=0.5,
            critical=True,
            reason="Multiple nodules are essential",
        ),
        PatternFeatureRequirement(
            feature_id="perilymphatic_distribution",
            weight=0.7,
            minimum_activation=0.5,
            critical=True,
            required_distribution="perilymphatic",
            reason="Perilymphatic distribution is defining feature",
        ),
    ),
    supporting_features=(
        PatternFeatureRequirement(
            feature_id="pleural_surface_involvement",
            weight=0.7,
            minimum_activation=0.2,
            critical=False,
            reason="Pleural nodules characteristic of sarcoidosis",
        ),
        PatternFeatureRequirement(
            feature_id="fissural_involvement",
            weight=0.6,
            minimum_activation=0.2,
            critical=False,
            reason="Fissural involvement typical of lymphangitic spread",
        ),
        PatternFeatureRequirement(
            feature_id="peribronchovascular_distribution",
            weight=0.6,
            minimum_activation=0.3,
            critical=False,
            reason="Vascular tracking typical of sarcoidosis/lymphangitis",
        ),
        PatternFeatureRequirement(
            feature_id="septal_distribution",
            weight=0.5,
            minimum_activation=0.2,
            critical=False,
            reason="Septal involvement indicates lymphatic involvement",
        ),
    ),
    conflicting_features=(
        PatternFeatureRequirement(
            feature_id="pure_random_distribution",
            weight=0.7,
            minimum_activation=0.5,
            critical=False,
            reason="Purely random distribution contradicts perilymphatic",
        ),
        PatternFeatureRequirement(
            feature_id="pure_airway_centered_distribution",
            weight=0.7,
            minimum_activation=0.5,
            critical=False,
            reason="Purely airway-centered excludes perilymphatic pattern",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# MOSAIC_ATTENUATION_PATTERN
MOSAIC_ATTENUATION_PATTERN = PatternDefinition(
    id="mosaic_attenuation",
    label="Mosaic Attenuation Pattern",
    description="Patchwork of regions with different attenuation suggesting air trapping",
    required_features=(
        PatternFeatureRequirement(
            feature_id="mosaic_attenuation",
            weight=1.0,
            minimum_activation=0.5,
            critical=True,
            reason="Mosaic pattern is defining feature",
        ),
    ),
    supporting_features=(
        PatternFeatureRequirement(
            feature_id="regional_vessel_caliber_difference",
            weight=0.7,
            minimum_activation=0.3,
            critical=False,
            reason="Vessel size differences indicate regional perfusion mismatch",
        ),
        PatternFeatureRequirement(
            feature_id="air_trapping",
            weight=0.8,
            minimum_activation=0.2,
            critical=False,
            reason="Air trapping on expiration confirms small airway disease",
        ),
        PatternFeatureRequirement(
            feature_id="expiratory_persistence",
            weight=0.7,
            minimum_activation=0.3,
            critical=False,
            reason="Persistent mosaic on expiration indicates air trapping",
        ),
    ),
    conflicting_features=(
        PatternFeatureRequirement(
            feature_id="uniform_parenchymal_attenuation",
            weight=0.8,
            minimum_activation=0.6,
            critical=False,
            reason="Uniform attenuation contradicts mosaic appearance",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# ORGANIZING_PNEUMONIA_PATTERN
ORGANIZING_PNEUMONIA_PATTERN = PatternDefinition(
    id="organizing_pneumonia",
    label="Organizing Pneumonia Pattern",
    description="Migratory consolidations with peribronchovascular/peripheral distribution",
    required_features=(
        PatternFeatureRequirement(
            feature_id="consolidation_or_ground_glass",
            weight=1.0,
            minimum_activation=0.5,
            critical=True,
            reason="Consolidation or ground glass is essential",
        ),
        PatternFeatureRequirement(
            feature_id="peripheral_or_peribronchovascular_distribution",
            weight=0.8,
            minimum_activation=0.5,
            critical=True,
            required_distribution="peripheral",
            reason="Characteristic distribution for organizing pneumonia",
        ),
    ),
    supporting_features=(
        PatternFeatureRequirement(
            feature_id="perilobular_opacities",
            weight=0.7,
            minimum_activation=0.3,
            critical=False,
            reason="Perilobular pattern typical of organizing pneumonia",
        ),
        PatternFeatureRequirement(
            feature_id="reverse_halo",
            weight=0.8,
            minimum_activation=0.2,
            critical=False,
            reason="Reverse halo sign characteristic of organizing pneumonia",
        ),
        PatternFeatureRequirement(
            feature_id="migratory_opacities",
            weight=0.6,
            minimum_activation=0.3,
            critical=False,
            reason="Migration over time supports organizing pneumonia",
        ),
        PatternFeatureRequirement(
            feature_id="bilateral_multifocal_distribution",
            weight=0.6,
            minimum_activation=0.3,
            critical=False,
            reason="Bilateral multifocal pattern typical",
        ),
    ),
    conflicting_features=(
        PatternFeatureRequirement(
            feature_id="isolated_solid_nodule",
            weight=0.6,
            minimum_activation=0.5,
            critical=False,
            reason="Isolated nodule contradicts pneumonia pattern",
        ),
        PatternFeatureRequirement(
            feature_id="random_micronodules",
            weight=0.7,
            minimum_activation=0.5,
            critical=False,
            reason="Micronodular pattern contradicts organizing pneumonia",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


def get_default_pattern_registry() -> dict:
    """Get built-in patterns for lung CT analysis"""
    return {
        pattern.id: pattern
        for pattern in [
            TREE_IN_BUD_PATTERN,
            RANDOM_NODULE_PATTERN,
            UIP_PATTERN,
            GROUND_GLASS_PATTERN,
            CONSOLIDATION_PATTERN,
            CRAZY_PAVING_PATTERN,
            CENTRILOBULAR_NODULE_PATTERN,
            PERILYMPHATIC_NODULE_PATTERN,
            MOSAIC_ATTENUATION_PATTERN,
            ORGANIZING_PNEUMONIA_PATTERN,
        ]
    }
