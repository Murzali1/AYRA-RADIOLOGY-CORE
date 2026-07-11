# CoreState Audit Report

**Test Input:** "матовое стекло в верхней доле правого лёгкого"

**Date:** 2026-07-08

---

## Question 1: Complete CoreState JSON

```json
{
  "success": true,
  "message": "Analysis complete",
  "coreState": {
    "activeEntityIds": [
      "ground_glass",
      "possible_infection",
      "requires_clinical_correlation",
      "right_side",
      "upper_lobe",
      "ggo_pattern"
    ],
    "focalEntityIds": [
      "possible_infection"
    ],
    "rejectedEntityIds": [],
    "activeEdges": [],
    "reasoningTrace": [
      {
        "event": "pattern_identified",
        "entityId": "ground_glass",
        "sequenceIndex": 0
      },
      {
        "event": "differential_primary",
        "entityId": "possible_infection",
        "sequenceIndex": 0,
        "data": {
          "confidence": 0.7,
          "note": "mock_based_on_pattern_location"
        }
      },
      {
        "event": "differential_alternative",
        "entityId": "requires_clinical_correlation",
        "sequenceIndex": 1,
        "data": {
          "confidence": 0.19999999999999998
        }
      },
      {
        "event": "syndrome_detected",
        "entityId": "ggo_pattern",
        "sequenceIndex": 3
      }
    ],
    "selectedQuestion": null,
    "guardianEvents": [],
    "metadata": {
      "totalFindingsCount": 6,
      "activeSyndromeCount": 1,
      "alternativeDiagnosesCount": 3
    }
  }
}
```

---

## Question 2: Complete ReasoningTrace (All Events)

```
Event 1: pattern_identified
  entityId: ground_glass
  sequenceIndex: 0
  meaning: Parser detected ground glass finding

Event 2: differential_primary
  entityId: possible_infection
  sequenceIndex: 0 (ISSUE: same as Event 1!)
  confidence: 0.7
  note: mock_based_on_pattern_location
  meaning: Diagnostic engine selected primary candidate

Event 3: differential_alternative
  entityId: requires_clinical_correlation
  sequenceIndex: 1
  confidence: 0.2
  meaning: Alternative diagnosis considered

Event 4: syndrome_detected
  entityId: ggo_pattern
  sequenceIndex: 3 (ISSUE: jumps from 1 to 3)
  meaning: Syndrome pattern recognized
```

**Issues Found:**
- ⚠️ Events 1 and 2 both have sequenceIndex: 0
- ⚠️ Sequence jumps from 1 to 3 (missing index 2)
- ❌ No sequence for transitions between events

---

## Question 3: Complete ActiveEntityIds List

```
1. ground_glass          (finding)
2. possible_infection    (diagnosis - focal)
3. requires_clinical_correlation  (diagnosis - alternative)
4. right_side            (location)
5. upper_lobe            (location)
6. ggo_pattern           (syndrome)
```

**Count:** 6 entities total
- **Diagnoses:** 2 (1 focal, 1 alternative)
- **Findings:** 1
- **Locations:** 2
- **Syndromes:** 1

**Analysis:**
- Location entities (right_side, upper_lobe) are NOT in reasoningTrace
- ggo_pattern appears in reasoningTrace but is a syndrome, not a finding
- ground_glass is a finding but not connected to any diagnosis in activeEdges

---

## Question 4: Why activeEdges = 0 (CRITICAL)

### Answer: **Multiple Issues**

**Issue A: Backend Does NOT Compute Edges**

The backend `CoreStateBuilder.build()` returns:
```python
activeEdges=[]  # Empty list, never populated
```

Code location: `backend_server.py` line ~153
```python
return CoreState(
    activeEntityIds=list(dict.fromkeys(active_entities)),
    focalEntityIds=focal_entities,
    rejectedEntityIds=[],
    activeEdges=[],  # ← ALWAYS EMPTY
    reasoningTrace=trace,
    # ...
)
```

**Issue B: Adapter Passes Through Unchanged**

`CoreStateAdapter.ts` line ~42:
```typescript
edges: coreState.activeEdges || [],  // Pass through (still empty)
```

**Issue C: Diagnostic Core NOT Exporting Relationships**

The AYRA diagnostic core (`diagnose()` in `ayra_core.py`) does not export:
- Supporting finding → diagnosis relationships
- Finding → syndrome relationships
- Syndrome → diagnosis relationships

It returns only:
- `differential` (diagnoses)
- `syndrome_detected` (syndromes)
- `description`, `impression` (text)

**No relationship metadata in DiagnosticResponse.**

**Conclusion:** activeEdges = 0 because:
1. ✅ Backend COULD export edges but does NOT (choice, not bug)
2. ✅ Adapter correctly passes through empty edges (transparent)
3. ❌ AYRA core does NOT compute relationship graphs (architectural gap)

---

## Question 5: Can reasoningTrace Auto-Generate Edges?

### Analysis

**Current reasoningTrace:**
```
pattern_identified → ground_glass
differential_primary → possible_infection (confidence 0.7)
differential_alternative → requires_clinical_correlation (confidence 0.2)
syndrome_detected → ggo_pattern
```

**Implied Edges That SHOULD Exist:**

```
ground_glass ─supports→ possible_infection
  (ground glass is a finding that supports viral pneumonia diagnosis)

ground_glass ─supports→ requires_clinical_correlation
  (same finding supports alternative diagnosis too)

ggo_pattern ─leads_to→ possible_infection
  (GGO pattern is syndrome recognized as primary diagnosis)

ggo_pattern ─leads_to→ requires_clinical_correlation
  (same syndrome also supports alternative)
```

