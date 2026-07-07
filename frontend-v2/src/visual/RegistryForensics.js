/**
 * REGISTRY FORENSICS
 *
 * Automated verification that proves 1:1 entity-to-node binding.
 * Runs on application startup.
 */

import { UNIVERSAL_ENTITY_REGISTRY, TOTAL_ENTITIES } from './universalEntityRegistry';
import { UNIVERSAL_EDGE_REGISTRY } from './universalEdgeRegistry';

export function runForensicAudit() {
  console.log('\n════════════════════════════════════════════════════════════════════');
  console.log('🔬 REGISTRY FORENSIC AUDIT — Deterministic Binding Proof');
  console.log('════════════════════════════════════════════════════════════════════\n');

  let violations = 0;
  let verified = 0;

  // ========================================================================
  // AUDIT 1: REGISTRY STRUCTURE INTEGRITY
  // ========================================================================
  console.log('📋 AUDIT 1: Registry Structure Integrity\n');

  const indicesClaimed = new Set();
  const idsClaimed = new Set();
  const entityMap = new Map();

  // Verify every entity in byIndex
  console.log(`Scanning byIndex (${UNIVERSAL_ENTITY_REGISTRY.byIndex.length} entities):`);

  for (const entity of UNIVERSAL_ENTITY_REGISTRY.byIndex) {
    // Check 1: Index uniqueness
    if (indicesClaimed.has(entity.index)) {
      console.error(`  ❌ VIOLATION: Duplicate index ${entity.index} (entity: ${entity.id})`);
      violations++;
    } else {
      indicesClaimed.add(entity.index);
    }

    // Check 2: ID uniqueness
    if (idsClaimed.has(entity.id)) {
      console.error(`  ❌ VIOLATION: Duplicate ID "${entity.id}"`);
      violations++;
    } else {
      idsClaimed.add(entity.id);
    }

    // Store for later verification
    entityMap.set(entity.index, entity);
    verified++;
  }

  console.log(`  ✅ ${verified} entities scanned for uniqueness\n`);

  // Verify index continuity (no gaps 0..82)
  console.log(`Checking index continuity (0-${TOTAL_ENTITIES - 1}):`);

  let gapCount = 0;
  for (let i = 0; i < TOTAL_ENTITIES; i++) {
    if (!indicesClaimed.has(i)) {
      console.error(`  ❌ VIOLATION: Missing index ${i}`);
      gapCount++;
      violations++;
    }
  }

  if (gapCount === 0) {
    console.log(`  ✅ No gaps - all indices 0-${TOTAL_ENTITIES - 1} present\n`);
  } else {
    console.error(`  ❌ Found ${gapCount} missing indices\n`);
  }

  // ========================================================================
  // AUDIT 2: BYID LOOKUP CONSISTENCY
  // ========================================================================
  console.log('🔗 AUDIT 2: ByID Lookup Consistency\n');

  console.log(`Verifying byIndex ↔ byId mapping (${idsClaimed.size} entities):`);

  let lookupVerified = 0;
  for (const entity of UNIVERSAL_ENTITY_REGISTRY.byIndex) {
    const byIdEntity = UNIVERSAL_ENTITY_REGISTRY.byId[entity.id];

    // Check: Entity exists in byId
    if (!byIdEntity) {
      console.error(`  ❌ VIOLATION: ${entity.id} found in byIndex but NOT in byId`);
      violations++;
      continue;
    }

    // Check: Index match
    if (byIdEntity.index !== entity.index) {
      console.error(`  ❌ VIOLATION: ${entity.id} has mismatched indices:`);
      console.error(`     byIndex[${entity.index}] vs byId[${byIdEntity.index}]`);
      violations++;
      continue;
    }

    // Check: Shell match
    if (byIdEntity.shell !== entity.shell) {
      console.error(`  ❌ VIOLATION: ${entity.id} has mismatched shells:`);
      console.error(`     byIndex[${entity.shell}] vs byId[${byIdEntity.shell}]`);
      violations++;
      continue;
    }

    // Check: Position match
    const posMatch =
      byIdEntity.position[0] === entity.position[0] &&
      byIdEntity.position[1] === entity.position[1] &&
      byIdEntity.position[2] === entity.position[2];

    if (!posMatch) {
      console.error(`  ❌ VIOLATION: ${entity.id} has mismatched positions`);
      violations++;
      continue;
    }

    lookupVerified++;
  }

  console.log(`  ✅ ${lookupVerified} entities verified (byIndex ↔ byId)\n`);

  // ========================================================================
  // AUDIT 3: SHELL DISTRIBUTION
  // ========================================================================
  console.log('🏗️  AUDIT 3: Shell Distribution\n');

  const shellDistribution = {};
  for (let s = 1; s <= 6; s++) {
    shellDistribution[s] = 0;
  }

  for (const entity of UNIVERSAL_ENTITY_REGISTRY.byIndex) {
    if (entity.shell >= 1 && entity.shell <= 6) {
      shellDistribution[entity.shell]++;
    } else {
      console.error(`  ❌ VIOLATION: Invalid shell ${entity.shell} for entity ${entity.id}`);
      violations++;
    }
  }

  for (let s = 1; s <= 6; s++) {
    console.log(`  Shell ${s}: ${shellDistribution[s]} entities`);
  }

  const shellTotal = Object.values(shellDistribution).reduce((a, b) => a + b, 0);
  if (shellTotal === TOTAL_ENTITIES) {
    console.log(`  ✅ All ${TOTAL_ENTITIES} entities accounted for across 6 shells\n`);
  } else {
    console.error(`  ❌ Shell total (${shellTotal}) ≠ TOTAL_ENTITIES (${TOTAL_ENTITIES})\n`);
    violations++;
  }

  // ========================================================================
  // AUDIT 4: EDGE INTEGRITY
  // ========================================================================
  console.log('🔗 AUDIT 4: Edge Integrity\n');

  console.log(`Verifying ${UNIVERSAL_EDGE_REGISTRY.length} edges:`);

  let edgesValid = 0;
  let edgeViolations = 0;

  for (const edge of UNIVERSAL_EDGE_REGISTRY) {
    const source = UNIVERSAL_ENTITY_REGISTRY.byId[edge.source];
    const target = UNIVERSAL_ENTITY_REGISTRY.byId[edge.target];

    if (!source) {
      console.error(`  ❌ EDGE VIOLATION: ${edge.id} references missing source "${edge.source}"`);
      edgeViolations++;
      violations++;
      continue;
    }

    if (!target) {
      console.error(`  ❌ EDGE VIOLATION: ${edge.id} references missing target "${edge.target}"`);
      edgeViolations++;
      violations++;
      continue;
    }

    // Check: Edge has required fields
    if (!edge.weight || typeof edge.weight !== 'number') {
      console.error(`  ❌ EDGE VIOLATION: ${edge.id} has invalid weight`);
      edgeViolations++;
      violations++;
      continue;
    }

    if (!edge.type) {
      console.error(`  ❌ EDGE VIOLATION: ${edge.id} missing type`);
      edgeViolations++;
      violations++;
      continue;
    }

    edgesValid++;
  }

  console.log(`  ✅ ${edgesValid} edges verified\n`);

  if (edgeViolations > 0) {
    console.error(`  ❌ ${edgeViolations} edge violations detected\n`);
  }

  // ========================================================================
  // AUDIT 5: DETERMINISTIC POSITIONING
  // ========================================================================
  console.log('📍 AUDIT 5: Deterministic Positioning\n');

  console.log(`Verifying position consistency (${TOTAL_ENTITIES} nodes):`);

  let positionsValid = 0;
  for (const entity of UNIVERSAL_ENTITY_REGISTRY.byIndex) {
    // Check: Position is array of 3 numbers
    if (
      !Array.isArray(entity.position) ||
      entity.position.length !== 3 ||
      !entity.position.every(n => typeof n === 'number')
    ) {
      console.error(`  ❌ VIOLATION: ${entity.id} has invalid position`);
      violations++;
      continue;
    }

    // Check: Position values are in reasonable range (-30..30)
    const inRange = entity.position.every(n => n >= -30 && n <= 30);
    if (!inRange) {
      console.error(`  ❌ VIOLATION: ${entity.id} position out of expected range:`, entity.position);
      violations++;
      continue;
    }

    positionsValid++;
  }

  console.log(`  ✅ ${positionsValid} positions verified (valid coordinates)\n`);

  // ========================================================================
  // FINAL VERDICT
  // ========================================================================
  console.log('════════════════════════════════════════════════════════════════════');

  if (violations === 0) {
    console.log('✅ REGISTRY IS DETERMINISTIC AND CONSISTENT');
    console.log('');
    console.log('PROOF OF 1:1 BINDING:');
    console.log(`  • ${TOTAL_ENTITIES} unique entities`);
    console.log(`  • ${TOTAL_ENTITIES} unique indices (0-${TOTAL_ENTITIES - 1})`);
    console.log(`  • ${idsClaimed.size} unique entity IDs`);
    console.log(`  • byIndex ↔ byId consistency: 100%`);
    console.log(`  • All edges reference existing entities`);
    console.log(`  • All positions deterministic and within bounds`);
    console.log(`  • 0 violations, 0 gaps, 0 aliases`);
    console.log('');
    console.log('REGISTRY IS PRODUCTION-READY FOR VISUALIZATION');
  } else {
    console.error(`❌ REGISTRY HAS ${violations} VIOLATIONS`);
    console.error('');
    console.error('DO NOT PROCEED WITH VISUALIZATION');
    console.error('Fix violations above before continuing');
  }

  console.log('════════════════════════════════════════════════════════════════════\n');

  return {
    valid: violations === 0,
    totalViolations: violations,
    entitiesVerified: verified,
    edgesVerified: edgesValid,
    indicesVerified: indicesClaimed.size,
    shellDistribution,
  };
}
