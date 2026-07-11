# CoreStateAdapter — Complete Implementation Guide

**Version:** 1.0 (Corrected Architecture)  
**Date:** 2026-07-08  
**Status:** Ready for Backend Integration

---

## What is CoreStateAdapter?

CoreStateAdapter is a **transparent glass** between AYRA's cognitive core and sphere visualization.

**It does ONE thing:** Transform explicit CoreState into visual format.

**It does NOT:**
- Guess what core was thinking
- Reconstruct reasoning
- Build relationships
- Create new entities
- Compute confidence
- Make clinical decisions

---

## Files in This Implementation

### Core Files

| File | Lines | Purpose |
|------|-------|---------|
| `CoreState.ts` | 60 | Interface contracts (what backend must publish) |
| `CoreStateAdapter.ts` | 50 | Pure transformation logic (no clinical code) |
| `CoreStateAdapter.test.ts` | 150 | Example + transformation test |

### Documentation

| File | Purpose |
|------|---------|
| `CORE_STATE_ADAPTER_REPORT_REVISED.md` | Complete architectural guide |
| `ARCHITECTURE_CORRECTION_SUMMARY.md` | What changed and why |
| `ADAPTER_PHILOSOPHY.md` | Design rationale + anti-patterns |
| `INTEGRATION_CHECKLIST.md` | Step-by-step integration plan |

---

## Quick Start

### For Backend Engineers

Backend must publish CoreState instead of differential:

```python
# OLD (WRONG)
return {
  "differential": {
    "primary_candidate": "viral_pneumonia",
    ...
  }
}

# NEW (CORRECT)
return CoreState(
  activeEntityIds=[...],
  focalEntityIds=["viral_pneumonia"],
  rejectedEntityIds=[...],
  activeEdges=[...],
  reasoningTrace=[...],
  selectedQuestion=question,
  guardianEvents=[],
  metadata=assessment,
)
```

See `INTEGRATION_CHECKLIST.md` Phase 1 for detailed requirements.

### For Frontend Engineers

Frontend uses CoreStateAdapter to transform state:

```jsx
import { CoreStateAdapter } from './adapters/CoreStateAdapter';

// Receive CoreState from backend
const coreState = await fetch('/analyze').then(r => r.json());

// Transform to visual format
const visualState = CoreStateAdapter.adapt(coreState);

// Validate
const validation = CoreStateAdapter.validate(visualState);

// Render sphere with visual state
<Sphere visualState={visualState} />
```

See `INTEGRATION_CHECKLIST.md` Phase 2 for detailed requirements.

---

## Core Principle

### Data Flow

```
COGNITIVE CORE
  ↓
  publishes CoreState
  (explicit: activeEntities, focal, rejected, edges, trace)
  ↓
CORESTATE ADAPTER
  ↓
  transforms to VisualState
  (pure format transformation, no logic)
  ↓
SPHERE VISUALIZATION
  ↓
  renders exactly what core decided
```

### Why This Matters

**Old approach (wrong):**
- Core publishes differential (opaque)
- Adapter tries to reconstruct thinking (might guess wrong)
- Bug gets hidden in reconstruction

