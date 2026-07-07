/**
 * VISUAL NODE MAP - Single Source of Truth
 *
 * Every clinical entity has a permanent visual identity.
 * No random assignment. No runtime computation.
 * Strict mathematical binding: clinical_id = visual_id = array_index
 */

export interface VisualNode {
  id: string;
  label: string;
  type: 'finding' | 'location' | 'diagnosis' | 'question';
  index: number;
  layer: 1 | 2 | 3 | 4;
  position: [number, number, number];
  color: string;
  clinicalMeaning: string;
}

export const VISUAL_NODES: Record<string, VisualNode> = {
  // LAYER 1: FINDINGS (8 nodes, indices 0-7)
  ground_glass: {
    id: 'ground_glass',
    label: 'Матовое стекло',
    type: 'finding',
    index: 0,
    layer: 1,
    position: [-8, 10, -5],
    color: '#06d4ff',
    clinicalMeaning: 'Hazy opacity without consolidation'
  },
  consolidation: {
    id: 'consolidation',
    label: 'Консолидация',
    type: 'finding',
    index: 1,
    layer: 1,
    position: [-6, 8, 7],
    color: '#06d4ff',
    clinicalMeaning: 'Opacification with air bronchogram'
  },
  air_bronchogram: {
    id: 'air_bronchogram',
    label: 'Воздушный бронхограмм',
    type: 'finding',
    index: 2,
    layer: 1,
    position: [-2, 12, -8],
    color: '#06d4ff',
    clinicalMeaning: 'Bronchi visible within consolidation'
  },
  honeycombing: {
    id: 'honeycombing',
    label: 'Сотовое легкое',
    type: 'finding',
    index: 3,
    layer: 1,
    position: [5, 9, 6],
    color: '#06d4ff',
    clinicalMeaning: 'Clustered air-filled cysts (UIP pattern)'
  },
  reticulation: {
    id: 'reticulation',
    label: 'Ретикулярный паттерн',
    type: 'finding',
    index: 4,
    layer: 1,
    position: [8, 7, -4],
    color: '#06d4ff',
    clinicalMeaning: 'Fine reticular opacities'
  },
  nodules: {
    id: 'nodules',
    label: 'Узлы',
    type: 'finding',
    index: 5,
    layer: 1,
    position: [10, 5, 8],
    color: '#06d4ff',
    clinicalMeaning: 'Round opacities <3cm'
  },
  pleural_effusion: {
    id: 'pleural_effusion',
    label: 'Плевральный выпот',
    type: 'finding',
    index: 6,
    layer: 1,
    position: [3, 2, 10],
    color: '#06d4ff',
    clinicalMeaning: 'Fluid in pleural space'
  },
  atelectasis: {
    id: 'atelectasis',
    label: 'Ателектаз',
    type: 'finding',
    index: 7,
    layer: 1,
    position: [-10, 3, 2],
    color: '#06d4ff',
    clinicalMeaning: 'Collapse of lung tissue'
  },

  // LAYER 2: LOCATIONS (8 nodes, indices 8-15) - DORMANT
  right_upper: {
    id: 'right_upper',
    label: 'Правая верхняя доля',
    type: 'location',
    index: 8,
    layer: 2,
    position: [12, -8, 0],
    color: '#3b82f6',
    clinicalMeaning: 'Right upper lobe'
  },
  right_middle: {
    id: 'right_middle',
    label: 'Правая средняя доля',
    type: 'location',
    index: 9,
    layer: 2,
    position: [12, -6, 5],
    color: '#3b82f6',
    clinicalMeaning: 'Right middle lobe'
  },
  right_lower: {
    id: 'right_lower',
    label: 'Правая нижняя доля',
    type: 'location',
    index: 10,
    layer: 2,
    position: [12, -4, -5],
    color: '#3b82f6',
    clinicalMeaning: 'Right lower lobe'
  },
  left_upper: {
    id: 'left_upper',
    label: 'Левая верхняя доля',
    type: 'location',
    index: 11,
    layer: 2,
    position: [-12, -8, 0],
    color: '#3b82f6',
    clinicalMeaning: 'Left upper lobe'
  },
  left_lower: {
    id: 'left_lower',
    label: 'Левая нижняя доля',
    type: 'location',
    index: 12,
    layer: 2,
    position: [-12, -4, -5],
    color: '#3b82f6',
    clinicalMeaning: 'Left lower lobe'
  },
  bilateral: {
    id: 'bilateral',
    label: 'Двусторонняя',
    type: 'location',
    index: 13,
    layer: 2,
    position: [0, -10, 0],
    color: '#3b82f6',
    clinicalMeaning: 'Bilateral distribution'
  },
  central: {
    id: 'central',
    label: 'Центральная',
    type: 'location',
    index: 14,
    layer: 2,
    position: [0, -8, 5],
    color: '#3b82f6',
    clinicalMeaning: 'Central distribution'
  },
  peripheral: {
    id: 'peripheral',
    label: 'Периферическая',
    type: 'location',
    index: 15,
    layer: 2,
    position: [0, -6, -8],
    color: '#3b82f6',
    clinicalMeaning: 'Peripheral distribution'
  },

  // LAYER 3: DIAGNOSES (8 nodes, indices 16-23)
  viral_pneumonia: {
    id: 'viral_pneumonia',
    label: 'Вирусная пневмония',
    type: 'diagnosis',
    index: 16,
    layer: 3,
    position: [-5, -2, 12],
    color: '#8b5cf6',
    clinicalMeaning: 'Viral respiratory infection'
  },
  bacterial_pneumonia: {
    id: 'bacterial_pneumonia',
    label: 'Бактериальная пневмония',
    type: 'diagnosis',
    index: 17,
    layer: 3,
    position: [0, -3, 13],
    color: '#8b5cf6',
    clinicalMeaning: 'Bacterial respiratory infection'
  },
  organizing_pneumonia: {
    id: 'organizing_pneumonia',
    label: 'Организующаяся пневмония',
    type: 'diagnosis',
    index: 18,
    layer: 3,
    position: [5, -2, 12],
    color: '#8b5cf6',
    clinicalMeaning: 'Organizing pneumonia (OP)'
  },
  uip: {
    id: 'uip',
    label: 'UIP (Идиопатический фиброз)',
    type: 'diagnosis',
    index: 19,
    layer: 3,
    position: [-8, 0, 11],
    color: '#8b5cf6',
    clinicalMeaning: 'Usual interstitial pneumonia'
  },
  nsip: {
    id: 'nsip',
    label: 'NSIP',
    type: 'diagnosis',
    index: 20,
    layer: 3,
    position: [-3, 1, 11],
    color: '#8b5cf6',
    clinicalMeaning: 'Nonspecific interstitial pneumonia'
  },
  tuberculosis: {
    id: 'tuberculosis',
    label: 'Туберкулез',
    type: 'diagnosis',
    index: 21,
    layer: 3,
    position: [2, 0, 12],
    color: '#8b5cf6',
    clinicalMeaning: 'Tuberculosis infection'
  },
  fungal_infection: {
    id: 'fungal_infection',
    label: 'Грибковая инфекция',
    type: 'diagnosis',
    index: 22,
    layer: 3,
    position: [7, -1, 11],
    color: '#8b5cf6',
    clinicalMeaning: 'Fungal respiratory infection'
  },
  covid_19: {
    id: 'covid_19',
    label: 'COVID-19',
    type: 'diagnosis',
    index: 23,
    layer: 3,
    position: [10, 0, 12],
    color: '#8b5cf6',
    clinicalMeaning: 'COVID-19 pneumonia'
  },

  // LAYER 4: QUESTIONS (8 nodes, indices 24-31)
  q_consolidation: {
    id: 'q_consolidation',
    label: 'Есть ли консолидация?',
    type: 'question',
    index: 24,
    layer: 4,
    position: [-8, -12, 3],
    color: '#ec4899',
    clinicalMeaning: 'Discriminate OP from other diagnoses'
  },
  q_air_bronchogram: {
    id: 'q_air_bronchogram',
    label: 'Воздушный бронхограмм?',
    type: 'question',
    index: 25,
    layer: 4,
    position: [-2, -13, 2],
    color: '#ec4899',
    clinicalMeaning: 'Confirm OP hallmark'
  },
  q_traction: {
    id: 'q_traction',
    label: 'Тракционные бронхоэктазы?',
    type: 'question',
    index: 26,
    layer: 4,
    position: [4, -13, 1],
    color: '#ec4899',
    clinicalMeaning: 'Assess fibrosis extent (UIP/NSIP)'
  },
  q_honeycombing: {
    id: 'q_honeycombing',
    label: 'Сотовое легкое?',
    type: 'question',
    index: 27,
    layer: 4,
    position: [10, -12, 4],
    color: '#ec4899',
    clinicalMeaning: 'Confirm UIP end-stage'
  },
  q_viral_symptoms: {
    id: 'q_viral_symptoms',
    label: 'Недавние вирусные симптомы?',
    type: 'question',
    index: 28,
    layer: 4,
    position: [-6, -11, -4],
    color: '#ec4899',
    clinicalMeaning: 'Support viral diagnosis'
  },
  q_fever_cough: {
    id: 'q_fever_cough',
    label: 'Лихорадка/продуктивный кашель?',
    type: 'question',
    index: 29,
    layer: 4,
    position: [0, -12, -5],
    color: '#ec4899',
    clinicalMeaning: 'Support bacterial diagnosis'
  },
  q_location: {
    id: 'q_location',
    label: 'Локализация находок?',
    type: 'question',
    index: 30,
    layer: 4,
    position: [6, -11, -3],
    color: '#ec4899',
    clinicalMeaning: 'Anatomical context'
  },
  q_distribution: {
    id: 'q_distribution',
    label: 'Паттерн распределения?',
    type: 'question',
    index: 31,
    layer: 4,
    position: [10, -12, -4],
    color: '#ec4899',
    clinicalMeaning: 'Characterize extent'
  },
};

// Quick lookup by index
export const VISUAL_NODES_BY_INDEX: VisualNode[] = Array(32)
  .fill(null)
  .map((_, i) => {
    const node = Object.values(VISUAL_NODES).find(n => n.index === i);
    if (!node) throw new Error(`Missing node at index ${i}`);
    return node;
  });

// Quick lookup by type
export const VISUAL_NODES_BY_TYPE = {
  finding: Object.values(VISUAL_NODES).filter(n => n.type === 'finding'),
  location: Object.values(VISUAL_NODES).filter(n => n.type === 'location'),
  diagnosis: Object.values(VISUAL_NODES).filter(n => n.type === 'diagnosis'),
  question: Object.values(VISUAL_NODES).filter(n => n.type === 'question'),
};

export const TOTAL_NODES = 32;
