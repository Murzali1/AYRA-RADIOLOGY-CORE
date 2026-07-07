/**
 * UNIVERSAL ACTIVATION ENGINE
 *
 * Deterministic activation of all 79 visual nodes based on clinical entities.
 *
 * Input: Array of entity IDs (from parser)
 * Output: VisualActivationState with explicit node and edge activation levels
 *
 * Pure function: Same input → identical output, every time.
 * No randomness, no semantics, no guessing.
 */

import { UNIVERSAL_ENTITY_REGISTRY, TOTAL_ENTITIES } from './universalEntityRegistry';
import { UNIVERSAL_EDGE_LOOKUP, UNIVERSAL_EDGE_REGISTRY } from './universalEdgeRegistry';

export interface UniversalActivationState {
  nodeActivation: Record<string, number>;       // Entity ID → activation level (0.0–1.0)
  edgeActivation: Record<string, number>;       // Edge ID → activation level
  activeEntities: string[];                     // Entities with activation > 0
  activatedByShell: Record<number, string[]>;   // Entities by shell
  cascadeHistory: Array<{                       // Tracing cascade for debugging
    step: number;
    source: string;
    target: string;
    weight: number;
  }>;
}

/**
 * MAIN ACTIVATION FUNCTION
 *
 * Deterministically activates all connected nodes based on input entities.
 *
 * Algorithm:
 * 1. Set input entities to 1.0
 * 2. For each activated node, activate all outgoing edges
 * 3. Propagate activation through target nodes (with edge weight)
 * 4. Continue until no new nodes exceed threshold
 */
export function activateUniversalEntities(
  entityIds: string[],
  cascadeMultiplier: number = 0.85
): UniversalActivationState {
  const nodeActivation: Record<string, number> = {};
  const edgeActivation: Record<string, number> = {};
  const activeEntities: string[] = [];
  const cascadeHistory: UniversalActivationState['cascadeHistory'] = [];

  // Initialize all nodes to 0
  for (const entity of UNIVERSAL_ENTITY_REGISTRY.byIndex) {
    nodeActivation[entity.id] = 0;
  }

  // Initialize all edges to 0
  for (const edge of UNIVERSAL_EDGE_REGISTRY) {
    edgeActivation[edge.id] = 0;
  }

  // STEP 1: Set primary activation for input entities
  let cascadeStep = 0;
  for (const entityId of entityIds) {
    if (!UNIVERSAL_ENTITY_REGISTRY.byId[entityId]) {
      console.warn(`[ACTIVATION] Unknown entity: ${entityId}`);
      continue;
    }
    nodeActivation[entityId] = 1.0; // Full activation for input
    activeEntities.push(entityId);
    console.log(`[ACTIVATION] Step ${cascadeStep++}: Input entity: ${entityId} = 1.0`);
  }

  // STEP 2: Cascade activation through edges
  // Keep cascading until no new activations occur
  let activationSpread = true;
  let maxIterations = 10; // Prevent infinite loops
  let iteration = 0;

  while (activationSpread && iteration < maxIterations) {
    activationSpread = false;
    iteration++;

    // For each currently active node
    for (const sourceId of Object.keys(nodeActivation)) {
      const sourceActivation = nodeActivation[sourceId];
      if (sourceActivation < 0.01) continue; // Skip inactive nodes

      // Get all outgoing edges from this node
      const outgoingEdges = UNIVERSAL_EDGE_LOOKUP.bySource[sourceId] || [];

      for (const edge of outgoingEdges) {
        // Calculate propagated activation
        const propagatedActivation = sourceActivation * cascadeMultiplier;

        // Only update if propagated activation is higher
        if (propagatedActivation > nodeActivation[edge.target]) {
          const oldActivation = nodeActivation[edge.target];
          nodeActivation[edge.target] = propagatedActivation;
          edgeActivation[edge.id] = edge.weight * sourceActivation;

          // Track this cascade step
          cascadeHistory.push({
            step: cascadeStep++,
            source: sourceId,
            target: edge.target,
            weight: edge.weight,
          });

          console.log(
            `[ACTIVATION] Step ${cascadeStep - 1}: ${sourceId} (${sourceActivation.toFixed(2)}) → ${edge.target} = ${propagatedActivation.toFixed(2)} (via ${edge.id})`
          );

          // Track new activation
          if (oldActivation === 0 && propagatedActivation > 0.01) {
            activeEntities.push(edge.target);
          }

          activationSpread = true;
        }
      }
    }
  }

  // Build activation by shell
  const activatedByShell: Record<number, string[]> = {
    1: [],
    2: [],
    3: [],
    4: [],
    5: [],
    6: [],
  };

  for (const entityId of activeEntities) {
    const entity = UNIVERSAL_ENTITY_REGISTRY.byId[entityId];
    if (entity) {
      activatedByShell[entity.shell].push(entityId);
    }
  }

  const uniqueActiveEntities = Array.from(new Set(activeEntities));

  console.log('[ACTIVATION] State computed:', {
    inputEntities: entityIds,
    totalActivatedNodes: uniqueActiveEntities.length,
    activatedByShell,
    cascadeSteps: cascadeHistory.length,
  });

  return {
    nodeActivation,
    edgeActivation,
    activeEntities: uniqueActiveEntities,
    activatedByShell,
    cascadeHistory,
  };
}

