# CoreStateAdapter — Pure Transformation Architecture (REVISED)

**Status:** ✅ CORRECTED  
**Scope:** Transparent glass between AYRA's cognitive core and sphere visualization  
**Date:** 2026-07-08  
**Critical Change:** Adapter now receives EXPLICIT CoreState, not reconstructed state

---

## Executive Summary

**ARCHITECTURE CORRECTION**

Previously: Backend publishes `differential` → Adapter reconstructs `reasoningTrace`  
**NOW:** Backend publishes `CoreState` → Adapter transforms format only

CoreStateAdapter is a **pure format transformation layer** with zero independent logic.

**Key Guarantees:**
- ✅ Adapter receives explicit state from core (not reconstructed)
- ✅ Does NOT guess what core was thinking
- ✅ Does NOT build edges from supporting_findings
- ✅ Does NOT invert differential into entity lists
- ✅ Only transforms format for visualization

---

## Why This Matters

### The Problem (Old Design)

```
Backend Response
  ↓
Adapter INTERPRETS differential
Adapter RECONSTRUCTS reasoningTrace
Adapter BUILDS activeEdges
  ↓
Sphere uses adapter's guesses
```

**Issue:** If core changes internal structure, adapter's reconstruction becomes invalid. Bugs are hidden because adapter "made it work."

### The Solution (New Design)

```
CoreState (Explicit)
  ↓
Adapter TRANSFORMS (format only)
  ↓
VisualState
  ↓
Sphere uses exact core state
```

**Benefit:** If something looks wrong in sphere, it's wrong in core. No hidden reconstruction.

---

## CoreState Contract

This is what the cognitive core MUST publish:

```typescript
interface CoreState {
  // Entities core is currently reasoning about
  activeEntityIds: string[];

  // Entities core decided are most relevant
  focalEntityIds: string[];

  // Entities core explicitly rejected
  rejectedEntityIds: string[];

  // Relationships core identified (NOT inferred)
  activeEdges: Array<{
    source: string;
    target: string;
    type: 'supports' | 'conflicts' | 'suggests' | 'alternative' | 'excludes';
    reason?: string;
  }>;

  // Complete history of core's thinking (NOT reconstructed)
  reasoningTrace: Array<{
    event: string;
    entityId?: string;
    sequenceIndex?: number;
    data?: any;
  }>;

  // What core decided to ask next
  selectedQuestion?: {
    entityId: string;
    targetFeature: string;
    question: string;
    priority: 'critical' | 'high' | 'medium' | 'low';
  };

  // Safety system events
  guardianEvents: Array<{
    type: string;
    entityId?: string;
    reason: string;
  }>;

  // Core's self-assessment
  metadata: {
    totalFindingsCount: number;
    activeSyndromeCount: number;
    alternativeDiagnosesCount: number;
    confidenceInPrimary?: number;
    confidenceInAlternatives?: number;
  };
}
```

**Critical:** These fields are not inferred. They are core's explicit knowledge.

---

## Data Flow: Example

### Input: Explicit CoreState

```json
{
  "activeEntityIds": [
    "viral_pneumonia",
    "organizing_pneumonia",
    "ground_glass",
    "bilateral_distribution",
    "ggo_pattern",
    "q_traction_bronchiectasis",
    "right_upper_lobe"
  ],

  "focalEntityIds": ["viral_pneumonia"],

  "rejectedEntityIds": ["tuberculosis", "fibrosis"],

  "activeEdges": [
    { "source": "ground_glass", "target": "viral_pneumonia", "type": "supports" },
    { "source": "bilateral_distribution", "target": "viral_pneumonia", "type": "supports" },
    { "source": "lack_of_honeycombing", "target": "fibrosis", "type": "excludes" }
  ],

  "reasoningTrace": [
    { "event": "location_identified", "entityId": "right_upper_lobe", "sequenceIndex": 0 },
    { "event": "syndrome_detected", "entityId": "ggo_pattern", "sequenceIndex": 1 },
    { "event": "differential_primary", "entityId": "viral_pneumonia", "sequenceIndex": 2 },
    { "event": "differential_alternative", "entityId": "organizing_pneumonia", "sequenceIndex": 3 },
    { "event": "question_selected", "entityId": "q_traction_bronchiectasis", "sequenceIndex": 4 }
  ],

  "selectedQuestion": {
    "entityId": "q_traction_bronchiectasis",
    "targetFeature": "traction_bronchiectasis",
    "question": "Are there traction bronchiectasies visible?",
    "priority": "high"
  },

  "guardianEvents": [],

  "metadata": {
    "totalFindingsCount": 2,
    "activeSyndromeCount": 1,
    "alternativeDiagnosesCount": 2,
    "confidenceInPrimary": 0.7,
    "confidenceInAlternatives": 0.3
  }
}
```

