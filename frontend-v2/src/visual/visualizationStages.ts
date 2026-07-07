/**
 * VISUALIZATION STAGES — Clinical Reasoning Progression
 *
 * The sphere's geometry reflects the physician's reasoning stage, not just belief strength.
 * Different shells dominate at different stages of clinical thinking.
 */

// Stage Constants
export const STAGE_1_IMAGE_EXPLORATION = 1;
export const STAGE_2_PATTERN_CHARACTERIZATION = 2;
export const STAGE_3_SYNDROME_RECOGNITION = 3;
export const STAGE_4_DIFFERENTIAL_DIAGNOSIS = 4;

export const STAGE_LABELS = {
  [STAGE_1_IMAGE_EXPLORATION]: 'Этап: описание находки',
  [STAGE_2_PATTERN_CHARACTERIZATION]: 'Этап: характеристика паттерна',
  [STAGE_3_SYNDROME_RECOGNITION]: 'Этап: синдромное распознавание',
  [STAGE_4_DIFFERENTIAL_DIAGNOSIS]: 'Этап: дифференциальная диагностика',
};

/**
 * SHELL GRAVITY WEIGHTS BY STAGE
 *
 * How much each shell is pulled toward the sphere center.
 * Higher weight = nodes drift toward (0,0,0) (center of sphere)
 * Lower weight = nodes drift toward periphery (darkness)
 *
 * Shell numbering:
 * 1 = Findings
 * 2 = Characteristics
 * 3 = Distribution/Severity
 * 4 = Locations
 * 5 = Diagnoses
 * 6 = Questions/Guardians
 */
export const SHELL_GRAVITY_WEIGHTS = {
  [STAGE_1_IMAGE_EXPLORATION]: {
    1: 0.95,  // Findings DOMINATE at center
    2: 0.20,  // Characteristics visible but peripheral
    3: 0.05,  // Distribution barely visible
    4: 0.03,  // Locations barely visible
    5: 0.01,  // Diagnoses almost invisible
    6: 0.00,  // Questions/Guardians invisible
  },

  [STAGE_2_PATTERN_CHARACTERIZATION]: {
    1: 0.80,  // Findings still central
    2: 0.75,  // Characteristics brighten and move toward center
    3: 0.30,  // Distribution becomes visible
    4: 0.15,  // Location secondary
    5: 0.02,  // Diagnoses barely visible
    6: 0.00,  // Questions invisible
  },

  [STAGE_3_SYNDROME_RECOGNITION]: {
    1: 0.60,  // Findings form outer context
    2: 0.70,  // Characteristics form pattern region
    3: 0.65,  // Distribution/severity integrated
    4: 0.40,  // Location increasingly important
    5: 0.15,  // Diagnoses faintly active but NOT central
    6: 0.05,  // Guardians emerge
  },

  [STAGE_4_DIFFERENTIAL_DIAGNOSIS]: {
    1: 0.30,  // Findings form supporting context
    2: 0.35,  // Characteristics support pattern
    3: 0.30,  // Distribution/severity secondary
    4: 0.25,  // Location context
    5: 0.95,  // Diagnoses NOW DOMINATE center
    6: 0.40,  // Questions/Guardians prominently active
  },
};

/**
 * EDGE VISIBILITY BY STAGE
 *
 * Which edge types are visible at each stage.
 * This controls which pathways glow in the sphere.
 *
 * Edge type examples:
 * 'finding→characteristic'
 * 'characteristic→syndrome'
 * 'diagnosis→diagnosis'
 * 'syndrome→diagnosis'
 * 'diagnosis→guardian'
 */
export const EDGE_VISIBILITY_MULTIPLIER = {
  [STAGE_1_IMAGE_EXPLORATION]: {
    'finding→characteristic': 1.0,   // Bright: exploring morphology
    'characteristic→characteristic': 0.5,
    'characteristic→distribution': 0.3,
    'finding→distribution': 0.2,
    'characteristic→syndrome': 0.1,   // Very dim: syndrome not yet relevant
    'distribution→syndrome': 0.05,
    'syndrome→diagnosis': 0.0,        // Hidden: diagnoses not relevant
    'diagnosis→diagnosis': 0.0,
    'diagnosis→guardian': 0.0,
  },

  [STAGE_2_PATTERN_CHARACTERIZATION]: {
    'finding→characteristic': 1.0,
    'characteristic→characteristic': 0.8,
    'characteristic→distribution': 0.7,  // Pattern emerging
    'finding→distribution': 0.5,
    'characteristic→syndrome': 0.3,      // Syndrome beginning to form
    'distribution→syndrome': 0.2,
    'syndrome→diagnosis': 0.05,          // Diagnoses still hidden
    'diagnosis→diagnosis': 0.0,
    'diagnosis→guardian': 0.0,
  },

  [STAGE_3_SYNDROME_RECOGNITION]: {
    'finding→characteristic': 0.9,   // Still important for context
    'characteristic→characteristic': 0.9,
    'characteristic→distribution': 0.8,
    'characteristic→syndrome': 0.95, // BRIGHT: syndrome is forming
    'distribution→syndrome': 0.8,
    'syndrome→diagnosis': 0.4,        // Diagnoses faintly visible
    'diagnosis→characteristic': 0.2,  // Back-links visible (diagnosis supports pattern)
    'diagnosis→diagnosis': 0.1,       // Competing diagnoses barely visible
    'diagnosis→guardian': 0.1,
  },

  [STAGE_4_DIFFERENTIAL_DIAGNOSIS]: {
    'finding→characteristic': 0.5,   // Context only
    'characteristic→syndrome': 0.7,  // Pattern context
    'syndrome→diagnosis': 0.9,        // BRIGHT: syndrome supports diagnosis
    'diagnosis→diagnosis': 0.95,      // BRIGHT: diagnoses compete
    'diagnosis→guardian': 0.85,       // BRIGHT: guardians are critical
    'diagnosis→characteristic': 0.6,  // Back-support visible
    'finding→diagnosis': 0.3,         // Direct finding→diagnosis weak
  },
};

/**
 * Helper: Determine edge type from source and target shells
 */
export function getEdgeType(sourceShell: number, targetShell: number): string {
  const shellNames = {
    1: 'finding',
    2: 'characteristic',
    3: 'distribution',
    4: 'location',
    5: 'diagnosis',
    6: 'guardian',
  };

  const source = shellNames[sourceShell] || 'unknown';
  const target = shellNames[targetShell] || 'unknown';
  return `${source}→${target}`;
}

/**
 * Helper: Get visibility multiplier for an edge in a given stage
 */
export function getEdgeVisibilityForStage(
  sourceShell: number,
  targetShell: number,
  stage: number
): number {
  const edgeType = getEdgeType(sourceShell, targetShell);
  const stageMultipliers = EDGE_VISIBILITY_MULTIPLIER[stage] || {};

  // Fallback if exact type not found: look for pattern matches
  if (stageMultipliers[edgeType] !== undefined) {
    return stageMultipliers[edgeType];
  }

  // Default fallback: 0.3 (visible but dim)
  return 0.3;
}

/**
 * Helper: Get stage label in Russian
 */
export function getStageLabelRussian(stage: number): string {
  return STAGE_LABELS[stage] || 'Неизвестный этап';
}