/**
 * DEBUG: Print activation state in human-readable format
 */
export function debugPrintActivationState(state: UniversalActivationState): void {
  console.log('\n════════════════════════════════════════════════════════════');
  console.log('🔍 UNIVERSAL ACTIVATION STATE');
  console.log('════════════════════════════════════════════════════════════\n');

  for (let shell = 1; shell <= 6; shell++) {
    const entities = state.activatedByShell[shell] || [];
    if (entities.length === 0) continue;

    console.log(`📍 SHELL ${shell}: ${entities.length} active nodes\n`);

    entities
      .map(id => ({
        id,
        entity: UNIVERSAL_ENTITY_REGISTRY.byId[id],
        activation: state.nodeActivation[id],
      }))
      .sort((a, b) => b.activation - a.activation)
      .forEach(({ id, entity, activation }) => {
        console.log(`  • ${entity?.label} (${id}): ${(activation * 100).toFixed(0)}%`);
      });

    console.log();
  }

  console.log('🔗 ACTIVE EDGES:\n');
  const activeEdges = UNIVERSAL_EDGE_REGISTRY.filter(e => state.edgeActivation[e.id] > 0.01);
  activeEdges.sort(
    (a, b) => state.edgeActivation[b.id] - state.edgeActivation[a.id]
  );
  activeEdges.slice(0, 15).forEach(edge => {
    console.log(`  ${edge.source} → ${edge.target}: ${(state.edgeActivation[edge.id] * 100).toFixed(0)}%`);
  });

  if (activeEdges.length > 15) {
    console.log(`  ... and ${activeEdges.length - 15} more edges\n`);
  }
}

/**
 * VALIDATION: Check registry integrity
 */
export function validateUniversalRegistry(): {
  valid: boolean;
  errors: string[];
  warnings: string[];
} {
  const errors: string[] = [];
  const warnings: string[] = [];

  // Check all edges reference existing entities
  for (const edge of UNIVERSAL_EDGE_REGISTRY) {
    if (!UNIVERSAL_ENTITY_REGISTRY.byId[edge.source]) {
      errors.push(`Edge ${edge.id}: source '${edge.source}' does not exist`);
    }
    if (!UNIVERSAL_ENTITY_REGISTRY.byId[edge.target]) {
      errors.push(`Edge ${edge.id}: target '${edge.target}' does not exist`);
    }
  }

  // Check all entities have unique indices
  const indices = new Set<number>();
  for (const entity of UNIVERSAL_ENTITY_REGISTRY.byIndex) {
    if (indices.has(entity.index)) {
      errors.push(`Duplicate index: ${entity.index}`);
    }
    indices.add(entity.index);
  }

  // Check for index gaps
  for (let i = 0; i < TOTAL_ENTITIES; i++) {
    if (!indices.has(i)) {
      errors.push(`Missing index: ${i}`);
    }
  }

  // Warning if any entity has no connections
  const connectedEntities = new Set<string>();
  for (const edge of UNIVERSAL_EDGE_REGISTRY) {
    connectedEntities.add(edge.source);
    connectedEntities.add(edge.target);
  }

  for (const entity of UNIVERSAL_ENTITY_REGISTRY.byIndex) {
    if (!connectedEntities.has(entity.id)) {
      warnings.push(`Unconnected entity: ${entity.id}`);
    }
  }

  const valid = errors.length === 0;

  if (valid) {
    console.log('✅ [VALIDATION] Universal registry is valid');
    console.log(`   - ${TOTAL_ENTITIES} entities`);
    console.log(`   - ${UNIVERSAL_EDGE_REGISTRY.length} edges`);
    console.log(`   - ${warnings.length} warnings`);
  } else {
    console.error('❌ [VALIDATION] Universal registry has errors:');
    errors.forEach(err => console.error(`   ${err}`));
  }

  if (warnings.length > 0) {
    console.warn('[VALIDATION] Warnings:');
    warnings.forEach(w => console.warn(`   ${w}`));
  }

  return { valid, errors, warnings };
}

/**
 * DETECT REASONING STAGE
 *
 * Determines which stage of clinical reasoning the physician is in.
 * Based on clinical COMPLETENESS of USER-PROVIDED entities, not activated-by-cascade.
 *
 * STAGE 1: IMAGE EXPLORATION
 *   - User explicitly stated at least 1 finding
 *   - But user has NOT stated characteristics/distribution/location
 *   - Example: "ground_glass" stated, but don't know extent/distribution
 *
 * STAGE 2: PATTERN CHARACTERIZATION
 *   - User stated finding + at least 1 characteristic/distribution/location
 *   - But pattern not yet complete
 *   - Syndrome not yet stable
 *
 * STAGE 3: SYNDROME RECOGNITION
 *   - User stated clear finding + characteristic pattern
 *   - Pattern forms recognizable morphological syndrome
 *   - Multiple diagnoses meaningfully activated (>= 2 with activation > 0.3)
 *   - But diagnoses not yet competing for dominance
 *
 * STAGE 4: DIFFERENTIAL DIAGNOSIS
 *   - Pattern is clear
 *   - At least 2+ diagnoses are meaningfully competing (activation > 0.4)
 *   - Ready for discriminating questions
 */