**New approach (correct):**
- Core publishes explicit state
- Adapter just transforms format
- Bug is visible (core's state is visible)

---

## Architecture at a Glance

### CoreState (What Backend Publishes)

```typescript
interface CoreState {
  // All entities core is thinking about
  activeEntityIds: string[];

  // Entities core says are most important
  focalEntityIds: string[];

  // Entities core explicitly ruled out
  rejectedEntityIds: string[];

  // Relationships core identified
  activeEdges: Array<{
    source: string;
    target: string;
    type: 'supports' | 'conflicts' | 'suggests' | 'alternative' | 'excludes';
    reason?: string;
  }>;

  // Complete reasoning history
  reasoningTrace: Array<{
    event: string;
    entityId?: string;
    sequenceIndex?: number;
    data?: any;
  }>;

  // Next question to ask
  selectedQuestion?: {
    entityId: string;
    targetFeature: string;
    question: string;
    priority: 'critical' | 'high' | 'medium' | 'low';
    reason?: string;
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

### VisualState (What Frontend Uses)

```typescript
interface VisualState {
  // Nodes to render (active + rejected)
  activeNodes: Array<{
    entityId: string;
    isFocal: boolean;
    isRejected: boolean;
  }>;

  // Edges to render
  edges: Array<{
    source: string;
    target: string;
    type: string;
  }>;

  // Question to render
  question?: {
    entityId: string;
    targetFeature: string;
    birthDelayMs: number;
  };

  // Reasoning timeline
  reasoningTimeline: ReasoningTraceEvent[];

  // Safety alerts
  guardianAlerts: Array<{
    type: string;
    message: string;
  }>;
}
```

### Adapter Transformation

The adapter is trivial (because it should be):

```typescript
static adapt(coreState: CoreState): VisualState {
  return {
    activeNodes: coreState.activeEntityIds.map(id => ({
      entityId: id,
      isFocal: coreState.focalEntityIds.includes(id),
      isRejected: coreState.rejectedEntityIds.includes(id),
    })),
    edges: coreState.activeEdges,  // Pass through
    reasoningTimeline: coreState.reasoningTrace,  // Pass through
    // ... other fields
  };
}
```

**Notice:** No logic. Only transformation.

---

## Key Design Decisions

### 1. CoreState is Explicit

**Decision:** Backend publishes activeEdges, not infers them from supporting_findings.

**Why:** If adapter had to infer edges, it would do clinical thinking (wrong).

**How:** Differential engine computes edges and publishes them in CoreState.

---

### 2. ReasoningTrace is Published

**Decision:** Backend publishes complete reasoningTrace, not reconstructed from differential.

**Why:** If adapter had to reconstruct trace, it might misrepresent core's thinking.

**How:** Core publishes trace as it reasons, adapter passes it through.

---

### 3. RejectedEntities are Explicit

**Decision:** Backend lists explicitly rejected entities, not computed by adapter.

**Why:** Adapter shouldn't decide which entities to reject.

**How:** Differential engine decides what's rejected, CoreState lists it.

---

### 4. Adapter Does Only Format Transformation

**Decision:** Adapter never computes, interprets, or infers.

**Why:** Computing in adapter hides bugs and violates separation of concerns.

**How:** All logic stays in core, adapter only transforms format.

---

## Integration Steps

### Step 1: Backend (2-3 days)

```bash
# Update src/core/differential_engine.py
# Update src/core/question_engine.py
# Update src/core/syndrome_engine.py
# Update src/core/guardian.py
# Update /analyze endpoint to return CoreState
# Run tests
```

See `INTEGRATION_CHECKLIST.md` Phase 1.

### Step 2: Frontend (2-3 days)

```bash
# Copy CoreState.ts to frontend-v2/src/adapters/
# Copy CoreStateAdapter.ts to frontend-v2/src/adapters/
# Wire adapter into CognitiveCore.jsx
# Update Sphere component to consume VisualState
# Run tests
```

See `INTEGRATION_CHECKLIST.md` Phase 2.

### Step 3: Testing & Validation (1-2 days)

```bash
# Run CoreStateAdapter unit tests
# Integration test: backend → adapter → sphere
# Visual test: verify sphere rendering
# Safety audit: confirm no logic in adapter
```

See `INTEGRATION_CHECKLIST.md` Phase 3.

---

## Testing

### Unit Test

```bash
cd frontend-v2/src/adapters
npm test CoreStateAdapter.test.ts
```

Expected output:
- Transformation completes
- Validation passes
- No logic detected in adapter

### Integration Test

```python
# Send test case to /analyze endpoint
ct_data = "матовое стекло в верхней доле правого лёгкого"
response = requests.post("http://localhost:8000/analyze", json=ct_data)
coreState = response.json()

# Verify CoreState has all required fields
assert "activeEntityIds" in coreState
assert "focalEntityIds" in coreState
assert "reasoningTrace" in coreState
assert len(coreState["reasoningTrace"]) > 0
```

### Visual Test

```javascript
// In browser console
const coreState = window.lastCoreState;
const visualState = CoreStateAdapter.adapt(coreState);
CoreStateAdapter.validate(visualState);  // Should pass
console.log(visualState.activeNodes.length, "nodes");
console.log(visualState.edges.length, "edges");
```

---

## Common Questions

### Q: Why not just use differential?

**A:** Because differential is core's internal representation. Adapter shouldn't interpret internal structures. Frontend should see explicit state that core publishes.

### Q: What if backend doesn't return some fields?

**A:** Adapter will produce incomplete VisualState. That's correct behavior — if core didn't compute something, it shouldn't visualize.

### Q: Can adapter add its own entities?

**A:** No. Adapter validation will fail if it tries. Only entities in CoreState are valid.

### Q: What if sphere looks wrong?

**A:** Check CoreState that backend published (not adapter's output). The bug is in core's thinking, not adapter's transformation.

---

## Patient Safety

**Why this architecture is safer:**

1. **Transparency:** Sphere shows core's exact state (no hidden reconstruction)
2. **Accountability:** If wrong diagnosis visualized, it's core's decision (not adapter's guess)
3. **Debuggability:** Adapter output equals core output (easy to verify correctness)
4. **Maintainability:** Logic stays in core (no split responsibilities)

---

## References

**For detailed understanding, read:**
1. `ADAPTER_PHILOSOPHY.md` — Why this design is correct
2. `ARCHITECTURE_CORRECTION_SUMMARY.md` — What changed from old design
3. `CORE_STATE_ADAPTER_REPORT_REVISED.md` — Complete architecture guide
4. `INTEGRATION_CHECKLIST.md` — Step-by-step integration

**For implementation:**
1. Review `CoreState.ts` interface
2. Review `CoreStateAdapter.ts` transformation
3. Review `CoreStateAdapter.test.ts` example
4. Follow `INTEGRATION_CHECKLIST.md`

---

## Timeline

- **Phase 1 (Backend):** 2-3 days
- **Phase 2 (Frontend):** 2-3 days
- **Phase 3 (Testing):** 1-2 days
- **Total:** 5-8 days for full integration

---

## Support

**Questions about CoreState contract?**  
→ Read `CORE_STATE_ADAPTER_REPORT_REVISED.md`

**Questions about adapter design?**  
→ Read `ADAPTER_PHILOSOPHY.md`

**Questions about integration?**  
→ Read `INTEGRATION_CHECKLIST.md`

**Questions about what changed?**  
→ Read `ARCHITECTURE_CORRECTION_SUMMARY.md`

---

## Key Takeaway

**Core publishes truth. Adapter formats it. Sphere visualizes it.**

No guessing. No reconstruction. No hidden logic.

**Transparent glass. You see through it to what core actually decided.**
