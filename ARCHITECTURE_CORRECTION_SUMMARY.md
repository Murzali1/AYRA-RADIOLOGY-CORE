# Architecture Correction Summary

**Session:** AYRA Visualization Adapter Design (Revised)  
**Date:** 2026-07-08  
**Status:** ✅ CORRECTED & DOCUMENTED

---

## What Changed

### Initial Design (WRONG ❌)

```
Backend /analyze response (differential-based)
  ↓
CoreStateAdapter RECONSTRUCTS:
  - reasoningTrace from differential
  - activeEdges from supporting_findings
  - fadingEntities from conflicting_findings
  ↓
Sphere visualizes reconstructed state
```

**Problem:** Adapter interprets. Adapter guesses. Adapter hides bugs.

### Corrected Design (CORRECT ✅)

```
Backend CoreState API (explicit)
  ↓
CoreStateAdapter TRANSFORMS:
  - activeEntityIds → visualNodes
  - focalEntityIds → isFocal flags
  - reasoningTrace → timeline (unchanged)
  - activeEdges → visual edges (unchanged)
  ↓
Sphere visualizes exact core state
```

**Benefit:** Adapter is transparent. No guessing. Bugs are visible.

---

## Key Files

### New Interfaces

**CoreState.ts** (60 LOC)
```typescript
interface CoreState {
  activeEntityIds: string[];        // What core is thinking about
  focalEntityIds: string[];         // What core says is most important
  rejectedEntityIds: string[];      // What core explicitly ruled out
  activeEdges: ActiveEdge[];        // Relationships core identified
  reasoningTrace: TraceEvent[];     // Complete history (not reconstructed)
  selectedQuestion?: Question;      // What core decided to ask next
  guardianEvents: GuardianEvent[];  // Safety system events
  metadata: Metadata;               // Core's self-assessment
}
```

**VisualState.ts** (embedded in CoreState.ts)
```typescript
interface VisualState {
  activeNodes: Array<{entityId, isFocal, isRejected}>;
  edges: Array<{source, target, type}>;
  question?: {entityId, targetFeature, birthDelayMs};
  reasoningTimeline: TraceEvent[];  // Same as CoreState.reasoningTrace
  guardianAlerts: Array<{type, message}>;
}
```

### Adapter Implementation

**CoreStateAdapter.ts** (50 LOC)
- `adapt(coreState)` → `visualState` (pure transformation)
- `validate(visualState)` → validation result

**No logic. Only format transformation.**

### Test & Documentation

**CoreStateAdapter.test.ts** (150 LOC)
- Example CoreState (explicit, not reconstructed)
- Shows transformation step-by-step
- Demonstrates adapter simplicity
- Proves adapter does NOT guess

**CORE_STATE_ADAPTER_REPORT_REVISED.md**
- Complete architectural explanation
- Data flow example
- Backend integration requirements
- Why this design is correct

---

## Architectural Principle

### Before (Reconstruction Model)

Adapter: "Looking at differential.primary_candidate = 'viral_pneumonia', I'll GUESS that this is focal."

**Problem:** If core changes how it represents state, adapter breaks.

### After (Transparency Model)

Adapter: "Core says focalEntityIds = ['viral_pneumonia'], so I'll mark isFocal=true for that entity."

**Benefit:** If core changes algorithm, adapter still works. If something looks wrong in sphere, it's wrong in core.

---

## Contract Change

### What Backend MUST Now Publish

**Old contract:**
```json
{
  "differential": {
    "primary_candidate": "viral_pneumonia",
    "alternative_candidates": [...],
    "supporting_findings": {...},
    "conflicting_findings": {...}
  }
}
```

**New contract:**
```json
{
  "activeEntityIds": ["viral_pneumonia", "organizing_pneumonia", ...],
  "focalEntityIds": ["viral_pneumonia"],
  "rejectedEntityIds": ["tuberculosis", "fibrosis"],
  "activeEdges": [
    {"source": "ground_glass", "target": "viral_pneumonia", "type": "supports"}
  ],
  "reasoningTrace": [
    {"event": "differential_primary", "entityId": "viral_pneumonia", "sequenceIndex": 0},
    ...
  ],
  "selectedQuestion": {
    "entityId": "q_traction_bronchiectasis",
    "targetFeature": "traction_bronchiectasis",
    "question": "Are there traction bronchiectasies?",
    "priority": "high"
  },
  "guardianEvents": [],
  "metadata": {...}
}
```

---

## Implementation Checklist

- ✅ **CoreState.ts** — Interface contracts defined
- ✅ **CoreStateAdapter.ts** — Pure transformation (50 LOC)
- ✅ **CoreStateAdapter.test.ts** — Transformation test
- ✅ **CORE_STATE_ADAPTER_REPORT_REVISED.md** — Complete documentation

- ⏳ **Backend integration** — Modify /analyze endpoint to return CoreState
  - Differential engine: populate activeEdges, reasoningTrace
  - Question engine: populate selectedQuestion
  - Syndrome engine: integrate with CoreState
  - Guardian system: populate guardianEvents

- ⏳ **Frontend integration** — Wire into CognitiveCore.jsx
  - Receive CoreState from backend
  - Pass to CoreStateAdapter.adapt()
  - Consume VisualState in sphere renderer

- ⏳ **Sphere integration** — Use VisualState
  - Render activeNodes with isFocal/isRejected flags
  - Render edges from VisualState
  - Schedule question birth
  - Display reasoningTimeline

---

## Why This Matters for Patient Safety

**Correctness:** If visualization is wrong, the bug is visible (not hidden in adapter reconstruction).

**Transparency:** Code reading the source says "core decided X" not "adapter guessed X".

**Debuggability:** When testing, we see core's actual state, not adapter's interpretation.

**Maintainability:** Core changes don't break adapter; adapter only transforms format.

---

## Next Steps

1. **Backend Team:**
   - Modify differential_engine.py to populate activeEdges + reasoningTrace
   - Modify question_engine.py to populate selectedQuestion
   - Update /analyze endpoint to return CoreState instead of differential

2. **Frontend Team:**
   - Integrate CoreStateAdapter into CognitiveCore.jsx
   - Update sphere renderer to consume VisualState
   - Test with real backend CoreState response

3. **Testing:**
   - Unit test: CoreStateAdapter.adapt() with mock CoreState
   - Integration test: Real backend → CoreStateAdapter → Sphere
   - Visual test: Verify sphere renders exact core state

---

## Files Summary

| File | Purpose | Status |
|------|---------|--------|
| CoreState.ts | Interface contracts | ✅ Complete |
| CoreStateAdapter.ts | Pure transformation | ✅ Complete |
| CoreStateAdapter.test.ts | Example + validation | ✅ Complete |
| CORE_STATE_ADAPTER_REPORT_REVISED.md | Architecture docs | ✅ Complete |
| Backend /analyze endpoint | Must return CoreState | ⏳ To do |
| CognitiveCore.jsx | Wire adapter | ⏳ To do |
| Sphere renderer | Consume VisualState | ⏳ To do |

---

## Key Principle

**Core publishes explicit truth.**
**Adapter transforms format.**
**Sphere visualizes reality.**

No reconstruction. No guessing. No hidden logic.

"Transparent glass" — you see through it to what core actually decided.
