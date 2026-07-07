/**
 * VISUAL EDGE MAP - Explicit Connection Graph
 *
 * Every edge must be explicitly defined.
 * No inference. No runtime generation.
 * source and target must match node IDs in visualNodeMap.ts
 */

export interface VisualEdge {
  id: string;
  source: string;
  target: string;
  weight: number;
  type: 'supports' | 'weak_supports' | 'discriminator';
  clinicalRationale: string;
}

export const VISUAL_EDGES: VisualEdge[] = [
  // FINDING → DIAGNOSIS connections (Evidence edges)

  // Ground Glass → Diagnoses
  {
    id: 'ground_glass_to_viral',
    source: 'ground_glass',
    target: 'viral_pneumonia',
    weight: 0.75,
    type: 'supports',
    clinicalRationale: 'GGO typical pattern for viral pneumonia'
  },
  {
    id: 'ground_glass_to_nsip',
    source: 'ground_glass',
    target: 'nsip',
    weight: 0.70,
    type: 'supports',
    clinicalRationale: 'GGO predominance characteristic of NSIP'
  },
  {
    id: 'ground_glass_to_uip',
    source: 'ground_glass',
    target: 'uip',
    weight: 0.25,
    type: 'weak_supports',
    clinicalRationale: 'GGO less typical but can occur in UIP'
  },
  {
    id: 'ground_glass_to_covid',
    source: 'ground_glass',
    target: 'covid_19',
    weight: 0.60,
    type: 'supports',
    clinicalRationale: 'COVID-19 typically presents with GGO'
  },

  // Consolidation → Diagnoses
  {
    id: 'consolidation_to_op',
    source: 'consolidation',
    target: 'organizing_pneumonia',
    weight: 0.95,
    type: 'supports',
    clinicalRationale: 'Consolidation hallmark of OP'
  },
  {
    id: 'consolidation_to_bacterial',
    source: 'consolidation',
    target: 'bacterial_pneumonia',
    weight: 0.85,
    type: 'supports',
    clinicalRationale: 'Classic bacterial pneumonia pattern'
  },
  {
    id: 'consolidation_to_viral',
    source: 'consolidation',
    target: 'viral_pneumonia',
    weight: 0.50,
    type: 'weak_supports',
    clinicalRationale: 'Consolidation less specific for viral'
  },

  // Air Bronchogram → Diagnoses
  {
    id: 'air_bronchogram_to_op',
    source: 'air_bronchogram',
    target: 'organizing_pneumonia',
    weight: 0.90,
    type: 'supports',
    clinicalRationale: 'Air bronchograms pathognomonic for OP'
  },
  {
    id: 'air_bronchogram_to_bacterial',
    source: 'air_bronchogram',
    target: 'bacterial_pneumonia',
    weight: 0.80,
    type: 'supports',
    clinicalRationale: 'Patent airways in consolidation'
  },

  // Honeycombing → Diagnoses
  {
    id: 'honeycombing_to_uip',
    source: 'honeycombing',
    target: 'uip',
    weight: 0.95,
    type: 'supports',
    clinicalRationale: 'Honeycombing pathognomonic for UIP'
  },

  // Reticulation → Diagnoses
  {
    id: 'reticulation_to_uip',
    source: 'reticulation',
    target: 'uip',
    weight: 0.85,
    type: 'supports',
    clinicalRationale: 'Reticulation key pattern in UIP'
  },
  {
    id: 'reticulation_to_nsip',
    source: 'reticulation',
    target: 'nsip',
    weight: 0.70,
    type: 'supports',
    clinicalRationale: 'Reticulation present but less than UIP'
  },

  // Nodules → Diagnoses
  {
    id: 'nodules_to_tb',
    source: 'nodules',
    target: 'tuberculosis',
    weight: 0.70,
    type: 'supports',
    clinicalRationale: 'Nodules characteristic of TB'
  },
  {
    id: 'nodules_to_fungal',
    source: 'nodules',
    target: 'fungal_infection',
    weight: 0.65,
    type: 'supports',
    clinicalRationale: 'Nodules common in fungal infections'
  },

  // Pleural Effusion → Diagnoses
  {
    id: 'pleural_to_bacterial',
    source: 'pleural_effusion',
    target: 'bacterial_pneumonia',
    weight: 0.60,
    type: 'supports',
    clinicalRationale: 'Pleural effusion associated with bacterial infection'
  },

  // DIAGNOSIS → QUESTION connections (Reasoning edges)

  // OP requires confirmation
  {
    id: 'op_to_q_consolidation',
    source: 'organizing_pneumonia',
    target: 'q_consolidation',
    weight: 0.90,
    type: 'supports',
    clinicalRationale: 'Confirm consolidation'
  },
  {
    id: 'op_to_q_air_bronchogram',
    source: 'organizing_pneumonia',
    target: 'q_air_bronchogram',
    weight: 0.95,
    type: 'supports',
    clinicalRationale: 'Confirm OP hallmark'
  },

  // Viral diagnosis needs symptom correlation
  {
    id: 'viral_to_q_symptoms',
    source: 'viral_pneumonia',
    target: 'q_viral_symptoms',
    weight: 0.85,
    type: 'supports',
    clinicalRationale: 'Assess viral prodrome'
  },

  // Bacterial diagnosis needs symptom correlation
  {
    id: 'bacterial_to_q_fever',
    source: 'bacterial_pneumonia',
    target: 'q_fever_cough',
    weight: 0.80,
    type: 'supports',
    clinicalRationale: 'Assess bacterial features'
  },

  // UIP requires extensive fibrosis confirmation
  {
    id: 'uip_to_q_traction',
    source: 'uip',
    target: 'q_traction',
    weight: 0.90,
    type: 'supports',
    clinicalRationale: 'Confirm traction bronchiectasis'
  },
  {
    id: 'uip_to_q_honeycombing',
    source: 'uip',
    target: 'q_honeycombing',
    weight: 0.95,
    type: 'supports',
    clinicalRationale: 'Confirm honeycombing'
  },

  // NSIP requires traction evaluation
  {
    id: 'nsip_to_q_traction',
    source: 'nsip',
    target: 'q_traction',
    weight: 0.85,
    type: 'supports',
    clinicalRationale: 'Assess fibrosis extent'
  },
];

// Quick lookup by source node
export const EDGES_BY_SOURCE: Record<string, VisualEdge[]> = {};
VISUAL_EDGES.forEach(edge => {
  if (!EDGES_BY_SOURCE[edge.source]) {
    EDGES_BY_SOURCE[edge.source] = [];
  }
  EDGES_BY_SOURCE[edge.source].push(edge);
});

// Quick lookup by target node
export const EDGES_BY_TARGET: Record<string, VisualEdge[]> = {};
VISUAL_EDGES.forEach(edge => {
  if (!EDGES_BY_TARGET[edge.target]) {
    EDGES_BY_TARGET[edge.target] = [];
  }
  EDGES_BY_TARGET[edge.target].push(edge);
});

export const TOTAL_EDGES = VISUAL_EDGES.length;