**Key:** This is EXPLICIT core state. Not reconstructed. Core published this.

---

### Processing: CoreStateAdapter.adapt()

```typescript
// Pure format transformation
function adapt(coreState: CoreState): VisualState {
  // Step 1: Transform active entities into visual nodes
  const activeNodes = coreState.activeEntityIds.map(entityId => ({
    entityId,
    isFocal: coreState.focalEntityIds.includes(entityId),
    isRejected: false,
  }));

  // Step 2: Add rejected entities as fading nodes
  const rejectedNodes = coreState.rejectedEntityIds.map(entityId => ({
    entityId,
    isFocal: false,
    isRejected: true,
  }));

  // Step 3: Transform edges (pass through unchanged)
  const edges = coreState.activeEdges.map(edge => ({
    source: edge.source,
    target: edge.target,
    type: edge.type,
  }));

  // Step 4: Transform reasoning trace (pass through unchanged)
  const reasoningTimeline = coreState.reasoningTrace;

  // Step 5: Transform question (pass through unchanged)
  const question = coreState.selectedQuestion ? {
    entityId: coreState.selectedQuestion.entityId,
    targetFeature: coreState.selectedQuestion.targetFeature,
    birthDelayMs: 500, // Visual timing only
  } : undefined;

  // Step 6: Transform guardian alerts for display
  const guardianAlerts = coreState.guardianEvents.map(event => ({
    type: event.type,
    message: event.reason,
  }));

  return { activeNodes: [...activeNodes, ...rejectedNodes], edges, question, reasoningTimeline, guardianAlerts };
}
```

**Critical:** No logic. Only format transformation.

---

### Output: VisualState

```json
{
  "activeNodes": [
    { "entityId": "viral_pneumonia", "isFocal": true, "isRejected": false },
    { "entityId": "organizing_pneumonia", "isFocal": false, "isRejected": false },
    { "entityId": "ground_glass", "isFocal": false, "isRejected": false },
    { "entityId": "bilateral_distribution", "isFocal": false, "isRejected": false },
    { "entityId": "ggo_pattern", "isFocal": false, "isRejected": false },
    { "entityId": "q_traction_bronchiectasis", "isFocal": false, "isRejected": false },
    { "entityId": "right_upper_lobe", "isFocal": false, "isRejected": false },
    { "entityId": "tuberculosis", "isFocal": false, "isRejected": true },
    { "entityId": "fibrosis", "isFocal": false, "isRejected": true }
  ],

  "edges": [
    { "source": "ground_glass", "target": "viral_pneumonia", "type": "supports" },
    { "source": "bilateral_distribution", "target": "viral_pneumonia", "type": "supports" },
    { "source": "lack_of_honeycombing", "target": "fibrosis", "type": "excludes" }
  ],

  "question": {
    "entityId": "q_traction_bronchiectasis",
    "targetFeature": "traction_bronchiectasis",
    "birthDelayMs": 500
  },

  "reasoningTimeline": [
    { "event": "location_identified", "entityId": "right_upper_lobe", "sequenceIndex": 0 },
    { "event": "syndrome_detected", "entityId": "ggo_pattern", "sequenceIndex": 1 },
    { "event": "differential_primary", "entityId": "viral_pneumonia", "sequenceIndex": 2 },
    { "event": "differential_alternative", "entityId": "organizing_pneumonia", "sequenceIndex": 3 },
    { "event": "question_selected", "entityId": "q_traction_bronchiectasis", "sequenceIndex": 4 }
  ],

  "guardianAlerts": []
}
```

**Property:** All values are from CoreState. Nothing invented.

---

## Consumption: Sphere Rendering

