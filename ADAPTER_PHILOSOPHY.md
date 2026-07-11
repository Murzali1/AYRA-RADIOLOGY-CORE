# CoreStateAdapter Philosophy

## The Core Question

How much thinking should the adapter do?

---

## Two Approaches

### ❌ RECONSTRUCTION MODEL (Old)

**Assumption:** Backend thinks in one format. Adapter must reconstruct visible thoughts.

```
Backend publishes:
{
  differential: {
    primary_candidate: "viral_pneumonia",
    alternative_candidates: [...]
  }
}

Adapter thinks:
"The backend said viral_pneumonia is primary.
So I'll mark it as focal.
And I'll build edges from supporting_findings.
And I'll create a reasoningTrace by inferring what probably happened."

Result: Reconstructed state
```

**Problem:** Adapter becomes an intelligence engine.

If backend changes how it represents state, adapter's reconstruction breaks.
If adapter's reconstruction is wrong, the bug is HIDDEN (adapter made it work anyway).

### ✅ TRANSPARENCY MODEL (New)

**Assumption:** Backend publishes explicit state. Adapter just transforms format.

```
Backend publishes:
{
  activeEntityIds: [...],
  focalEntityIds: ["viral_pneumonia"],
  activeEdges: [...],
  reasoningTrace: [...]
}

Adapter transforms:
"activeEntityIds → make nodes
focalEntityIds → set isFocal=true
activeEdges → pass through
reasoningTrace → pass through"

Result: Exact core state, formatted for visualization
```

**Benefit:** Adapter becomes a format transcoder.

If core changes thinking, adapter still works (same output format).
If something looks wrong in sphere, bug is VISIBLE (it's core's state).

---

## Key Difference

### RECONSTRUCTION MODEL

Adapter says: "I'll GUESS what core was thinking based on the differential"

Problem:
- Adapter's guess might be wrong
- When wrong, it HIDES the core's actual state
- Bugs are buried in adapter reconstruction

### TRANSPARENCY MODEL

Adapter says: "Core will TELL me what it was thinking, I'll just format it"

Benefit:
- Adapter's output directly reflects core's state
- No approximation, no guessing
- Bugs are VISIBLE (not hidden in reconstruction)

---

## Real Example

### Case: Core decides UIP is not viable

**RECONSTRUCTION MODEL:**
```
Backend returns:
{
  differential: {
    primary_candidate: "viral_pneumonia",
    alternative_candidates: [],
    supporting_findings: {...},
    conflicting_findings: {
      uip: ["lack_of_honeycombing", "no_traction_bronchiectasis"]
    }
  }
}

Adapter INFERS:
"Ok, I see UIP has conflicting findings.
I'll mark it as fading.
I'll create edges saying these findings conflict with UIP."

Result: Adapter reconstructed the rejection
```

**Problem:** If core later adds UIP back (because physician provided more info), adapter's reconstruction becomes stale.

**TRANSPARENCY MODEL:**
```
Backend returns:
{
  activeEntityIds: ["viral_pneumonia"],
  rejectedEntityIds: ["uip"],
  activeEdges: [
    {source: "lack_of_honeycombing", target: "uip", type: "excludes"},
    {source: "no_traction_bronchiectasis", target: "uip", type: "excludes"}
  ],
  reasoningTrace: [
    {event: "differential_primary", entityId: "viral_pneumonia"},
    {event: "differential_blocked", entityId: "uip", reason: "missing mandatory findings"}
  ]
}

Adapter TRANSFORMS:
"activeEntityIds → make nodes
rejectedEntityIds → mark isRejected=true
activeEdges → pass through
reasoningTrace → pass through"

Result: Exact core state
```

**Benefit:** When core later reconsiders UIP, it updates the CoreState. Adapter doesn't need to know WHY. It just reformats.

---

## Design Pattern

### Anti-Pattern: Adapter as Intelligence

```typescript
class BadAdapter {
  adapt(differential) {
    // Adapter is trying to be smart
    const focal = differential.primary_candidate;
    const alternatives = differential.alternative_candidates;
    const edges = this.buildEdgesFromSupportingFindings(differential);
    const trace = this.reconstructTraceFromDifferential(differential);
    
    return { focal, alternatives, edges, trace };
  }
}
```

