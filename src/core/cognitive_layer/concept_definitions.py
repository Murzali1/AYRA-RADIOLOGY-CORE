"""
Concept Definitions for Lung CT Analysis (Phase 3A-B Extended)

All 10 diagnostic concepts using group-based evidence (ANY/ALL/AT_LEAST).
Supports nested/composite groups for complex logical combinations.
All definitions are declarative (no if/elif logic).
"""

from .types import (
    ConceptDefinition,
    ConceptEvidenceRequirement,
    ConceptEvidenceGroup,
    ConceptCategory,
    EvidencePolarity,
    EvidenceGroupMode,
)


# ========== 1. AIRWAY_CENTERED_PROCESS ==========

AIRWAY_CENTERED_PROCESS = ConceptDefinition(
    id="airway_centered_process",
    label="Airway-Centered Process",
    description="Small airway disease with centrilobular/airway distribution",
    category=ConceptCategory.AIRWAY_PROCESS,
    required_evidence=(),
    required_groups=(
        ConceptEvidenceGroup(
            id="airway_markers",
            mode=EvidenceGroupMode.ANY,
            minimum_matches=1,
            critical=True,
            weight=1.0,
            reason="Either tree-in-bud OR centrilobular nodules required",
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="tree_in_bud",
                    source_type="PATTERN",
                    weight=1.0,
                    minimum_activation=0.5,
                    critical=True,
                ),
                ConceptEvidenceRequirement(
                    source_id="centrilobular_nodules",
                    source_type="PATTERN",
                    weight=0.9,
                    minimum_activation=0.5,
                ),
            ),
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="airway_centered_distribution",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
        ),
        ConceptEvidenceRequirement(
            source_id="bronchial_wall_thickening",
            source_type="FEATURE",
            weight=0.5,
            minimum_activation=0.3,
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="random_nodules",
            source_type="PATTERN",
            weight=0.7,
            minimum_activation=0.5,
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=1.0,
)


# ========== 2. ALVEOLAR_FILLING_PROCESS ==========

ALVEOLAR_FILLING_PROCESS = ConceptDefinition(
    id="alveolar_filling_process",
    label="Alveolar Filling Process",
    description="Acute or subacute alveolar airspace disease",
    category=ConceptCategory.ALVEOLAR_PROCESS,
    required_evidence=(),
    required_groups=(
        ConceptEvidenceGroup(
            id="alveolar_opacities",
            mode=EvidenceGroupMode.ANY,
            minimum_matches=1,
            critical=True,
            weight=1.0,
            reason="Either ground glass OR consolidation required",
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="ground_glass",
                    source_type="PATTERN",
                    weight=0.6,
                    minimum_activation=0.5,
                ),
                ConceptEvidenceRequirement(
                    source_id="consolidation",
                    source_type="PATTERN",
                    weight=0.6,
                    minimum_activation=0.5,
                ),
            ),
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="air_bronchogram",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.2,
        ),
        ConceptEvidenceRequirement(
            source_id="bilateral_distribution",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.3,
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="tree_in_bud",
            source_type="PATTERN",
            weight=0.7,
            minimum_activation=0.5,
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=1.0,
)


# ========== 3. FIBROSING_INTERSTITIAL_PROCESS ==========

