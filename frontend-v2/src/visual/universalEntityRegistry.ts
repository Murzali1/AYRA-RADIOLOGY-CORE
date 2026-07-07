/**
 * UNIVERSAL ENTITY NODE REGISTRY
 *
 * Every clinical entity in AYRA gets ONE permanent visual node.
 *
 * Rule: clinical_entity_id === visual_node_id === index === activation_key === rendered_node_id
 *
 * No exceptions.
 * No semantic guessing.
 * No temporary nodes.
 * Every entity gets a permanent node.
 */

export interface UniversalEntity {
  id: string;                      // Unique entity ID (immutable)
  label: string;                   // Russian display label
  type: 'finding' | 'characteristic' | 'severity' | 'distribution' | 'location' | 'syndrome' | 'diagnosis' | 'question' | 'guardian' | 'discriminator';
  index: number;                   // Permanent array index (0-N)
  shell: 1 | 2 | 3 | 4 | 5 | 6;   // Multilayer sphere shell
  position: [number, number, number];  // Deterministic 3D position
  color: string;                   // Shell color
  size: number;                    // Base node size
  clinicalMeaning?: string;        // English explanation
}

/**
 * SHELL STRUCTURE
 *
 * Shell 1: Findings (primary observations) - CYAN
 * Shell 2: Characteristics & Morphology (finding combinations) - LIGHT BLUE
 * Shell 3: Distribution & Severity (localization features) - BLUE
 * Shell 4: Syndromes & Composite (pattern groups) - PURPLE
 * Shell 5: Diagnoses (final diagnosis nodes) - INDIGO
 * Shell 6: Questions & Guardian (clinical decisions) - PINK
 */

const SHELL_CONFIG = {
  1: { name: 'Findings', color: '#06d4ff', radius: 8 },
  2: { name: 'Characteristics', color: '#0ea5e9', radius: 12 },
  3: { name: 'Distribution', color: '#3b82f6', radius: 16 },
  4: { name: 'Syndromes', color: '#6366f1', radius: 20 },
  5: { name: 'Diagnoses', color: '#8b5cf6', radius: 24 },
  6: { name: 'Decisions', color: '#ec4899', radius: 28 },
};

function sphericalPoint(shell: number, index: number, maxInShell: number): [number, number, number] {
  const radius = SHELL_CONFIG[shell as keyof typeof SHELL_CONFIG].radius;
  const goldenAngle = Math.PI * (3 - Math.sqrt(5));

  const y = 1 - (index / (maxInShell - 1)) * 2;
  const radiusAtY = Math.sqrt(Math.max(0, 1 - y * y));

  const theta = goldenAngle * index;
  const x = Math.cos(theta) * radiusAtY;
  const z = Math.sin(theta) * radiusAtY;

  return [x * radius, y * radius, z * radius];
}

// ALL CLINICAL ENTITIES FROM AYRA
const ALL_ENTITIES: UniversalEntity[] = [];

let entityIndex = 0;

// ============================================================
// SHELL 1: FINDINGS (14 primary observations)
// ============================================================

const SHELL1_FINDINGS = [
  { id: 'ground_glass', label: 'Матовое стекло', meaning: 'Hazy opacity without consolidation' },
  { id: 'consolidation', label: 'Консолидация', meaning: 'Tissue opacification with air bronchogram' },
  { id: 'reticulation', label: 'Ретикулярный паттерн', meaning: 'Fine reticular opacities' },
  { id: 'honeycombing', label: 'Сотовое легкое', meaning: 'Clustered air-filled cysts' },
  { id: 'traction_bronchiectasis', label: 'Тракционные бронхоэктазы', meaning: 'Bronchi dilated by fibrosis' },
  { id: 'air_trapping', label: 'Воздушная ловушка', meaning: 'Air retention in expiration' },
  { id: 'architectural_distortion', label: 'Архитектурные искажения', meaning: 'Parenchymal distortion' },
  { id: 'emphysema', label: 'Эмфизема', meaning: 'Alveolar destruction' },
  { id: 'nodules', label: 'Узлы', meaning: 'Round opacities <3cm' },
  { id: 'cavitation', label: 'Кавитация', meaning: 'Cavity with air-fluid level' },
  { id: 'halo_sign', label: 'Halo-знак', meaning: 'GGO surrounding nodule' },
  { id: 'pleural_effusion', label: 'Плевральный выпот', meaning: 'Fluid in pleural space' },
  { id: 'air_bronchogram', label: 'Воздушный бронхограмм', meaning: 'Bronchus visible in consolidation' },
  { id: 'tree_in_bud', label: 'Древо в почке', meaning: 'Small airway disease pattern' },
];

