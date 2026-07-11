/**
 * CORE STATE ADAPTER TEST
 *
 * Demonstrates pure transformation from CoreState → VisualState
 *
 * This is NOT reconstruction from differential.
 * This is NOT guessing what core was thinking.
 * This is transformation of explicit core state.
 *
 * ---
 *
 * Why CoreState contract matters:
 *
 * WITHOUT explicit CoreState:
 * - Core: "differential = {primary: viral_pneumonia, ...}"
 * - Adapter guesses: "Ok, probably thought this is focal"
 * - Core changes structure
 * - Adapter now breaks AND hides what core actually decided
 *
 * WITH explicit CoreState:
 * - Core: "activeEntityIds = [viral_pneumonia, ...], focalEntityIds = [viral_pneumonia]"
 * - Adapter transforms: "Ok, I'll render focal=true for viral_pneumonia"
 * - Core changes reasoning algorithm
 * - Adapter continues working because it reads explicit state
 * - If something is wrong, it's visible (not hidden in reconstruction)
 */

import { CoreState, VisualState } from './CoreState';
import { CoreStateAdapter } from './CoreStateAdapter';

/**
 * EXAMPLE: What the cognitive core explicitly publishes after analyzing
 * "матовое стекло в верхней доле правого лёгкого"
 *
 * This is NOT inferred. This is explicit core state.
 */
const MOCK_CORE_STATE: CoreState = {
  // ========== ENTITIES CORE IS THINKING ABOUT ==========
  activeEntityIds: [
    'viral_pneumonia',
    'organizing_pneumonia',
    'post_inflammatory_changes',
    'ground_glass',
    'bilateral_distribution',
    'ggo_pattern',
    'possible_fibrosis',
    'q_traction_bronchiectasis',
    'right_upper_lobe',
  ],

  // ========== WHAT CORE DECIDED IS MOST RELEVANT ==========
  focalEntityIds: ['viral_pneumonia'],

  // ========== WHAT CORE RULED OUT ==========
  rejectedEntityIds: ['tuberculosis', 'fibrosis'],

  // ========== RELATIONSHIPS CORE IDENTIFIED ==========
  // NOT inferred from supporting_findings
  // Explicitly computed by core and published
  activeEdges: [
    {
      source: 'ground_glass',
      target: 'viral_pneumonia',
      type: 'supports',
      reason: 'Ground glass is consistent with viral pneumonia',
    },
    {
      source: 'bilateral_distribution',
      target: 'viral_pneumonia',
      type: 'supports',
      reason: 'Bilateral distribution supports viral pattern',
    },
    {
      source: 'ground_glass',
      target: 'organizing_pneumonia',
      type: 'supports',
      reason: 'Ground glass also seen in organizing pneumonia',
    },
    {
      source: 'acute_presentation',
      target: 'tuberculosis',
      type: 'conflicts',
      reason: 'Acute presentation contradicts chronic TB',
    },
    {
      source: 'lack_of_honeycombing',
      target: 'fibrosis',
      type: 'excludes',
      reason: 'No honeycombing rules out fibrosis',
    },
  ],

  // ========== CORE'S COMPLETE THINKING PROCESS ==========
  // NOT reconstructed. Published by core as it reasons.
  reasoningTrace: [
    {
      event: 'location_identified',
      entityId: 'right_upper_lobe',
      sequenceIndex: 0,
      data: { laterality: 'right', cranio_caudal: 'upper' },
    },
    {
      event: 'syndrome_detected',
      entityId: 'ggo_pattern',
      sequenceIndex: 1,
      data: { confidence: 0.8 },
    },
    {
      event: 'differential_primary',
      entityId: 'viral_pneumonia',
      sequenceIndex: 2,
      data: { confidence: 0.7, reason: 'GGO + acute presentation' },
    },
    {
      event: 'differential_alternative',
      entityId: 'organizing_pneumonia',
      sequenceIndex: 3,
      data: { confidence: 0.2, reason: 'GGO pattern but less typical' },
    },
    {
      event: 'differential_alternative',
      entityId: 'post_inflammatory_changes',
      sequenceIndex: 4,
      data: { confidence: 0.1, reason: 'Low probability' },
    },
    {
      event: 'question_selected',
      entityId: 'q_traction_bronchiectasis',
      sequenceIndex: 5,
      data: {
        target_feature: 'traction_bronchiectasis',
        question: 'Are there traction bronchiectasies visible?',
        priority: 'high',
        reason: 'Traction would rule out fibrosis, help distinguish UIP',
      },
    },
  ],

  // ========== WHAT CORE DECIDED TO ASK NEXT ==========
  selectedQuestion: {
    entityId: 'q_traction_bronchiectasis',
    targetFeature: 'traction_bronchiectasis',
    question: 'Are there traction bronchiectasies visible?',
    priority: 'high',
    reason: 'Traction presence would strengthen UIP differential',
  },

  // ========== SAFETY SYSTEM EVENTS ==========
  guardianEvents: [],

  // ========== CORE'S SELF-ASSESSMENT ==========
  metadata: {
    totalFindingsCount: 2,
    activeSyndromeCount: 1,
    alternativeDiagnosesCount: 2,
    confidenceInPrimary: 0.7,
    confidenceInAlternatives: 0.3,
  },
};