**The Problem:**

reasoningTrace shows SEQUENCE of thoughts but NOT RELATIONSHIPS:
- It shows: "first found pattern, then selected diagnosis, then detected syndrome"
- It does NOT show: "because pattern X, diagnosed Y" or "syndrome Z influenced diagnosis W"

**Mathematical Relationship:**

If we have trace events with confidence scores:
- pattern_identified(X, confidence=0.85)
- differential_primary(Y, confidence=0.7)
- syndrome_detected(Z, confidence=0.8)

We CANNOT automatically deduce:
- Did X cause Y? Or was Y selected for other reasons?
- Does Z support Y? Or is Z independent?
- What is the strength of each relationship?

**Conclusion:** reasoningTrace CAN provide edge TYPE but NOT edge STRENGTH or DIRECTION without additional metadata from core.

**What Would Be Needed:**

```typescript
reasoningTrace: [
  {
    event: "finding_identified",
    entityId: "ground_glass",
    sequenceIndex: 0,
    triggers: []  // No trigger for first finding
  },
  {
    event: "diagnosis_selected",
    entityId: "possible_infection",
    sequenceIndex: 1,
    triggers: [
      {
        source: "ground_glass",
        type: "supports",
        confidence: 0.75
      }
    ]
  },
  {
    event: "syndrome_detected",
    entityId: "ggo_pattern",
    sequenceIndex: 2,
    triggers: [
      {
        source: "ground_glass",
        type: "pattern_of",
        confidence: 0.9
      }
    ]
  }
]
```

Then edges COULD be auto-generated from `triggers` field.

---

## Question 6: What Core Actually Exports vs What's Missing

### What CoreState Currently Contains

✅ **activeEntityIds** — List of all thinking entities
```
ground_glass, possible_infection, requires_clinical_correlation, 
right_side, upper_lobe, ggo_pattern
```

✅ **focalEntityIds** — What core prioritizes
```
possible_infection
```

✅ **reasoningTrace** — Sequence of decisions
```
pattern_identified → ground_glass
differential_primary → possible_infection (conf 0.7)
differential_alternative → requires_clinical_correlation (conf 0.2)
syndrome_detected → ggo_pattern
```

✅ **metadata** — Self-assessment
```
totalFindingsCount: 6
activeSyndromeCount: 1
alternativeDiagnosesCount: 3
```

### What CoreState Is MISSING

❌ **activeEdges** — NO RELATIONSHIPS EXPORTED
- Should show: ground_glass → possible_infection (supports)
- Should show: ggo_pattern → possible_infection (syndrome_of)
- Should show: location relationships
- Currently: Empty array []

❌ **Edge Metadata in reasoningTrace**
- Should have: WHY each decision was made
- Should have: Which entities influenced which
- Should have: Confidence in relationships
- Currently: Only sequence, no causality

❌ **Finding-to-Location Binding**
- ground_glass entity exists
- right_side, upper_lobe entities exist
- NO EDGE connecting them
- No metadata saying ground_glass is IN right_upper_lobe

❌ **Syndrome-to-Finding Relationships**
- ggo_pattern (syndrome) exists
- ground_glass (finding) exists
- NO EDGE showing ggo_pattern is pattern OF ground_glass

❌ **Confidence in Relationships**
- Diagnosis confidence: 0.7 (available)
- Finding confidence: 0.85 (not available)
- Relationship confidence: MISSING
- Edge direction strength: MISSING

---

## Summary

| Question | Finding |
|----------|---------|
| Q1: Full CoreState JSON | ✅ Shown above (6 entities, 4 events, 0 edges) |
| Q2: Complete reasoningTrace | ⚠️ 4 events, but sequence indices broken (0,0,1,3) |
| Q3: All activeEntityIds | ✅ 6 entities listed (findings, diagnoses, locations, syndromes) |
| Q4: Why activeEdges=0? | ❌ Backend does not compute edges; AYRA core does not export relationships |
| Q5: Auto-generate edges from trace? | ⚠️ Trace shows SEQUENCE but not RELATIONSHIPS or CAUSALITY; would need edge metadata |
| Q6: Core knowledge vs missing? | ❌ Core exports entities and events, but NOT edges/relationships/causality |

---

## Critical Finding

**The sphere currently visualizes:**
- ✅ Entities (dots)
- ✅ Reasoning sequence (timeline)
- ❌ **Thought RELATIONSHIPS (edges) — COMPLETELY MISSING**

**Without activeEdges, the sphere shows:**
- "These entities were mentioned"
- "In this order they were decided"

**But NOT:**
- "Finding X supports Diagnosis Y"
- "Syndrome Z is pattern of Finding X"
- "Question Q targets Finding F"

**This means:**
The sphere shows the **entities of thinking** but NOT the **structure of thinking**.

It's like showing a person's vocabulary but not their sentences.

---

## Current Status

✅ **CoreState Contract: IMPLEMENTED**
- Defined, published by backend, received by frontend

✅ **CoreStateAdapter: WORKING**
- Transforms format correctly, validation passes

❌ **Cognitive Visualization: INCOMPLETE**
- Cannot show relationships without activeEdges
- Cannot show why decisions were made without edge metadata
- Cannot visualize clinical reasoning without connection structure

**Verdict:**
CoreState is integrated but semantically incomplete.

Needs activeEdges populated by core for sphere to visualize THINKING (not just ENTITIES).