SHELL1_FINDINGS.forEach((f, idx) => {
  ALL_ENTITIES.push({
    id: f.id,
    label: f.label,
    type: 'finding',
    index: entityIndex++,
    shell: 1,
    position: sphericalPoint(1, idx, SHELL1_FINDINGS.length),
    color: SHELL_CONFIG[1].color,
    size: 2.0,
    clinicalMeaning: f.meaning,
  });
});

// ============================================================
// SHELL 2: CHARACTERISTICS & MORPHOLOGY (15 combinations)
// ============================================================

const SHELL2_CHARACTERISTICS = [
  { id: 'reticulation_with_traction', label: 'Ретикулярный + тракция', meaning: 'Pattern combination' },
  { id: 'reticulation_no_traction', label: 'Ретикулярный без тракции', meaning: 'Absence of traction' },
  { id: 'reticulation_with_honeycombing', label: 'Ретикулярный + соты', meaning: 'Mixed pattern' },
  { id: 'reticulation_no_honeycombing', label: 'Ретикулярный без сот', meaning: 'No honeycomb' },
  { id: 'reticulation_with_ground_glass', label: 'Ретикулярный + матовое', meaning: 'Mixed opacity' },
  { id: 'reticulation_no_ground_glass', label: 'Ретикулярный без матового', meaning: 'No ground glass' },
  { id: 'reticulation_with_air_trapping', label: 'Ретикулярный + ловушка', meaning: 'Air retention present' },
  { id: 'reticulation_architectural_distortion', label: 'Ретикулярный + искажение', meaning: 'Structural distortion' },
  { id: 'ground_glass_with_traction', label: 'Матовое + тракция', meaning: 'Pattern combination' },
  { id: 'ground_glass_with_honeycombing', label: 'Матовое + соты', meaning: 'Mixed pattern' },
  { id: 'ground_glass_with_air_trapping', label: 'Матовое + ловушка', meaning: 'Air retention present' },
  { id: 'nodule_with_halo', label: 'Узел с ореолом', meaning: 'Halo sign present' },
  { id: 'nodule_with_cavitation', label: 'Узел с кавитацией', meaning: 'Cavitated lesion' },
  { id: 'consolidation_with_air_bronchogram', label: 'Уплотнение + бронхограмм', meaning: 'Air bronchogram present' },
  { id: 'pleural_with_effusion', label: 'Плевральное утолщение + выпот', meaning: 'Pleural involvement' },
];

SHELL2_CHARACTERISTICS.forEach((c, idx) => {
  ALL_ENTITIES.push({
    id: c.id,
    label: c.label,
    type: 'characteristic',
    index: entityIndex++,
    shell: 2,
    position: sphericalPoint(2, idx, SHELL2_CHARACTERISTICS.length),
    color: SHELL_CONFIG[2].color,
    size: 1.8,
    clinicalMeaning: c.meaning,
  });
});

// ============================================================
// SHELL 3: DISTRIBUTION & SEVERITY (20 features)
// ============================================================

const SHELL3_DISTRIBUTION = [
  // Distribution patterns
  { id: 'bilateral_process', label: 'Двусторонний процесс', meaning: 'Both lungs affected' },
  { id: 'unilateral_process', label: 'Односторонний процесс', meaning: 'One lung affected' },
  { id: 'focal_process', label: 'Фокальный процесс', meaning: 'Localized lesion' },
  { id: 'patchy_process', label: 'Пятнистый процесс', meaning: 'Scattered lesions' },
  { id: 'diffuse_process', label: 'Диффузный процесс', meaning: 'Widespread involvement' },
  { id: 'symmetric_distribution', label: 'Симметричное распределение', meaning: 'Equal on both sides' },
  { id: 'asymmetric_distribution', label: 'Асимметричное распределение', meaning: 'Unequal distribution' },
  { id: 'basal_predominance', label: 'Базальное преобладание', meaning: 'Lower lobe emphasis' },
  { id: 'upper_predominance', label: 'Верхушечное преобладание', meaning: 'Upper lobe emphasis' },
  { id: 'diffuse_distribution', label: 'Диффузное распределение', meaning: 'Generalized pattern' },
  { id: 'subpleural_distribution', label: 'Субплевральное распределение', meaning: 'Peripheral location' },
  { id: 'central_distribution', label: 'Центральное распределение', meaning: 'Peribronchial location' },
  { id: 'peribronchovascular_distribution', label: 'Перибронховаскулярное', meaning: 'Around airways' },
  { id: 'centrilobular_distribution', label: 'Центрилобулярное', meaning: 'Around bronchioles' },

  // Severity modifiers
  { id: 'severity_mild', label: 'Легкая степень', meaning: 'Minimal involvement' },
  { id: 'severity_moderate', label: 'Умеренная степень', meaning: 'Moderate extent' },
  { id: 'severity_severe', label: 'Тяжелая степень', meaning: 'Extensive involvement' },
  { id: 'extent_less_25percent', label: 'Менее 25%', meaning: 'Minimal extent' },
  { id: 'extent_25_50percent', label: '25-50%', meaning: 'Moderate extent' },
  { id: 'extent_greater_50percent', label: 'Более 50%', meaning: 'Extensive extent' },
];