FIBROSING_INTERSTITIAL_PROCESS = ConceptDefinition(
    id="fibrosing_interstitial_process",
    label="Fibrosing Interstitial Process",
    description="Progressive fibrosis with reticulation and architectural remodeling",
    category=ConceptCategory.INTERSTITIAL_PROCESS,
    required_evidence=(),
    required_groups=(
        ConceptEvidenceGroup(
            id="fibrosis_uip_pattern",
            mode=EvidenceGroupMode.ALL,
            minimum_matches=1,
            critical=False,
            weight=0.7,
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="uip_pattern",
                    source_type="PATTERN",
                    weight=1.0,
                    minimum_activation=0.5,
                    critical=True,
                ),
            ),
        ),
        ConceptEvidenceGroup(
            id="fibrosis_reticulation_distortion",
            mode=EvidenceGroupMode.ALL,
            minimum_matches=2,
            critical=False,
            weight=0.9,
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="reticulation",
                    source_type="FEATURE",
                    weight=0.6,
                    minimum_activation=0.5,
                    critical=True,
                ),
                ConceptEvidenceRequirement(
                    source_id="architectural_distortion",
                    source_type="FEATURE",
                    weight=0.7,
                    minimum_activation=0.3,
                ),
            ),
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="traction_bronchiectasis",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.3,
        ),
        ConceptEvidenceRequirement(
            source_id="honeycombing",
            source_type="FEATURE",
            weight=0.9,
            minimum_activation=0.2,
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="ground_glass",
            source_type="PATTERN",
            weight=0.6,
            minimum_activation=0.6,
            polarity=EvidencePolarity.ABSENT,
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=0.50,
)


# ========== 4. SMALL_AIRWAY_OBSTRUCTION ==========

SMALL_AIRWAY_OBSTRUCTION = ConceptDefinition(
    id="small_airway_obstruction",
    label="Small Airway Obstruction",
    description="Air trapping and mosaic attenuation from small airway disease",
    category=ConceptCategory.AIRWAY_PROCESS,
    required_evidence=(),
    required_groups=(
        ConceptEvidenceGroup(
            id="obstruction_markers",
            mode=EvidenceGroupMode.ANY,
            minimum_matches=1,
            critical=True,
            weight=1.0,
            reason="Either mosaic attenuation OR air trapping required",
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="mosaic_attenuation",
                    source_type="PATTERN",
                    weight=1.0,
                    minimum_activation=0.5,
                    critical=True,
                ),
                ConceptEvidenceRequirement(
                    source_id="air_trapping",
                    source_type="FEATURE",
                    weight=0.8,
                    minimum_activation=0.2,
                ),
            ),
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="expiratory_persistence",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
        ),
        ConceptEvidenceRequirement(
            source_id="centrilobular_nodules",
            source_type="PATTERN",
            weight=0.5,
            minimum_activation=0.3,
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="uip_pattern",
            source_type="PATTERN",
            weight=0.6,
            minimum_activation=0.6,
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=1.0,
)


# ========== 5. HEMATOGENOUS_DISSEMINATION ==========

HEMATOGENOUS_DISSEMINATION = ConceptDefinition(
    id="hematogenous_dissemination",
    label="Hematogenous Dissemination",
    description="Systemic/bloodborne spread with random nodule distribution",
    category=ConceptCategory.DISSEMINATION_PROCESS,
    required_evidence=(),
    required_groups=(
        ConceptEvidenceGroup(
            id="hematogenous_marker",
            mode=EvidenceGroupMode.ALL,
            minimum_matches=1,
            critical=True,
            weight=1.0,
            reason="Random nodule pattern defines hematogenous spread",
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="random_nodules",
                    source_type="PATTERN",
                    weight=1.0,
                    minimum_activation=0.5,
                    critical=True,
                ),
            ),
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="diffuse_bilateral_distribution",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.3,
        ),
        ConceptEvidenceRequirement(
            source_id="variable_nodule_size",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.3,
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="perilymphatic_nodules",
            source_type="PATTERN",
            weight=0.8,
            minimum_activation=0.5,
        ),
        ConceptEvidenceRequirement(
            source_id="airway_centered_distribution",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.5,
            polarity=EvidencePolarity.PRESENT,
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=1.0,
)


# ========== 6. PERILYMPHATIC_DISSEMINATION ==========

