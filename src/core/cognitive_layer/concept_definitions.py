"""
Concept Definitions for Lung CT Analysis (Phase 3: CONCEPT Layer)

10 core diagnostic concepts combining patterns, features, and context.
All definitions are declarative (no if/elif logic).
"""

from .types import (
    ConceptDefinition,
    ConceptEvidenceRequirement,
    ConceptCategory,
    EvidencePolarity,
)


# AIRWAY_CENTERED_PROCESS
# NOTE: Using tree_in_bud as primary required, centrilobular_nodules as supporting
# (Future: implement EvidenceGroupMode.ANY to make this explicit)
AIRWAY_CENTERED_PROCESS = ConceptDefinition(
    id="airway_centered_process",
    label="Airway-Centered Process",
    description="Small airway disease with centrilobular/airway distribution",
    category=ConceptCategory.AIRWAY_PROCESS,
    required_evidence=(
        ConceptEvidenceRequirement(
            source_id="tree_in_bud",
            source_type="PATTERN",
            weight=1.0,
            minimum_activation=0.5,
            critical=True,
            reason="Tree-in-bud pattern is hallmark of airway disease",
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="centrilobular_nodules",
            source_type="PATTERN",
            weight=0.9,
            minimum_activation=0.5,
            reason="Centrilobular distribution alternative indicator of airway disease",
        ),
        ConceptEvidenceRequirement(
            source_id="airway_centered_distribution",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
            reason="Airway-centered location supports diagnosis",
        ),
        ConceptEvidenceRequirement(
            source_id="bronchial_wall_thickening",
            source_type="FEATURE",
            weight=0.5,
            minimum_activation=0.3,
            reason="Airways inflammation indicated",
        ),
        ConceptEvidenceRequirement(
            source_id="mucus_impaction",
            source_type="FEATURE",
            weight=0.4,
            minimum_activation=0.2,
            reason="Airway obstruction evidence",
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="random_nodules",
            source_type="PATTERN",
            weight=0.7,
            minimum_activation=0.5,
            reason="Random distribution contradicts airway-centric disease",
        ),
        ConceptEvidenceRequirement(
            source_id="perilymphatic_nodules",
            source_type="PATTERN",
            weight=0.7,
            minimum_activation=0.5,
            reason="Perilymphatic distribution excludes airway-centric",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.70,  # Reduced from 0.80: only require tree_in_bud
)


# FIBROSING_INTERSTITIAL_PROCESS
FIBROSING_INTERSTITIAL_PROCESS = ConceptDefinition(
    id="fibrosing_interstitial_process",
    label="Fibrosing Interstitial Process",
    description="Progressive fibrosis with reticulation and architectural remodeling",
    category=ConceptCategory.INTERSTITIAL_PROCESS,
    required_evidence=(
        ConceptEvidenceRequirement(
            source_id="uip_pattern",
            source_type="PATTERN",
            weight=0.7,
            minimum_activation=0.5,
            critical=True,
            reason="UIP pattern indicates fibrosis",
        ),
        ConceptEvidenceRequirement(
            source_id="reticulation",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.5,
            critical=True,
            reason="Reticular opacities are essential for fibrosis",
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="traction_bronchiectasis",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.3,
            reason="TBE indicates significant fibrosis",
        ),
        ConceptEvidenceRequirement(
            source_id="honeycombing",
            source_type="FEATURE",
            weight=0.9,
            minimum_activation=0.2,
            reason="Honeycombing is hallmark of end-stage fibrosis",
        ),
        ConceptEvidenceRequirement(
            source_id="architectural_distortion",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
            reason="Architectural distortion indicates remodeling",
        ),
        ConceptEvidenceRequirement(
            source_id="subpleural_distribution",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.3,
            reason="Subpleural predominance typical of fibrosis",
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="ground_glass",
            source_type="PATTERN",
            weight=0.6,
            minimum_activation=0.6,
            polarity=EvidencePolarity.ABSENT,
            reason="Predominant GGO suggests acute/active, not chronic fibrosis",
        ),
        ConceptEvidenceRequirement(
            source_id="consolidation",
            source_type="PATTERN",
            weight=0.5,
            minimum_activation=0.6,
            polarity=EvidencePolarity.ABSENT,
            reason="Predominant consolidation suggests infection not fibrosis",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# ALVEOLAR_FILLING_PROCESS
ALVEOLAR_FILLING_PROCESS = ConceptDefinition(
    id="alveolar_filling_process",
    label="Alveolar Filling Process",
    description="Acute or subacute alveolar airspace disease",
    category=ConceptCategory.ALVEOLAR_PROCESS,
    required_evidence=(
        ConceptEvidenceRequirement(
            source_id="ground_glass",
            source_type="PATTERN",
            weight=0.6,
            minimum_activation=0.5,
            reason="Ground glass represents alveolar filling",
        ),
        ConceptEvidenceRequirement(
            source_id="consolidation",
            source_type="PATTERN",
            weight=0.6,
            minimum_activation=0.5,
            reason="Consolidation represents frank alveolar filling",
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="air_bronchogram",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.2,
            reason="Air bronchogram confirms airspace filling",
        ),
        ConceptEvidenceRequirement(
            source_id="bilateral_distribution",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.3,
            reason="Bilateral involvement common in acute disease",
        ),
        ConceptEvidenceRequirement(
            source_id="diffuse_distribution",
            source_type="FEATURE",
            weight=0.5,
            minimum_activation=0.3,
            reason="Diffuse pattern suggests systemic process",
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="tree_in_bud",
            source_type="PATTERN",
            weight=0.7,
            minimum_activation=0.5,
            reason="Tree-in-bud suggests small airway disease, not alveolar",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# SMALL_AIRWAY_OBSTRUCTION
SMALL_AIRWAY_OBSTRUCTION = ConceptDefinition(
    id="small_airway_obstruction",
    label="Small Airway Obstruction",
    description="Air trapping and mosaic attenuation from small airway disease",
    category=ConceptCategory.AIRWAY_PROCESS,
    required_evidence=(
        ConceptEvidenceRequirement(
            source_id="mosaic_attenuation",
            source_type="PATTERN",
            weight=1.0,
            minimum_activation=0.5,
            critical=True,
            reason="Mosaic attenuation is defining feature of air trapping",
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="air_trapping",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.2,
            reason="Air trapping confirmed on expiration",
        ),
        ConceptEvidenceRequirement(
            source_id="expiratory_persistence",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
            reason="Persistent mosaic indicates air trapping",
        ),
        ConceptEvidenceRequirement(
            source_id="centrilobular_nodules",
            source_type="PATTERN",
            weight=0.5,
            minimum_activation=0.3,
            reason="Centrilobular nodules often accompany small airway disease",
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="uip_pattern",
            source_type="PATTERN",
            weight=0.6,
            minimum_activation=0.6,
            reason="UIP pattern suggests fibrosis, not purely obstructive",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# HEMATOGENOUS_DISSEMINATION
HEMATOGENOUS_DISSEMINATION = ConceptDefinition(
    id="hematogenous_dissemination",
    label="Hematogenous Dissemination",
    description="Systemic/bloodborne spread with random nodule distribution",
    category=ConceptCategory.DISSEMINATION_PROCESS,
    required_evidence=(
        ConceptEvidenceRequirement(
            source_id="random_nodules",
            source_type="PATTERN",
            weight=1.0,
            minimum_activation=0.5,
            critical=True,
            reason="Random distribution is defining feature of hematogenous spread",
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="diffuse_bilateral_distribution",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.3,
            reason="Bilateral involvement indicates systemic process",
        ),
        ConceptEvidenceRequirement(
            source_id="lower_lobe_predominance",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.3,
            reason="Lower lobe blood flow causes predominance",
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="perilymphatic_nodules",
            source_type="PATTERN",
            weight=0.8,
            minimum_activation=0.5,
            reason="Perilymphatic distribution excludes random hematogenous pattern",
        ),
        ConceptEvidenceRequirement(
            source_id="airway_centered_distribution",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.5,
            polarity=EvidencePolarity.PRESENT,
            reason="Airway-centered distribution contradicts hematogenous spread",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# PERILYMPHATIC_DISSEMINATION
PERILYMPHATIC_DISSEMINATION = ConceptDefinition(
    id="perilymphatic_dissemination",
    label="Perilymphatic Dissemination",
    description="Lymphatic spread with perilymphatic nodule distribution",
    category=ConceptCategory.DISSEMINATION_PROCESS,
    required_evidence=(
        ConceptEvidenceRequirement(
            source_id="perilymphatic_nodules",
            source_type="PATTERN",
            weight=1.0,
            minimum_activation=0.5,
            critical=True,
            reason="Perilymphatic distribution defines lymphatic spread",
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="pleural_surface_involvement",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.2,
            reason="Pleural involvement typical of lymphatic disease",
        ),
        ConceptEvidenceRequirement(
            source_id="fissural_involvement",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.2,
            reason="Fissural involvement indicates lymphatic tracking",
        ),
        ConceptEvidenceRequirement(
            source_id="peribronchovascular_distribution",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.3,
            reason="Vascular tracking typical of lymphatic disease",
        ),
        ConceptEvidenceRequirement(
            source_id="septal_distribution",
            source_type="FEATURE",
            weight=0.5,
            minimum_activation=0.2,
            reason="Septal involvement indicates lymphatic involvement",
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="random_nodules",
            source_type="PATTERN",
            weight=0.8,
            minimum_activation=0.5,
            reason="Random distribution contradicts perilymphatic pattern",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# ACUTE_DIFFUSE_LUNG_INJURY
ACUTE_DIFFUSE_LUNG_INJURY = ConceptDefinition(
    id="acute_diffuse_lung_injury",
    label="Acute Diffuse Lung Injury",
    description="Acute bilateral diffuse alveolar or interstitial involvement",
    category=ConceptCategory.TEMPORAL_PROCESS,
    required_evidence=(
        ConceptEvidenceRequirement(
            source_id="bilateral_distribution",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.5,
            critical=True,
            reason="Bilateral involvement essential for ARDS-like injury",
        ),
        ConceptEvidenceRequirement(
            source_id="ground_glass",
            source_type="PATTERN",
            weight=0.6,
            minimum_activation=0.4,
            reason="Ground glass or consolidation indicates acute injury",
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="crazy_paving",
            source_type="PATTERN",
            weight=0.8,
            minimum_activation=0.3,
            reason="Crazy paving pattern typical of acute interstitial pneumonia",
        ),
        ConceptEvidenceRequirement(
            source_id="diffuse_distribution",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
            reason="Diffuse involvement indicates acute systemic process",
        ),
        ConceptEvidenceRequirement(
            source_id="dependent_consolidation",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.2,
            reason="Dependent consolidation from gravity-dependent edema",
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="uip_pattern",
            source_type="PATTERN",
            weight=0.7,
            minimum_activation=0.7,
            reason="Chronic UIP pattern contradicts acute injury",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# ORGANIZING_INFLAMMATORY_PROCESS
ORGANIZING_INFLAMMATORY_PROCESS = ConceptDefinition(
    id="organizing_inflammatory_process",
    label="Organizing Inflammatory Process",
    description="Post-inflammatory or organizing pneumonia pattern",
    category=ConceptCategory.PATHOPHYSIOLOGIC_PROCESS,
    required_evidence=(
        ConceptEvidenceRequirement(
            source_id="organizing_pneumonia",
            source_type="PATTERN",
            weight=1.0,
            minimum_activation=0.5,
            critical=True,
            reason="Organizing pneumonia pattern defines inflammatory response",
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="reverse_halo",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.2,
            reason="Reverse halo sign pathognomonic for organizing pneumonia",
        ),
        ConceptEvidenceRequirement(
            source_id="perilobular_opacities",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
            reason="Perilobular pattern typical of organizing pneumonia",
        ),
        ConceptEvidenceRequirement(
            source_id="migratory_opacities",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.3,
            reason="Migration over time suggests organizing process",
        ),
        ConceptEvidenceRequirement(
            source_id="bilateral_multifocal_distribution",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.3,
            reason="Multifocal pattern typical of organizing pneumonia",
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="random_micronodules",
            source_type="PATTERN",
            weight=0.7,
            minimum_activation=0.5,
            reason="Micronodular pattern suggests different diagnosis",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# CAVITATING_DESTRUCTIVE_PROCESS
CAVITATING_DESTRUCTIVE_PROCESS = ConceptDefinition(
    id="cavitating_destructive_process",
    label="Cavitating Destructive Process",
    description="Tissue destruction with cavitation",
    category=ConceptCategory.PATHOPHYSIOLOGIC_PROCESS,
    required_evidence=(
        ConceptEvidenceRequirement(
            source_id="cavitation",
            source_type="FEATURE",
            weight=1.0,
            minimum_activation=0.6,
            critical=True,
            reason="Cavitation is defining feature of destructive process",
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="thick_walled_cavity",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.3,
            reason="Thick-walled cavity indicates active disease",
        ),
        ConceptEvidenceRequirement(
            source_id="surrounding_consolidation",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
            reason="Surrounding consolidation suggests active process",
        ),
        ConceptEvidenceRequirement(
            source_id="multiple_cavitary_nodules",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
            reason="Multiple cavities indicate disseminated disease",
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="thin_walled_cyst",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.6,
            polarity=EvidencePolarity.PRESENT,
            reason="Simple thin-walled cyst is stable/benign, not destructive",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


# CHRONIC_EMPHYSEMATOUS_PROCESS
CHRONIC_EMPHYSEMATOUS_PROCESS = ConceptDefinition(
    id="chronic_emphysematous_process",
    label="Chronic Emphysematous Process",
    description="Chronic obstructive emphysema with air trapping",
    category=ConceptCategory.CHRONIC_DISEASE_PROCESS,
    required_evidence=(
        ConceptEvidenceRequirement(
            source_id="emphysema",
            source_type="FEATURE",
            weight=1.0,
            minimum_activation=0.5,
            critical=True,
            reason="Emphysematous changes are defining feature",
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="low_attenuation",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.3,
            reason="Decreased attenuation indicates emphysema",
        ),
        ConceptEvidenceRequirement(
            source_id="vascular_pruning",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
            reason="Reduced vascular caliber indicates emphysema",
        ),
        ConceptEvidenceRequirement(
            source_id="hyperinflation",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
            reason="Hyperinflation indicates air trapping",
        ),
        ConceptEvidenceRequirement(
            source_id="bullae",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.2,
            reason="Large bullae indicate severe emphysema",
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="ground_glass",
            source_type="PATTERN",
            weight=0.7,
            minimum_activation=0.6,
            polarity=EvidencePolarity.PRESENT,
            reason="Acute ground glass contradicts chronic emphysema",
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.80,
)


def get_default_concept_registry() -> dict:
    """Get built-in concepts for lung CT analysis"""
    return {
        concept.id: concept
        for concept in [
            AIRWAY_CENTERED_PROCESS,
            FIBROSING_INTERSTITIAL_PROCESS,
            ALVEOLAR_FILLING_PROCESS,
            SMALL_AIRWAY_OBSTRUCTION,
            HEMATOGENOUS_DISSEMINATION,
            PERILYMPHATIC_DISSEMINATION,
            ACUTE_DIFFUSE_LUNG_INJURY,
            ORGANIZING_INFLAMMATORY_PROCESS,
            CAVITATING_DESTRUCTIVE_PROCESS,
            CHRONIC_EMPHYSEMATOUS_PROCESS,
        ]
    }