SHELL3_DISTRIBUTION.forEach((d, idx) => {
  ALL_ENTITIES.push({
    id: d.id,
    label: d.label,
    type: 'distribution',
    index: entityIndex++,
    shell: 3,
    position: sphericalPoint(3, idx, SHELL3_DISTRIBUTION.length),
    color: SHELL_CONFIG[3].color,
    size: 1.6,
    clinicalMeaning: d.meaning,
  });
});

// ============================================================
// SHELL 4: ANATOMICAL LOCATIONS (10 locations)
// ============================================================

const SHELL4_LOCATIONS = [
  { id: 'right_upper_lobe', label: 'Правая верхняя доля', meaning: 'RUL' },
  { id: 'right_middle_lobe', label: 'Правая средняя доля', meaning: 'RML' },
  { id: 'right_lower_lobe', label: 'Правая нижняя доля', meaning: 'RLL' },
  { id: 'left_upper_lobe', label: 'Левая верхняя доля', meaning: 'LUL' },
  { id: 'left_lower_lobe', label: 'Левая нижняя доля', meaning: 'LLL' },
  { id: 'lingula', label: 'Лингула', meaning: 'Lingula' },
  { id: 'bilateral_lungs', label: 'Обоих легких', meaning: 'Bilateral' },
  { id: 'focal_right', label: 'Фокальное правое', meaning: 'Focal right' },
  { id: 'focal_left', label: 'Фокальное левое', meaning: 'Focal left' },
  { id: 'central_mediastinum', label: 'Центральный медиастинум', meaning: 'Central mediastinum' },
];

SHELL4_LOCATIONS.forEach((l, idx) => {
  ALL_ENTITIES.push({
    id: l.id,
    label: l.label,
    type: 'location',
    index: entityIndex++,
    shell: 4,
    position: sphericalPoint(4, idx, SHELL4_LOCATIONS.length),
    color: SHELL_CONFIG[4].color,
    size: 1.6,
    clinicalMeaning: l.meaning,
  });
});

// ============================================================
// SHELL 5: DIAGNOSES (10 diagnoses)
// ============================================================

const SHELL5_DIAGNOSES = [
  { id: 'viral_pneumonia', label: 'Вирусная пневмония', meaning: 'Viral respiratory infection' },
  { id: 'bacterial_pneumonia', label: 'Бактериальная пневмония', meaning: 'Bacterial infection' },
  { id: 'organizing_pneumonia', label: 'Организующаяся пневмония', meaning: 'OP - organizing pneumonia' },
  { id: 'uip_pattern', label: 'UIP паттерн', meaning: 'Usual interstitial pneumonia' },
  { id: 'nsip_pattern', label: 'NSIP паттерн', meaning: 'Nonspecific interstitial pneumonia' },
  { id: 'tuberculosis', label: 'Туберкулез', meaning: 'Tuberculosis infection' },
  { id: 'fungal_infection', label: 'Грибковая инфекция', meaning: 'Fungal respiratory infection' },
  { id: 'covid_19', label: 'COVID-19', meaning: 'COVID-19 pneumonia' },
  { id: 'aspiration_pneumonia', label: 'Аспирационная пневмония', meaning: 'Aspiration-related' },
  { id: 'atypical_pneumonia', label: 'Атипичная пневмония', meaning: 'Atypical presentation' },
];