PERILYMPHATIC_DISSEMINATION = ConceptDefinition(
    id="perilymphatic_dissemination",
    label="Perilymphatic Dissemination",
    description="Lymphatic spread with perilymphatic nodule distribution",
    category=ConceptCategory.DISSEMINATION_PROCESS,
    required_evidence=(),
    required_groups=(
        ConceptEvidenceGroup(
            id="perilymphatic_marker",
            mode=EvidenceGroupMode.ALL,
            minimum_matches=1,
            critical=True,
            weight=1.0,
            reason="Perilymphatic nodule pattern defines lymphatic spread",
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="perilymphatic_nodules",
                    source_type="PATTERN",
                    weight=1.0,
                    minimum_activation=0.5,
                    critical=True,
                ),
            ),
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="fissural_involvement",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.2,
        ),
        ConceptEvidenceRequirement(
            source_id="pleural_surface_involvement",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.2,
        ),
        ConceptEvidenceRequirement(
            source_id="peribronchovascular_distribution",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.3,
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="random_nodules",
            source_type="PATTERN",
            weight=0.8,
            minimum_activation=0.5,
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=1.0,
)


# ========== 7. ACUTE_DIFFUSE_LUNG_INJURY ==========

ACUTE_DIFFUSE_LUNG_INJURY = ConceptDefinition(
    id="acute_diffuse_lung_injury",
    label="Acute Diffuse Lung Injury",
    description="Acute bilateral diffuse alveolar or interstitial involvement",
    category=ConceptCategory.TEMPORAL_PROCESS,
    required_evidence=(),
    required_groups=(
        ConceptEvidenceGroup(
            id="bilateral_context",
            mode=EvidenceGroupMode.ALL,
            minimum_matches=1,
            critical=True,
            weight=0.5,
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="bilateral_distribution",
                    source_type="FEATURE",
                    weight=1.0,
                    minimum_activation=0.5,
                    critical=True,
                ),
            ),
        ),
        ConceptEvidenceGroup(
            id="acute_alveolar_pattern",
            mode=EvidenceGroupMode.ANY,
            minimum_matches=1,
            critical=True,
            weight=0.5,
            reason="Acute bilateral injury requires bilateral + acute pattern",
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="ground_glass",
                    source_type="PATTERN",
                    weight=0.6,
                    minimum_activation=0.4,
                ),
                ConceptEvidenceRequirement(
                    source_id="consolidation",
                    source_type="PATTERN",
                    weight=0.6,
                    minimum_activation=0.4,
                ),
                ConceptEvidenceRequirement(
                    source_id="crazy_paving",
                    source_type="PATTERN",
                    weight=0.8,
                    minimum_activation=0.3,
                ),
            ),
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="diffuse_distribution",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
        ),
        ConceptEvidenceRequirement(
            source_id="dependent_consolidation",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.2,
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
    minimum_required_ratio=1.0,
)


# ========== 8. ORGANIZING_INFLAMMATORY_PROCESS ==========

ORGANIZING_INFLAMMATORY_PROCESS = ConceptDefinition(
    id="organizing_inflammatory_process",
    label="Organizing Inflammatory Process",
    description="Post-inflammatory or organizing pneumonia pattern",
    category=ConceptCategory.PATHOPHYSIOLOGIC_PROCESS,
    required_evidence=(),
    required_groups=(
        ConceptEvidenceGroup(
            id="organizing_pneumonia_marker",
            mode=EvidenceGroupMode.ALL,
            minimum_matches=1,
            critical=True,
            weight=1.0,
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="organizing_pneumonia",
                    source_type="PATTERN",
                    weight=1.0,
                    minimum_activation=0.5,
                    critical=True,
                ),
            ),
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="reverse_halo",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.2,
        ),
        ConceptEvidenceRequirement(
            source_id="perilobular_opacities",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
        ),
        ConceptEvidenceRequirement(
            source_id="peripheral_distribution",
            source_type="FEATURE",
            weight=0.6,
            minimum_activation=0.3,
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="random_nodules",
            source_type="PATTERN",
            weight=0.7,
            minimum_activation=0.5,
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=1.0,
)


# ========== 9. CAVITATING_DESTRUCTIVE_PROCESS ==========