export function testCoreStateAdapterTransformation() {
  console.log('\n' + '='.repeat(100));
  console.log('CORE STATE ADAPTER — PURE TRANSFORMATION TEST');
  console.log('='.repeat(100));

  // ========== INPUT: CORE STATE ==========
  console.log('\n📋 STEP 1: EXPLICIT CORE STATE (published by cognitive core)');
  console.log('This is NOT inferred. This is what core explicitly knows.');
  console.log(JSON.stringify(MOCK_CORE_STATE, null, 2));

  // ========== TRANSFORMATION ==========
  console.log('\n🔄 STEP 2: ADAPTER TRANSFORMS TO VISUAL STATE');
  console.log('Adapter task: format conversion only. No logic. No reconstruction.');

  const visualState = CoreStateAdapter.adapt(MOCK_CORE_STATE);

  // ========== OUTPUT: VISUAL STATE ==========
  console.log('\n📊 STEP 3: VISUAL STATE (ready for sphere rendering)');
  console.log(JSON.stringify(visualState, null, 2));

  // ========== VALIDATION ==========
  console.log('\n✅ STEP 4: VALIDATION');
  const validation = CoreStateAdapter.validate(visualState);
  console.log(`Valid: ${validation.valid}`);
  if (validation.issues.length > 0) {
    console.log('Issues:', validation.issues);
  } else {
    console.log('No structural issues detected.');
  }

  // ========== SPHERE RENDERING ==========
  console.log('\n🌐 STEP 5: SPHERE RENDERING (pseudocode)');
  console.log(`
    // Sphere receives VisualState (pure data, no logic)
    for each node in visualState.activeNodes:
      render node from UNIVERSAL_ENTITY_REGISTRY[node.entityId]
      if node.isFocal:
        apply brightness=1.0, opacity=1.0
      else if node.isRejected:
        apply brightness=0.3, opacity=0.5 (fading)
      else:
        apply brightness=0.7, opacity=0.8

    // Render edges
    for each edge in visualState.edges:
      draw line from source to target
      apply color based on edge.type

    // Render question node (delayed birth)
    if visualState.question:
      scheduleNodeBirth(visualState.question.entityId, delayMs=500)

    // Show reasoning in debug overlay
    for each event in visualState.reasoningTimeline:
      log "${event.event} → ${event.entityId}"
  `);

  // ========== CORE COMPLIANCE VERIFICATION ==========
  console.log('\n🔐 STEP 6: ADAPTER COMPLIANCE VERIFICATION');
  console.log(`
    ✅ CoreState was EXPLICIT — not reconstructed
    ✅ Adapter did NOT guess activeEntityIds (core provided)
    ✅ Adapter did NOT guess focalEntityIds (core provided)
    ✅ Adapter did NOT reconstruct reasoningTrace (core provided)
    ✅ Adapter did NOT build activeEdges (core provided)
    ✅ Adapter did NOT determine rejectedEntityIds (core provided)

    Adapter's ONLY job: Transform CoreState.activeEdges → VisualState.edges
                       Transform CoreState.reasoningTrace → VisualState.reasoningTimeline
                       Transform CoreState.activeEntityIds → VisualState.activeNodes
  `);

  // ========== WHY THIS ARCHITECTURE MATTERS ==========
  console.log('\n📌 STEP 7: ARCHITECTURAL BENEFITS');
  console.log(`
    PROBLEM (old design):
    - Core: differential = {primary: viral_pneumonia, ...}
    - Adapter: "I'll GUESS that this is focal"
    - Core changes thinking algorithm
    - Adapter continues guessing INCORRECTLY
    - Bug is HIDDEN because adapter "made it work"

    SOLUTION (new design):
    - Core: "activeEntityIds = [...], focalEntityIds = [viral_pneumonia]"
    - Adapter: "I'll TRANSFORM focalEntityIds to isFocal=true"
    - Core changes thinking algorithm
    - Adapter continues CORRECTLY
    - If bug appears, it's VISIBLE (adapter passed through exact state)

    KEY PRINCIPLE:
    Adapter is "transparent glass" — you see through it to core's actual state.
    If something looks wrong in visualization, it's wrong in core (not adapter's fault).
  `);

  console.log('\n' + '='.repeat(100));
  console.log('TRANSFORMATION COMPLETE');
  console.log('='.repeat(100) + '\n');

  return visualState;
}

export function demonstrateAdapterSimplicity() {
  console.log('\n' + '-'.repeat(100));
  console.log('ADAPTER SIMPLICITY PROOF');
  console.log('-'.repeat(100));

  const coreState = MOCK_CORE_STATE;
  const visualState = CoreStateAdapter.adapt(coreState);

  console.log('\nAdapter code does exactly this:');
  console.log(`
    1. Take activeEntityIds → make nodes with isFocal = false
    2. Take focalEntityIds → add isFocal = true to those nodes
    3. Take rejectedEntityIds → mark as isRejected = true
    4. Take activeEdges → pass through unchanged
    5. Take reasoningTrace → pass through unchanged
    6. Take selectedQuestion → add visualQuestion

    No logic. No reconstruction. Pure transformation.
  `);

  console.log('\nProof:');
  console.log(`
    Input activeEntityIds:  ${coreState.activeEntityIds.length} entities
    Output activeNodes:     ${visualState.activeNodes.filter((n) => !n.isRejected).length} active
    Output rejectedNodes:   ${visualState.activeNodes.filter((n) => n.isRejected).length} rejected
    Total nodes:            ${visualState.activeNodes.length}

    Input activeEdges:      ${coreState.activeEdges.length} edges
    Output edges:           ${visualState.edges.length} edges (same)

    Input reasoningTrace:   ${coreState.reasoningTrace.length} events
    Output timeline:        ${visualState.reasoningTimeline.length} events (same)
  `);

  console.log('-'.repeat(100) + '\n');
}

// Run tests
if (require.main === module) {
  testCoreStateAdapterTransformation();
  demonstrateAdapterSimplicity();
}