SHELL5_DIAGNOSES.forEach((d, idx) => {
  ALL_ENTITIES.push({
    id: d.id,
    label: d.label,
    type: 'diagnosis',
    index: entityIndex++,
    shell: 5,
    position: sphericalPoint(5, idx, SHELL5_DIAGNOSES.length),
    color: SHELL_CONFIG[5].color,
    size: 2.0,
    clinicalMeaning: d.meaning,
  });
});

// ============================================================
// SHELL 6: QUESTIONS & GUARDIAN (14 clinical decisions)
// ============================================================

const SHELL6_DECISIONS = [
  // Questions
  { id: 'q_consolidation', label: 'Консолидация присутствует?', type: 'question', meaning: 'Discriminator' },
  { id: 'q_air_bronchogram', label: 'Воздушный бронхограмм?', type: 'question', meaning: 'Discriminator' },
  { id: 'q_traction', label: 'Тракционные бронхоэктазы?', type: 'question', meaning: 'Fibrosis marker' },
  { id: 'q_honeycombing', label: 'Сотовое легкое?', type: 'question', meaning: 'UIP marker' },
  { id: 'q_viral_symptoms', label: 'Вирусные симптомы?', type: 'question', meaning: 'Clinical correlation' },
  { id: 'q_fever_cough', label: 'Лихорадка/кашель?', type: 'question', meaning: 'Clinical correlation' },
  { id: 'q_location', label: 'Локализация находок?', type: 'question', meaning: 'Anatomical context' },
  { id: 'q_distribution', label: 'Паттерн распределения?', type: 'question', meaning: 'Pattern assessment' },

  // Guardian checks
  { id: 'guardian_pleura', label: 'Плевра оценена', type: 'guardian', meaning: 'Pleural involvement check' },
  { id: 'guardian_mediastinum', label: 'Медиастинум оценен', type: 'guardian', meaning: 'Mediastinal assessment' },
  { id: 'guardian_lymph_nodes', label: 'Лимфоузлы оценены', type: 'guardian', meaning: 'Lymph node assessment' },
  { id: 'guardian_cardiac_silhouette', label: 'Сердечный силуэт', type: 'guardian', meaning: 'Cardiac outline check' },
  { id: 'guardian_diaphragm', label: 'Диафрагма оценена', type: 'guardian', meaning: 'Diaphragm assessment' },
  { id: 'guardian_bones', label: 'Кости оценены', type: 'guardian', meaning: 'Bone window check' },
];

SHELL6_DECISIONS.forEach((d, idx) => {
  const entityType = d.type === 'question' ? 'question' : 'guardian';
  ALL_ENTITIES.push({
    id: d.id,
    label: d.label,
    type: entityType,
    index: entityIndex++,
    shell: 6,
    position: sphericalPoint(6, idx, SHELL6_DECISIONS.length),
    color: SHELL_CONFIG[6].color,
    size: 1.8,
    clinicalMeaning: d.meaning,
  });
});

/**
 * Export the complete registry
 */
export const UNIVERSAL_ENTITY_REGISTRY = {
  entities: ALL_ENTITIES,
  byId: Object.fromEntries(ALL_ENTITIES.map(e => [e.id, e])),
  byIndex: ALL_ENTITIES,
  byShell: Object.fromEntries(
    [1, 2, 3, 4, 5, 6].map(shell => [
      shell,
      ALL_ENTITIES.filter(e => e.shell === shell),
    ])
  ),
  byType: Object.fromEntries(
    ['finding', 'characteristic', 'distribution', 'location', 'diagnosis', 'question', 'guardian'].map(type => [
      type,
      ALL_ENTITIES.filter(e => e.type === type),
    ])
  ),
};

export const TOTAL_ENTITIES = ALL_ENTITIES.length;
export const SHELLS = Object.keys(SHELL_CONFIG).map(Number);

/**
 * Summary statistics
 */
export const REGISTRY_SUMMARY = {
  totalEntities: TOTAL_ENTITIES,
  shell1_findings: SHELL1_FINDINGS.length,
  shell2_characteristics: SHELL2_CHARACTERISTICS.length,
  shell3_distribution: SHELL3_DISTRIBUTION.length,
  shell4_locations: SHELL4_LOCATIONS.length,
  shell5_diagnoses: SHELL5_DIAGNOSES.length,
  shell6_decisions: SHELL6_DECISIONS.length,
};

console.log('[REGISTRY] Universal Entity Node Registry loaded');
console.log('[REGISTRY] Total entities:', TOTAL_ENTITIES);
console.log('[REGISTRY] Summary:', REGISTRY_SUMMARY);