export function detectReasoningStage(
  activationState: UniversalActivationState,
  inputEntities: string[]
): number {
  const STAGE_1 = 1;
  const STAGE_2 = 2;
  const STAGE_3 = 3;
  const STAGE_4 = 4;

  // Count USER-PROVIDED entities (what physician explicitly stated)
  const userFindings = inputEntities.filter(id => {
    const entity = UNIVERSAL_ENTITY_REGISTRY.byId[id];
    return entity && entity.shell === 1;
  });

  const userCharacteristics = inputEntities.filter(id => {
    const entity = UNIVERSAL_ENTITY_REGISTRY.byId[id];
    return entity && entity.shell === 2;
  });

  const userDistributions = inputEntities.filter(id => {
    const entity = UNIVERSAL_ENTITY_REGISTRY.byId[id];
    return entity && entity.shell === 3;
  });

  const userLocations = inputEntities.filter(id => {
    const entity = UNIVERSAL_ENTITY_REGISTRY.byId[id];
    return entity && entity.shell === 4;
  });

  const totalUserInfo = userFindings.length + userCharacteristics.length + userDistributions.length + userLocations.length;

  // Count ACTIVATED diagnoses (from cascade)
  const activatedDiagnoses = activationState.activatedByShell[5] || [];
  const diagnosesByActivation = activatedDiagnoses
    .map(d => ({
      id: d,
      activation: activationState.nodeActivation[d] || 0,
    }))
    .sort((a, b) => b.activation - a.activation);

  // ============================================================
  // STAGE DETECTION: FINDING-BASED WITH DISTINCTIVE PATTERN MARKERS
  //
  // Stage progression based on:
  // 1. Number of findings
  // 2. Distinctive pattern combinations (e.g., honeycombing = highly specific for UIP)
  // ============================================================

  const hasCharacterization = userCharacteristics.length + userDistributions.length + userLocations.length > 0;

  // Check for distinctive pattern markers
  const hasHoneycombing = userFindings.some(id => id === 'honeycombing');
  const hasReticulation = userFindings.some(id => id === 'reticulation');
  const hasTraction = userFindings.some(id => id === 'traction_bronchiectasis');
  const hasConsolidation = userFindings.some(id => id === 'consolidation');
  const hasAirBronchogram = userFindings.some(id => id === 'air_bronchogram');

  // Distinctive pattern for UIP (highly specific)
  const isUIPPattern = hasHoneycombing && (hasTraction || hasReticulation);

  // STAGE 1: IMAGE EXPLORATION
  // Physician describes the finding, no morphological context yet
  if (userFindings.length === 0 || (userFindings.length === 1 && !hasCharacterization)) {
    return STAGE_1;
  }

  // STAGE 2: PATTERN CHARACTERIZATION
  // Physician has one finding + is adding morphological context
  // But pattern is not yet distinctive (single finding can have many explanations)
  if (userFindings.length === 1 && hasCharacterization) {
    return STAGE_2;
  }

  // STAGE 4: DIFFERENTIAL DIAGNOSIS (distinctive patterns)
  // Physician has identified a distinctive pattern that points to specific diagnoses
  // Examples: honeycombing+traction (UIP), consolidation+air bronchogram (OP/pneumonia)
  if (isUIPPattern || (hasConsolidation && hasAirBronchogram)) {
    return STAGE_4;
  }

  // STAGE 3: SYNDROME RECOGNITION
  // Physician has stated 2+ findings forming a recognizable pattern
  // Pattern begins to point toward specific syndromes but not yet highly distinctive
  if (userFindings.length >= 2) {
    return STAGE_3;
  }

  // Default fallback
  return STAGE_2;
}

/**
 * Helper: Check if a finding requires additional characteristics to be "complete"
 * Used by stage detection to determine if pattern is fully characterized
 */
function isFindingCharacterizationComplete(
  finding: string,
  characteristics: string[]
): boolean {
  // Map finding to required characteristics
  const characterizationRequirements: Record<string, string[]> = {
    ground_glass: ['consolidation', 'honeycombing', 'reticulation', 'air_trapping'],
    consolidation: ['air_bronchogram', 'ground_glass'],
    honeycombing: ['traction_bronchiectasis', 'reticulation'],
    reticulation: ['traction_bronchiectasis', 'honeycombing'],
    traction_bronchiectasis: ['honeycombing', 'reticulation'],
  };

  const required = characterizationRequirements[finding] || [];

  // At least one characteristic should be known for the finding
  return characteristics.some(c => required.includes(c));
}