CAVITATING_DESTRUCTIVE_PROCESS = ConceptDefinition(
    id="cavitating_destructive_process",
    label="Cavitating Destructive Process",
    description="Tissue destruction with cavitation",
    category=ConceptCategory.PATHOPHYSIOLOGIC_PROCESS,
    required_evidence=(),
    required_groups=(
        ConceptEvidenceGroup(
            id="cavitation_marker",
            mode=EvidenceGroupMode.ANY,
            minimum_matches=1,
            critical=True,
            weight=1.0,
            reason="Either cavitation OR thick-walled cavity required",
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="cavitation",
                    source_type="FEATURE",
                    weight=1.0,
                    minimum_activation=0.6,
                    critical=True,
                ),
                ConceptEvidenceRequirement(
                    source_id="thick_walled_cavity",
                    source_type="FEATURE",
                    weight=0.8,
                    minimum_activation=0.3,
                ),
            ),
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="surrounding_consolidation",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
        ),
        ConceptEvidenceRequirement(
            source_id="multiple_cavitary_nodules",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="thin_walled_cyst",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.6,
            polarity=EvidencePolarity.PRESENT,
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=1.0,
)


# ========== 10. CHRONIC_EMPHYSEMATOUS_PROCESS ==========

CHRONIC_EMPHYSEMATOUS_PROCESS = ConceptDefinition(
    id="chronic_emphysematous_process",
    label="Chronic Emphysematous Process",
    description="Chronic obstructive emphysema with air trapping",
    category=ConceptCategory.CHRONIC_DISEASE_PROCESS,
    required_evidence=(),
    required_groups=(
        ConceptEvidenceGroup(
            id="emphysema_marker",
            mode=EvidenceGroupMode.ALL,
            minimum_matches=1,
            critical=True,
            weight=1.0,
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="emphysema",
                    source_type="FEATURE",
                    weight=1.0,
                    minimum_activation=0.5,
                    critical=True,
                ),
            ),
        ),
    ),
    supporting_evidence=(
        ConceptEvidenceRequirement(
            source_id="low_attenuation",
            source_type="FEATURE",
            weight=0.8,
            minimum_activation=0.3,
        ),
        ConceptEvidenceRequirement(
            source_id="vascular_pruning",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
        ),
        ConceptEvidenceRequirement(
            source_id="hyperinflation",
            source_type="FEATURE",
            weight=0.7,
            minimum_activation=0.3,
        ),
    ),
    conflicting_evidence=(
        ConceptEvidenceRequirement(
            source_id="ground_glass",
            source_type="PATTERN",
            weight=0.7,
            minimum_activation=0.6,
            polarity=EvidencePolarity.PRESENT,
        ),
    ),
    minimum_active_score=0.75,
    minimum_probable_score=0.55,
    minimum_required_ratio=1.0,
)


def get_default_concept_registry() -> dict:
    """Get built-in concepts for lung CT analysis (Phase 3A-B Extended)"""
    concepts = [
        AIRWAY_CENTERED_PROCESS,
        ALVEOLAR_FILLING_PROCESS,
        FIBROSING_INTERSTITIAL_PROCESS,
        SMALL_AIRWAY_OBSTRUCTION,
        HEMATOGENOUS_DISSEMINATION,
        PERILYMPHATIC_DISSEMINATION,
        ACUTE_DIFFUSE_LUNG_INJURY,
        ORGANIZING_INFLAMMATORY_PROCESS,
        CAVITATING_DESTRUCTIVE_PROCESS,
        CHRONIC_EMPHYSEMATOUS_PROCESS,
    ]

    # Validate all concepts use group model
    for concept in concepts:
        if not concept.required_groups:
            raise ValueError(
                f"Concept {concept.id} does not use required_groups. "
                "All Phase 3A-B Extended concepts must use group-based evidence."
            )

    return {concept.id: concept for concept in concepts}