```typescript
// Sphere receives exact core state (transformed for rendering)
const visualState = CoreStateAdapter.adapt(coreState);

// For each node, look up in UniversalEntityRegistry
for (const node of visualState.activeNodes) {
  const entity = UNIVERSAL_ENTITY_REGISTRY.byId[node.entityId];
  
  // Apply visual properties based on core's state
  node.opacity = node.isFocal ? 1.0 : (node.isRejected ? 0.3 : 0.8);
  node.brightness = node.isFocal ? 1.0 : 0.7;
  node.scale = node.isFocal ? 1.0 : 0.95;
}

// Render edges from core's reasoning
for (const edge of visualState.edges) {
  drawLine(
    UNIVERSAL_ENTITY_REGISTRY.byId[edge.source].position,
    UNIVERSAL_ENTITY_REGISTRY.byId[edge.target].position,
    edge.type
  );
}

// Render question (core decided this should be asked)
if (visualState.question) {
  scheduleQuestionBirth(visualState.question.entityId, 500);
}

// Show reasoning trace
for (const event of visualState.reasoningTimeline) {
  console.log(`[${event.event}] ${event.entityId}`);
}
```

---

## Verification: Adapter Purity

### What Adapter Does NOT Do

✅ **Does NOT decide what is focal**
- Core decides: `focalEntityIds = [viral_pneumonia]`
- Adapter passes through: `isFocal = focalEntityIds.includes(entityId)`
- Adapter does NOT rerank, reorder, or reinterpret

✅ **Does NOT build edges**
- Core identifies: `activeEdges = [{source, target, type}]`
- Adapter passes through: `edges = activeEdges`
- Adapter does NOT infer relationships from supporting_findings

✅ **Does NOT reconstruct reasoning**
- Core publishes: `reasoningTrace = [{event, entityId, sequenceIndex}]`
- Adapter passes through: `reasoningTimeline = reasoningTrace`
- Adapter does NOT invert differential or extract events

✅ **Does NOT determine rejected entities**
- Core decides: `rejectedEntityIds = [tuberculosis, fibrosis]`
- Adapter marks: `isRejected = rejectedEntityIds.includes(entityId)`
- Adapter does NOT guess which diagnoses to reject

✅ **Does NOT invent entities**
- If entity not in CoreState, it's not in VisualState
- Adapter only transforms what core published

### Output Validation

```typescript
// Adapter includes validation to ensure NO logic crept in
const validation = CoreStateAdapter.validate(visualState);

// Checks:
// - All edges reference entities in activeNodes
// - No orphaned entities
// - No self-referential edges
// - No synthetic connections
```

---

## Files Changed

### New Files

| File | Purpose |
|------|---------|
| `frontend-v2/src/adapters/CoreState.ts` | CoreState contract definition (interfaces) |
| `frontend-v2/src/adapters/CoreStateAdapter.ts` | Pure transformation (50 LOC) |
| `frontend-v2/src/adapters/CoreStateAdapter.test.ts` | Transformation test (150 LOC) |

### Backend Changes Required

| File | Change |
|------|--------|
| Backend `/analyze` endpoint | Must return `CoreState` instead of differential-only response |
| Differential engine | Must populate `CoreState.activeEdges`, `CoreState.reasoningTrace` |
| Question engine | Must populate `CoreState.selectedQuestion` |
| Syndrome engine | Must publish detected syndromes via `CoreState` |
| Guardian system | Must publish events via `CoreState.guardianEvents` |

---

## Architecture Benefits

**Transparency:** If sphere displays wrong state, it's core's bug (not adapter's reconstruction error)

**Stability:** Core can change reasoning algorithm without breaking adapter

**Debuggability:** Adapter output exactly mirrors core state (no hidden transformations)

**Testability:** Adapter is pure function (same input = same output, no side effects)

**Maintainability:** Adapter code is obvious (format transformation, nothing more)

---

## Next Phase: Backend Integration

Core must explicitly publish CoreState:

```python
# Example: diagnostic_engine.py
def analyze(self, ct_data) -> CoreState:
  # Run reasoning
  active_entities = [...]
  focal_entities = [...]
  edges = [...]
  trace = [...]
  
  # Publish complete state (NOT reconstructed by adapter)
  return CoreState(
    activeEntityIds=active_entities,
    focalEntityIds=focal_entities,
    rejectedEntityIds=rejected,
    activeEdges=edges,
    reasoningTrace=trace,
    selectedQuestion=question,
    guardianEvents=safety_events,
    metadata=self_assessment,
  )
```

Adapter then receives this explicit state and simply formats it.

---

## Conclusion

**CoreStateAdapter is now "transparent glass" literally:**
- It transforms data format
- It does not interpret meaning
- It does not reconstruct logic
- It does not invent state

The sphere sees exactly what core decided. No approximation. No guessing. No hidden reconstruction.

**Core publishes truth. Adapter formats it. Sphere visualizes it.**
