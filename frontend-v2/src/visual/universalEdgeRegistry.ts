/**
 * UNIVERSAL EDGE REGISTRY
 *
 * Every clinical relationship must be represented as an explicit edge.
 *
 * No dynamic edge creation.
 * No guessing.
 * Only edges that exist in the knowledge graph.
 */

export interface UniversalEdge {
  id: string;
  source: string;
  target: string;
  weight: number;      // 0.0 - 1.0 (specificity/confidence)
  type: 'supports' | 'discriminates' | 'contradicts' | 'implies' | 'refutes';
  clinicalRationale: string;
}

export const UNIVERSAL_EDGE_REGISTRY: UniversalEdge[] = [
  // ============================================================
  // SHELL 1 → SHELL 2: Findings to Characteristics
  // ============================================================

  // Reticulation combinations
  {
    id: 'reticulation__implies__reticulation_with_traction',
    source: 'reticulation',
    target: 'reticulation_with_traction',
    weight: 0.7,
    type: 'implies',
    clinicalRationale: 'Reticulation often accompanied by traction'
  },
  {
    id: 'reticulation__implies__reticulation_no_traction',
    source: 'reticulation',
    target: 'reticulation_no_traction',
    weight: 0.3,
    type: 'implies',
    clinicalRationale: 'Reticulation can exist without traction'
  },
  {
    id: 'honeycombing__implies__reticulation_with_honeycombing',
    source: 'honeycombing',
    target: 'reticulation_with_honeycombing',
    weight: 0.85,
    type: 'implies',
    clinicalRationale: 'Honeycombing always involves reticulation'
  },
  {
    id: 'ground_glass__implies__ground_glass_with_traction',
    source: 'ground_glass',
    target: 'ground_glass_with_traction',
    weight: 0.6,
    type: 'implies',
    clinicalRationale: 'GGO with traction suggests fibrosis'
  },

  // Air bronchogram combinations
  {
    id: 'air_bronchogram__implies__consolidation_with_air_bronchogram',
    source: 'air_bronchogram',
    target: 'consolidation_with_air_bronchogram',
    weight: 0.9,
    type: 'implies',
    clinicalRationale: 'Air bronchogram present in consolidation'
  },

  // ============================================================
  // SHELL 1 → SHELL 3: Findings to Distribution
  // ============================================================

  {
    id: 'ground_glass__implies__bilateral_process',
    source: 'ground_glass',
    target: 'bilateral_process',
    weight: 0.4,
    type: 'implies',
    clinicalRationale: 'GGO can be bilateral'
  },
  {
    id: 'reticulation__implies__bilateral_process',
    source: 'reticulation',
    target: 'bilateral_process',
    weight: 0.7,
    type: 'implies',
    clinicalRationale: 'Reticulation typically bilateral'
  },
  {
    id: 'honeycombing__implies__basal_predominance',
    source: 'honeycombing',
    target: 'basal_predominance',
    weight: 0.8,
    type: 'implies',
    clinicalRationale: 'UIP typically basal-predominant'
  },

  // ============================================================
  // SHELL 2 → SHELL 3: Characteristics to Distribution
  // ============================================================

  {
    id: 'reticulation_with_traction__implies__diffuse_process',
    source: 'reticulation_with_traction',
    target: 'diffuse_process',
    weight: 0.75,
    type: 'implies',
    clinicalRationale: 'Traction involves fibrotic process'
  },

  // ============================================================
  // SHELL 3 → SHELL 4: Distribution to Location
  // ============================================================

  {
    id: 'basal_predominance__implies__right_lower_lobe',
    source: 'basal_predominance',
    target: 'right_lower_lobe',
    weight: 0.6,
    type: 'implies',
    clinicalRationale: 'Basal typically involves lower lobes'
  },
  {
    id: 'basal_predominance__implies__left_lower_lobe',
    source: 'basal_predominance',
    target: 'left_lower_lobe',
    weight: 0.6,
    type: 'implies',
    clinicalRationale: 'Basal typically involves lower lobes'
  },

  // ============================================================
  // SHELL 1 → SHELL 5: Findings to Diagnoses
  // ============================================================

  // Ground Glass → Diagnoses
  {
    id: 'ground_glass__supports__viral_pneumonia',
    source: 'ground_glass',
    target: 'viral_pneumonia',
    weight: 0.75,
    type: 'supports',
    clinicalRationale: 'GGO typical pattern for viral pneumonia'
  },
  {
    id: 'ground_glass__supports__nsip_pattern',
    source: 'ground_glass',
    target: 'nsip_pattern',
    weight: 0.70,
    type: 'supports',
    clinicalRationale: 'GGO predominance characteristic of NSIP'
  },
  {
    id: 'ground_glass__supports__uip_pattern',
    source: 'ground_glass',
    target: 'uip_pattern',
    weight: 0.25,
    type: 'supports',
    clinicalRationale: 'GGO less typical but can occur in UIP'
  },
  {
    id: 'ground_glass__supports__covid_19',
    source: 'ground_glass',
    target: 'covid_19',
    weight: 0.60,
    type: 'supports',
    clinicalRationale: 'COVID-19 typically presents with GGO'
  },

  // Consolidation → Diagnoses
  {
    id: 'consolidation__supports__organizing_pneumonia',
    source: 'consolidation',
    target: 'organizing_pneumonia',
    weight: 0.95,
    type: 'supports',
    clinicalRationale: 'Consolidation hallmark of OP'
  },
  {
    id: 'consolidation__supports__bacterial_pneumonia',
    source: 'consolidation',
    target: 'bacterial_pneumonia',
    weight: 0.85,
    type: 'supports',
    clinicalRationale: 'Classic bacterial pneumonia pattern'
  },
  {
    id: 'consolidation__supports__viral_pneumonia',
    source: 'consolidation',
    target: 'viral_pneumonia',
    weight: 0.50,
    type: 'supports',
    clinicalRationale: 'Consolidation less specific for viral'
  },

  // Air Bronchogram → Diagnoses
  {
    id: 'air_bronchogram__supports__organizing_pneumonia',
    source: 'air_bronchogram',
    target: 'organizing_pneumonia',
    weight: 0.90,
    type: 'supports',
    clinicalRationale: 'Air bronchograms pathognomonic for OP'
  },
  {
    id: 'air_bronchogram__supports__bacterial_pneumonia',
    source: 'air_bronchogram',
    target: 'bacterial_pneumonia',
    weight: 0.80,
    type: 'supports',
    clinicalRationale: 'Patent airways in consolidation'
  },

  // Honeycombing → Diagnoses
  {
    id: 'honeycombing__supports__uip_pattern',
    source: 'honeycombing',
    target: 'uip_pattern',
    weight: 0.95,
    type: 'supports',
    clinicalRationale: 'Honeycombing pathognomonic for UIP'
  },

  // Reticulation → Diagnoses
  {
    id: 'reticulation__supports__uip_pattern',
    source: 'reticulation',
    target: 'uip_pattern',
    weight: 0.85,
    type: 'supports',
    clinicalRationale: 'Reticulation key pattern in UIP'
  },
  {
    id: 'reticulation__supports__nsip_pattern',
    source: 'reticulation',
    target: 'nsip_pattern',
    weight: 0.70,
    type: 'supports',
    clinicalRationale: 'Reticulation present but less than UIP'
  },

  // Traction Bronchiectasis → Diagnoses
  {
    id: 'traction_bronchiectasis__supports__uip_pattern',
    source: 'traction_bronchiectasis',
    target: 'uip_pattern',
    weight: 0.90,
    type: 'supports',
    clinicalRationale: 'Traction indicates fibrosis'
  },
  {
    id: 'traction_bronchiectasis__supports__nsip_pattern',
    source: 'traction_bronchiectasis',
    target: 'nsip_pattern',
    weight: 0.75,
    type: 'supports',
    clinicalRationale: 'Traction also seen in NSIP'
  },

  // Nodules → Diagnoses
  {
    id: 'nodules__supports__tuberculosis',
    source: 'nodules',
    target: 'tuberculosis',
    weight: 0.70,
    type: 'supports',
    clinicalRationale: 'Nodules characteristic of TB'
  },
  {
    id: 'nodules__supports__fungal_infection',
    source: 'nodules',
    target: 'fungal_infection',
    weight: 0.65,
    type: 'supports',
    clinicalRationale: 'Nodules common in fungal infections'
  },

  // Pleural Effusion → Diagnoses
  {
    id: 'pleural_effusion__supports__bacterial_pneumonia',
    source: 'pleural_effusion',
    target: 'bacterial_pneumonia',
    weight: 0.60,
    type: 'supports',
    clinicalRationale: 'Pleural effusion associated with bacterial infection'
  },
  {
    id: 'pleural_effusion__supports__tuberculosis',
    source: 'pleural_effusion',
    target: 'tuberculosis',
    weight: 0.55,
    type: 'supports',
    clinicalRationale: 'Pleural involvement in TB'
  },

  // ============================================================
  // SHELL 5 → SHELL 6: Diagnoses to Questions
  // ============================================================

  // OP confirmation
  {
    id: 'organizing_pneumonia__implies__q_consolidation',
    source: 'organizing_pneumonia',
    target: 'q_consolidation',
    weight: 0.90,
    type: 'implies',
    clinicalRationale: 'Confirm consolidation'
  },
  {
    id: 'organizing_pneumonia__implies__q_air_bronchogram',
    source: 'organizing_pneumonia',
    target: 'q_air_bronchogram',
    weight: 0.95,
    type: 'implies',
    clinicalRationale: 'Confirm OP hallmark'
  },

  // q_consolidation (Question) → Feedback
  {
    id: 'q_consolidation__confirms__consolidation',
    source: 'q_consolidation',
    target: 'consolidation',
    weight: 0.9,
    type: 'confirms',
    clinicalRationale: 'Positive answer confirms consolidation finding'
  },
  {
    id: 'q_consolidation__strengthens__organizing_pneumonia',
    source: 'q_consolidation',
    target: 'organizing_pneumonia',
    weight: 0.85,
    type: 'supports',
    clinicalRationale: 'Consolidation is hallmark of organizing pneumonia'
  },

  // q_air_bronchogram (Question) → Feedback
  {
    id: 'q_air_bronchogram__confirms__air_bronchogram',
    source: 'q_air_bronchogram',
    target: 'air_bronchogram',
    weight: 0.9,
    type: 'confirms',
    clinicalRationale: 'Positive answer confirms air bronchogram finding'
  },
  {
    id: 'q_air_bronchogram__strengthens__organizing_pneumonia',
    source: 'q_air_bronchogram',
    target: 'organizing_pneumonia',
    weight: 0.95,
    type: 'supports',
    clinicalRationale: 'Air bronchogram is OP pathognomonic sign'
  },

  // Viral diagnosis
  {
    id: 'viral_pneumonia__implies__q_viral_symptoms',
    source: 'viral_pneumonia',
    target: 'q_viral_symptoms',
    weight: 0.85,
    type: 'implies',
    clinicalRationale: 'Assess viral prodrome'
  },

  // q_viral_symptoms (Question) → Feedback
  {
    id: 'q_viral_symptoms__strengthens__viral_pneumonia',
    source: 'q_viral_symptoms',
    target: 'viral_pneumonia',
    weight: 0.80,
    type: 'supports',
    clinicalRationale: 'Clinical symptoms confirm viral infection pattern'
  },

  // Bacterial diagnosis
  {
    id: 'bacterial_pneumonia__implies__q_fever_cough',
    source: 'bacterial_pneumonia',
    target: 'q_fever_cough',
    weight: 0.80,
    type: 'implies',
    clinicalRationale: 'Assess bacterial features'
  },

  // q_fever_cough (Question) → Feedback
  {
    id: 'q_fever_cough__strengthens__bacterial_pneumonia',
    source: 'q_fever_cough',
    target: 'bacterial_pneumonia',
    weight: 0.80,
    type: 'supports',
    clinicalRationale: 'Clinical symptoms confirm bacterial infection'
  },

  // UIP confirmation
  {
    id: 'uip_pattern__implies__q_traction',
    source: 'uip_pattern',
    target: 'q_traction',
    weight: 0.90,
    type: 'implies',
    clinicalRationale: 'Confirm traction bronchiectasis'
  },

  // q_traction (Question) → Feedback back to diagnosis
  {
    id: 'q_traction__confirms__traction_bronchiectasis',
    source: 'q_traction',
    target: 'traction_bronchiectasis',
    weight: 0.9,
    type: 'confirms',
    clinicalRationale: 'Positive answer confirms traction bronchiectasis'
  },
  {
    id: 'q_traction__strengthens__uip_pattern',
    source: 'q_traction',
    target: 'uip_pattern',
    weight: 0.85,
    type: 'supports',
    clinicalRationale: 'Traction bronchiectasis is key UIP feature'
  },

  {
    id: 'uip_pattern__implies__q_honeycombing',
    source: 'uip_pattern',
    target: 'q_honeycombing',
    weight: 0.95,
    type: 'implies',
    clinicalRationale: 'Confirm honeycombing'
  },

  // q_honeycombing (Question) → Feedback back to diagnosis
  {
    id: 'q_honeycombing__confirms__honeycombing',
    source: 'q_honeycombing',
    target: 'honeycombing',
    weight: 0.9,
    type: 'confirms',
    clinicalRationale: 'Positive answer confirms honeycombing finding'
  },
  {
    id: 'q_honeycombing__strengthens__uip_pattern',
    source: 'q_honeycombing',
    target: 'uip_pattern',
    weight: 0.85,
    type: 'supports',
    clinicalRationale: 'Honeycombing is mandatory for UIP diagnosis'
  },

  // NSIP assessment
  {
    id: 'nsip_pattern__implies__q_traction',
    source: 'nsip_pattern',
    target: 'q_traction',
    weight: 0.85,
    type: 'implies',
    clinicalRationale: 'Assess fibrosis extent'
  },

  // ============================================================
  // SHELL 5 → SHELL 6: Diagnoses to Guardian
  // ============================================================

  {
    id: 'bacterial_pneumonia__implies__guardian_pleura',
    source: 'bacterial_pneumonia',
    target: 'guardian_pleura',
    weight: 0.7,
    type: 'implies',
    clinicalRationale: 'Check for pleural involvement'
  },
  {
    id: 'tuberculosis__implies__guardian_lymph_nodes',
    source: 'tuberculosis',
    target: 'guardian_lymph_nodes',
    weight: 0.8,
    type: 'implies',
    clinicalRationale: 'TB affects lymph nodes'
  },
  {
    id: 'fungal_infection__implies__guardian_mediastinum',
    source: 'fungal_infection',
    target: 'guardian_mediastinum',
    weight: 0.75,
    type: 'implies',
    clinicalRationale: 'Fungal can involve mediastinum'
  },

  // Complete Diagnosis → Guardian mapping (all 6 guardians activated by all diagnoses)
  {
    id: 'viral_pneumonia__implies__guardian_pleura',
    source: 'viral_pneumonia',
    target: 'guardian_pleura',
    weight: 0.5,
    type: 'implies',
    clinicalRationale: 'Check pleural involvement'
  },
  {
    id: 'viral_pneumonia__implies__guardian_cardiac',
    source: 'viral_pneumonia',
    target: 'guardian_cardiac_silhouette',
    weight: 0.4,
    type: 'implies',
    clinicalRationale: 'Assess cardiac silhouette'
  },
  {
    id: 'bacterial_pneumonia__implies__guardian_cardiac',
    source: 'bacterial_pneumonia',
    target: 'guardian_cardiac_silhouette',
    weight: 0.5,
    type: 'implies',
    clinicalRationale: 'Check for septic emboli'
  },
  {
    id: 'organizing_pneumonia__implies__guardian_mediastinum',
    source: 'organizing_pneumonia',
    target: 'guardian_mediastinum',
    weight: 0.6,
    type: 'implies',
    clinicalRationale: 'Assess mediastinal involvement'
  },
  {
    id: 'uip_pattern__implies__guardian_bones',
    source: 'uip_pattern',
    target: 'guardian_bones',
    weight: 0.4,
    type: 'implies',
    clinicalRationale: 'Screen for bone involvement'
  },
  {
    id: 'nsip_pattern__implies__guardian_diaphragm',
    source: 'nsip_pattern',
    target: 'guardian_diaphragm',
    weight: 0.5,
    type: 'implies',
    clinicalRationale: 'Assess diaphragmatic motion'
  },
  {
    id: 'tuberculosis__implies__guardian_mediastinum',
    source: 'tuberculosis',
    target: 'guardian_mediastinum',
    weight: 0.9,
    type: 'implies',
    clinicalRationale: 'TB can cause mediastinal disease'
  },
  {
    id: 'fungal_infection__implies__guardian_lymph_nodes',
    source: 'fungal_infection',
    target: 'guardian_lymph_nodes',
    weight: 0.7,
    type: 'implies',
    clinicalRationale: 'Fungal infections can affect nodes'
  },
  {
    id: 'covid_19__implies__guardian_cardiac',
    source: 'covid_19',
    target: 'guardian_cardiac_silhouette',
    weight: 0.6,
    type: 'implies',
    clinicalRationale: 'COVID can cause myocarditis'
  },
  {
    id: 'aspiration_pneumonia__implies__guardian_diaphragm',
    source: 'aspiration_pneumonia',
    target: 'guardian_diaphragm',
    weight: 0.7,
    type: 'implies',
    clinicalRationale: 'Aspiration often dependent'
  },
  {
    id: 'atypical_pneumonia__implies__guardian_bones',
    source: 'atypical_pneumonia',
    target: 'guardian_bones',
    weight: 0.3,
    type: 'implies',
    clinicalRationale: 'Screen for systemic involvement'
  },

  // Fallback questions for distribution/location context (asked when direct finding questions are skipped)
  // Location is asked from ALL major findings - location is FUNDAMENTAL to diagnosis
  {
    id: 'consolidation_to_q_location',
    source: 'consolidation',
    target: 'q_location',
    weight: 0.5,
    type: 'implies',
    clinicalRationale: 'Clarify anatomical distribution'
  },
  {
    id: 'ground_glass_to_q_location',
    source: 'ground_glass',
    target: 'q_location',
    weight: 0.7,
    type: 'implies',
    clinicalRationale: 'Location critical for GGO differential'
  },
  {
    id: 'reticulation_to_q_location',
    source: 'reticulation',
    target: 'q_location',
    weight: 0.7,
    type: 'implies',
    clinicalRationale: 'Reticular pattern localization guides diagnosis'
  },
  {
    id: 'honeycombing_to_q_location',
    source: 'honeycombing',
    target: 'q_location',
    weight: 0.8,
    type: 'implies',
    clinicalRationale: 'Honeycombing location defines UIP vs other ILD'
  },
  {
    id: 'traction_bronchiectasis_to_q_location',
    source: 'traction_bronchiectasis',
    target: 'q_location',
    weight: 0.8,
    type: 'implies',
    clinicalRationale: 'Traction location indicates fibrosis distribution'
  },

  // q_location (Question) → Location findings (the answer activates the actual location)
  {
    id: 'q_location__specifies__right_upper_lobe',
    source: 'q_location',
    target: 'right_upper_lobe',
    weight: 0.9,
    type: 'specifies',
    clinicalRationale: 'Answer RUL activates right upper lobe context'
  },
  {
    id: 'q_location__specifies__right_lower_lobe',
    source: 'q_location',
    target: 'right_lower_lobe',
    weight: 0.9,
    type: 'specifies',
    clinicalRationale: 'Answer RLL activates right lower lobe context'
  },
  {
    id: 'q_location__specifies__left_upper_lobe',
    source: 'q_location',
    target: 'left_upper_lobe',
    weight: 0.9,
    type: 'specifies',
    clinicalRationale: 'Answer LUL activates left upper lobe context'
  },
  {
    id: 'q_location__specifies__left_lower_lobe',
    source: 'q_location',
    target: 'left_lower_lobe',
    weight: 0.9,
    type: 'specifies',
    clinicalRationale: 'Answer LLL activates left lower lobe context'
  },
  {
    id: 'consolidation_to_q_distribution',
    source: 'consolidation',
    target: 'q_distribution',
    weight: 0.4,
    type: 'implies',
    clinicalRationale: 'Assess extent of involvement'
  },
  {
    id: 'organizing_pneumonia_to_q_distribution',
    source: 'organizing_pneumonia',
    target: 'q_distribution',
    weight: 0.6,
    type: 'implies',
    clinicalRationale: 'Assess clinical extent'
  },

  // Characteristic node → Diagnosis edges (pattern combinations guide diagnosis)
  {
    id: 'consolidation_air_bronchogram__implies__op',
    source: 'consolidation_with_air_bronchogram',
    target: 'organizing_pneumonia',
    weight: 0.8,
    type: 'implies',
    clinicalRationale: 'OP classic pattern'
  },
  {
    id: 'reticulation_traction__implies__uip',
    source: 'reticulation_with_traction',
    target: 'uip_pattern',
    weight: 0.85,
    type: 'implies',
    clinicalRationale: 'Mandatory UIP finding'
  },
  {
    id: 'reticulation_honeycombing__implies__uip',
    source: 'reticulation_with_honeycombing',
    target: 'uip_pattern',
    weight: 0.95,
    type: 'implies',
    clinicalRationale: 'Advanced UIP disease'
  },
  {
    id: 'nodule_halo__implies__infection',
    source: 'nodule_with_halo',
    target: 'fungal_infection',
    weight: 0.7,
    type: 'implies',
    clinicalRationale: 'Halo sign in fungal disease'
  },

  // Location node activation edges (from distribution/basal context)
  {
    id: 'bilateral_process__implies__bilateral_lungs',
    source: 'bilateral_process',
    target: 'bilateral_lungs',
    weight: 0.9,
    type: 'implies',
    clinicalRationale: 'Bilateral process affects both lungs'
  },
  {
    id: 'focal_process__implies__focal_right',
    source: 'focal_process',
    target: 'focal_right',
    weight: 0.5,
    type: 'implies',
    clinicalRationale: 'Focal process may involve right lung'
  },
  {
    id: 'focal_process__implies__focal_left',
    source: 'focal_process',
    target: 'focal_left',
    weight: 0.5,
    type: 'implies',
    clinicalRationale: 'Focal process may involve left lung'
  },
  {
    id: 'upper_predominance__implies__right_upper_lobe',
    source: 'upper_predominance',
    target: 'right_upper_lobe',
    weight: 0.6,
    type: 'implies',
    clinicalRationale: 'Upper predominance affects RUL'
  },
  {
    id: 'upper_predominance__implies__left_upper_lobe',
    source: 'upper_predominance',
    target: 'left_upper_lobe',
    weight: 0.6,
    type: 'implies',
    clinicalRationale: 'Upper predominance affects LUL'
  },
  {
    id: 'basal_predominance__implies__right_middle_lobe',
    source: 'basal_predominance',
    target: 'right_middle_lobe',
    weight: 0.5,
    type: 'implies',
    clinicalRationale: 'Basal involvement may include RML'
  },
  {
    id: 'central_distribution__implies__central_mediastinum',
    source: 'central_distribution',
    target: 'central_mediastinum',
    weight: 0.7,
    type: 'implies',
    clinicalRationale: 'Central distribution extends to mediastinum'
  },

  // Severity node activation edges (from findings)
  {
    id: 'ground_glass__implies__severity_mild',
    source: 'ground_glass',
    target: 'severity_mild',
    weight: 0.3,
    type: 'implies',
    clinicalRationale: 'Isolated GGO typically mild'
  },
  {
    id: 'consolidation__implies__severity_moderate',
    source: 'consolidation',
    target: 'severity_moderate',
    weight: 0.6,
    type: 'implies',
    clinicalRationale: 'Consolidation indicates moderate severity'
  },
  {
    id: 'honeycombing__implies__severity_severe',
    source: 'honeycombing',
    target: 'severity_severe',
    weight: 0.8,
    type: 'implies',
    clinicalRationale: 'Honeycombing indicates advanced disease'
  },
  {
    id: 'reticulation__implies__extent_less_25percent',
    source: 'reticulation',
    target: 'extent_less_25percent',
    weight: 0.4,
    type: 'implies',
    clinicalRationale: 'Limited reticular pattern'
  },
  {
    id: 'reticulation__implies__extent_25_50percent',
    source: 'reticulation',
    target: 'extent_25_50percent',
    weight: 0.4,
    type: 'implies',
    clinicalRationale: 'Moderate reticular extent'
  },
  {
    id: 'reticulation__implies__extent_greater_50percent',
    source: 'reticulation',
    target: 'extent_greater_50percent',
    weight: 0.3,
    type: 'implies',
    clinicalRationale: 'Advanced reticular extent'
  },

  // Characteristic activation from findings
  {
    id: 'reticulation__implies__reticulation_no_traction',
    source: 'reticulation',
    target: 'reticulation_no_traction',
    weight: 0.3,
    type: 'implies',
    clinicalRationale: 'Reticulation may exist alone'
  },
  {
    id: 'reticulation__implies__reticulation_no_honeycombing',
    source: 'reticulation',
    target: 'reticulation_no_honeycombing',
    weight: 0.4,
    type: 'implies',
    clinicalRationale: 'Reticulation without honeycomb'
  },
  {
    id: 'air_trapping__implies__reticulation_with_air_trapping',
    source: 'air_trapping',
    target: 'reticulation_with_air_trapping',
    weight: 0.6,
    type: 'implies',
    clinicalRationale: 'Air trapping with reticular pattern'
  },
  {
    id: 'architectural_distortion__implies__reticulation_architectural_distortion',
    source: 'architectural_distortion',
    target: 'reticulation_architectural_distortion',
    weight: 0.7,
    type: 'implies',
    clinicalRationale: 'Distortion combined with reticulation'
  },
  {
    id: 'ground_glass__implies__reticulation_with_ground_glass',
    source: 'ground_glass',
    target: 'reticulation_with_ground_glass',
    weight: 0.4,
    type: 'implies',
    clinicalRationale: 'GGO with reticular component'
  },
  {
    id: 'ground_glass__implies__ground_glass_with_honeycombing',
    source: 'ground_glass',
    target: 'ground_glass_with_honeycombing',
    weight: 0.2,
    type: 'implies',
    clinicalRationale: 'GGO with honeycomb pattern'
  },
  {
    id: 'cavitation__implies__nodule_with_cavitation',
    source: 'cavitation',
    target: 'nodule_with_cavitation',
    weight: 0.8,
    type: 'implies',
    clinicalRationale: 'Cavitation within nodule'
  },
  {
    id: 'pleural_effusion__implies__pleural_with_effusion',
    source: 'pleural_effusion',
    target: 'pleural_with_effusion',
    weight: 0.9,
    type: 'implies',
    clinicalRationale: 'Pleural involvement with effusion'
  },

  // Distribution pattern edges
  {
    id: 'consolidation__implies__unilateral_process',
    source: 'consolidation',
    target: 'unilateral_process',
    weight: 0.4,
    type: 'implies',
    clinicalRationale: 'Consolidation may be unilateral'
  },
  {
    id: 'nodules__implies__focal_process',
    source: 'nodules',
    target: 'focal_process',
    weight: 0.5,
    type: 'implies',
    clinicalRationale: 'Nodules represent focal process'
  },
  {
    id: 'tree_in_bud__implies__patchy_process',
    source: 'tree_in_bud',
    target: 'patchy_process',
    weight: 0.7,
    type: 'implies',
    clinicalRationale: 'Tree-in-bud shows patchy distribution'
  },
  {
    id: 'ground_glass__implies__symmetric_distribution',
    source: 'ground_glass',
    target: 'symmetric_distribution',
    weight: 0.5,
    type: 'implies',
    clinicalRationale: 'GGO often symmetric'
  },
  {
    id: 'consolidation__implies__asymmetric_distribution',
    source: 'consolidation',
    target: 'asymmetric_distribution',
    weight: 0.4,
    type: 'implies',
    clinicalRationale: 'Consolidation often asymmetric'
  },
  {
    id: 'honeycombing__implies__subpleural_distribution',
    source: 'honeycombing',
    target: 'subpleural_distribution',
    weight: 0.85,
    type: 'implies',
    clinicalRationale: 'Honeycombing typically subpleural'
  },
  {
    id: 'reticulation__implies__peribronchovascular_distribution',
    source: 'reticulation',
    target: 'peribronchovascular_distribution',
    weight: 0.6,
    type: 'implies',
    clinicalRationale: 'Reticulation follows airway pattern'
  },
  {
    id: 'tree_in_bud__implies__centrilobular_distribution',
    source: 'tree_in_bud',
    target: 'centrilobular_distribution',
    weight: 0.9,
    type: 'implies',
    clinicalRationale: 'Tree-in-bud pathognomonic for centrilobular'
  },
  {
    id: 'air_trapping__implies__diffuse_distribution',
    source: 'air_trapping',
    target: 'diffuse_distribution',
    weight: 0.7,
    type: 'implies',
    clinicalRationale: 'Air trapping indicates diffuse disease'
  },
  {
    id: 'emphysema__implies__diffuse_distribution',
    source: 'emphysema',
    target: 'diffuse_distribution',
    weight: 0.8,
    type: 'implies',
    clinicalRationale: 'Emphysema is diffuse parenchymal disease'
  },

  // Final orphan node connections
  {
    id: 'nodules__implies__halo_sign',
    source: 'nodules',
    target: 'halo_sign',
    weight: 0.3,
    type: 'implies',
    clinicalRationale: 'Some nodules present with halo'
  },
  {
    id: 'reticulation__implies__reticulation_no_ground_glass',
    source: 'reticulation',
    target: 'reticulation_no_ground_glass',
    weight: 0.5,
    type: 'implies',
    clinicalRationale: 'Reticulation can exist without GGO'
  },
  {
    id: 'ground_glass__implies__ground_glass_with_air_trapping',
    source: 'ground_glass',
    target: 'ground_glass_with_air_trapping',
    weight: 0.3,
    type: 'implies',
    clinicalRationale: 'GGO may coexist with air trapping'
  },
  {
    id: 'bilateral_lungs__implies__lingula',
    source: 'bilateral_lungs',
    target: 'lingula',
    weight: 0.4,
    type: 'implies',
    clinicalRationale: 'Bilateral involvement includes lingula'
  },
];

/**
 * Export lookup tables
 */
export const UNIVERSAL_EDGE_LOOKUP = {
  all: UNIVERSAL_EDGE_REGISTRY,
  bySource: Object.fromEntries(
    Array.from(
      new Set(UNIVERSAL_EDGE_REGISTRY.map(e => e.source))
    ).map(source => [
      source,
      UNIVERSAL_EDGE_REGISTRY.filter(e => e.source === source),
    ])
  ),
  byTarget: Object.fromEntries(
    Array.from(
      new Set(UNIVERSAL_EDGE_REGISTRY.map(e => e.target))
    ).map(target => [
      target,
      UNIVERSAL_EDGE_REGISTRY.filter(e => e.target === target),
    ])
  ),
};

export const TOTAL_EDGES = UNIVERSAL_EDGE_REGISTRY.length;

console.log('[EDGE_REGISTRY] Universal Edge Registry loaded');
console.log('[EDGE_REGISTRY] Total edges:', TOTAL_EDGES);