**Problem:** Adapter has its own intelligence. It interprets. It guesses.

### Pattern: Adapter as Transcoder

```typescript
class GoodAdapter {
  adapt(coreState) {
    // Adapter is just transforming format
    return {
      activeNodes: coreState.activeEntityIds.map(id => ({
        entityId: id,
        isFocal: coreState.focalEntityIds.includes(id),
        isRejected: coreState.rejectedEntityIds.includes(id),
      })),
      edges: coreState.activeEdges,  // Pass through
      reasoningTimeline: coreState.reasoningTrace,  // Pass through
      question: coreState.selectedQuestion,  // Pass through
    };
  }
}
```

**Benefit:** Adapter only transforms, doesn't interpret.

---

## The "Transparent Glass" Principle

**Glass property:** You can see through it to what's behind.

**CoreStateAdapter = transparent glass:**

```
You look at sphere visualization
↓
You see the sphere rendering
↓
Through the adapter (transparent)
↓
You see exactly what core decided
```

Nothing is hidden. Nothing is reconstructed. Nothing is approximated.

---

## Contract Between Core and Adapter

### Core's Responsibility

Core MUST:
- ✅ Compute activeEntityIds (not adapter)
- ✅ Compute focalEntityIds (not adapter)
- ✅ Compute rejectedEntityIds (not adapter)
- ✅ Compute activeEdges (not adapter)
- ✅ Compute reasoningTrace (not adapter)
- ✅ Publish CoreState with all these fields

### Adapter's Responsibility

Adapter MUST:
- ✅ Transform activeEntityIds → nodes
- ✅ Transform focalEntityIds → isFocal flags
- ✅ Transform rejectedEntityIds → isRejected flags
- ✅ Pass through activeEdges unchanged
- ✅ Pass through reasoningTrace unchanged

Adapter MUST NOT:
- ❌ Guess which entities are focal
- ❌ Build edges from supporting_findings
- ❌ Reconstruct reasoningTrace
- ❌ Infer which entities are rejected
- ❌ Add new entities
- ❌ Create new edges

---

## When Design is Wrong

You know the design is wrong if adapter code contains:

```typescript
// ❌ BAD: Adapter inferring what core might have thought
if (differential.primary_candidate === "viral_pneumonia") {
  focal = "viral_pneumonia";  // GUESSING
}

// ❌ BAD: Adapter building edges from supporting findings
for (const finding of supporting_findings[diagnosis]) {
  edges.push({source: finding, target: diagnosis});  // INFERRING
}

// ❌ BAD: Adapter reconstructing reasoning
reasoningTrace.push({
  event: "differential_primary",
  entityId: differential.primary_candidate
});  // RECONSTRUCTING
```

---

## When Design is Correct

Adapter code should be trivial:

```typescript
// ✅ GOOD: Adapter simply formats
return {
  activeNodes: coreState.activeEntityIds.map(id => ({
    entityId: id,
    isFocal: coreState.focalEntityIds.includes(id),
    isRejected: coreState.rejectedEntityIds.includes(id),
  })),
  edges: coreState.activeEdges,  // Pass through
  reasoningTimeline: coreState.reasoningTrace,  // Pass through
};
```

---

## Patient Safety Implication

### Reconstruction Model (Risky ⚠️)

Adapter might guess wrong → Wrong visualization → Physician uses wrong mental model.

Adapter tries to "fix" core's state → Clinical logic is split across core + adapter → Bugs are hidden.

### Transparency Model (Safe ✅)

Adapter is obviously wrong if anything is wrong → Bugs surface immediately.

All clinical logic stays in core → Single source of truth.

Sphere shows exactly what core decided → Physician sees core's reasoning.

---

## Summary

**The question:** Should adapter think or just format?

**Answer:** Just format.

**Why:** Because adapter thinking is hidden. Core thinking should be visible.

**How:** Core publishes explicit CoreState. Adapter transcodes to VisualState.

**Result:** "Transparent glass" — you see through adapter to core's actual state.
