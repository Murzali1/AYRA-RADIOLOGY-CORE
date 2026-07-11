# CoreStateAdapter Integration Checklist

**Status:** Ready for backend integration  
**Date:** 2026-07-08

---

## Phase 1: Backend API Contract (Core Responsibility)

The cognitive core must publish explicit CoreState instead of differential-only responses.

### Step 1: Update Differential Engine

**File:** `src/core/differential_engine.py` (or equivalent)

**Requirements:**
- [ ] Compute `activeEntityIds` — all entities currently being reasoned about
- [ ] Compute `focalEntityIds` — primary diagnosis(es) with highest confidence
- [ ] Compute `rejectedEntityIds` — diagnoses explicitly ruled out
- [ ] Compute `activeEdges` — relationships between entities with type and reason
- [ ] Compute `reasoningTrace` — sequence of decisions with timestamps

**Example:**
```python
def analyze(self, ct_data):
  # ... reasoning logic ...
  
  # Explicit state
  active = ["viral_pneumonia", "organizing_pneumonia", "ground_glass"]
  focal = ["viral_pneumonia"]
  rejected = ["tuberculosis", "uip"]
  edges = [
    {"source": "ground_glass", "target": "viral_pneumonia", "type": "supports"},
  ]
  trace = [
    {"event": "differential_primary", "entityId": "viral_pneumonia", "sequenceIndex": 0},
  ]
  
  return CoreState(
    activeEntityIds=active,
    focalEntityIds=focal,
    rejectedEntityIds=rejected,
    activeEdges=edges,
    reasoningTrace=trace,
    # ... other fields
  )
```

### Step 2: Update Question Engine

**File:** `src/core/question_engine.py` (or equivalent)

**Requirements:**
- [ ] Populate `CoreState.selectedQuestion` with next question
- [ ] Include `entityId` (naming convention: `q_<target_feature>`)
- [ ] Include `targetFeature`, `question`, `priority`
- [ ] Include `reason` (why this question?)

**Example:**
```python
selected_question = {
  "entityId": "q_traction_bronchiectasis",
  "targetFeature": "traction_bronchiectasis",
  "question": "Are there traction bronchiectasies visible?",
  "priority": "high",
  "reason": "Would distinguish UIP from viral pneumonia"
}
return CoreState(..., selectedQuestion=selected_question)
```

### Step 3: Update Syndrome Engine

**File:** `src/core/syndrome_engine.py` (or equivalent)

**Requirements:**
- [ ] Integrate detected syndromes into `CoreState`
- [ ] Add to `activeEntityIds` if detected
- [ ] Include in `reasoningTrace` events

**Example:**
```python
detected_syndromes = ["ggo_pattern", "possible_fibrosis"]
active_entities.extend(detected_syndromes)
trace.append({"event": "syndrome_detected", "entityId": "ggo_pattern"})
```

### Step 4: Update Guardian System

**File:** `src/core/guardian.py` (or equivalent)

**Requirements:**
- [ ] Publish safety events to `CoreState.guardianEvents`
- [ ] Include event type, entityId (if applicable), reason

**Example:**
```python
if premature_completion_detected:
  guardian_events.append({
    "type": "premature_completion_prevented",
    "reason": "Insufficient findings for UIP diagnosis"
  })
return CoreState(..., guardianEvents=guardian_events)
```

### Step 5: Update API Response

**File:** Backend `/analyze` endpoint

**Requirements:**
- [ ] Return `CoreState` object (not differential-only)
- [ ] Include all fields: activeEntityIds, focalEntityIds, etc.
- [ ] Validate CoreState before returning
- [ ] Update API documentation

**Example:**
```python
@app.post("/analyze")
def analyze(ct_data):
  core_state = cognitive_core.analyze(ct_data)
  
  # Validate before returning
  if not is_valid_core_state(core_state):
    raise ValueError("Invalid CoreState")
  
  return core_state.to_dict()
```

---

## Phase 2: Frontend Integration (Visualization Team)

The frontend must wire CoreStateAdapter and consume VisualState.

### Step 1: Wire Adapter in CognitiveCore Component

**File:** `frontend-v2/src/components/CognitiveCore.jsx`

**Requirements:**
- [ ] Import CoreStateAdapter
- [ ] Receive CoreState from backend `/analyze`
- [ ] Call `CoreStateAdapter.adapt(coreState)`
- [ ] Store resulting VisualState in component state

**Example:**
```jsx
import { CoreStateAdapter } from '../adapters/CoreStateAdapter';

function CognitiveCore() {
  const [visualState, setVisualState] = React.useState(null);
  
  async function handleAnalyze(ctData) {
    const response = await fetch('/analyze', { body: ctData });
    const coreState = await response.json();
    
    // Transform to visual state
    const visual = CoreStateAdapter.adapt(coreState);
    
    // Validate
    const validation = CoreStateAdapter.validate(visual);
    if (!validation.valid) {
      console.error('Adapter validation failed:', validation.issues);
      return;
    }
    
    setVisualState(visual);
  }
  
  return <Sphere visualState={visualState} />;
}
```

### Step 2: Update Sphere Component

**File:** `frontend-v2/src/components/Sphere.jsx`

**Requirements:**
- [ ] Accept `visualState` prop
- [ ] Render nodes from `visualState.activeNodes`
- [ ] Apply `isFocal` and `isRejected` flags for visual properties
- [ ] Render edges from `visualState.edges`
- [ ] Schedule question birth using `birthDelayMs`
- [ ] Display reasoning timeline for debug

**Example:**
```jsx
function Sphere({ visualState }) {
  return (
    <div className="sphere-container">
      {visualState.activeNodes.map(node => (
        <SphereNode
          key={node.entityId}
          entityId={node.entityId}
          isFocal={node.isFocal}
          isRejected={node.isRejected}
        />
      ))}
      
      {visualState.edges.map((edge, idx) => (
        <Edge key={idx} source={edge.source} target={edge.target} type={edge.type} />
      ))}
      
      {visualState.question && (
        <QuestionNode question={visualState.question} />
      )}
    </div>
  );
}
```

### Step 3: Update NodeLabelsOverlay Component

**File:** `frontend-v2/src/components/NodeLabelsOverlay.jsx`

**Requirements:**
- [ ] Consume VisualState instead of parsing raw core response
- [ ] Use activeNodes to render labels
- [ ] Apply lifecycle animation based on isFocal and isRejected
- [ ] Fade rejected nodes naturally

---

## Phase 3: Testing & Validation

### Unit Tests

- [ ] **CoreStateAdapter.test.ts** passes
  - Verify transformation from CoreState → VisualState
  - Verify adapter validation logic
  - Verify no logic is in transformation

### Integration Tests

- [ ] Backend returns valid CoreState
- [ ] Frontend receives CoreState
- [ ] CoreStateAdapter transforms successfully
- [ ] Sphere renders from VisualState

### Visual Tests

- [ ] Sphere displays active entities
- [ ] Focal entities are bright/prominent
- [ ] Rejected entities fade
- [ ] Edges render correctly
- [ ] Question appears with delay
- [ ] Reasoning timeline shows in debug overlay

### Example Test Case

**Input:** "матовое стекло в верхней доле правого лёгкого"

**Expected:**
- [ ] CoreState published with viral_pneumonia focal
- [ ] Ground glass marked as supporting
- [ ] Fibrosis marked as rejected
- [ ] Question about traction bronchiectasis selected
- [ ] Sphere renders exactly this state

---

## Phase 4: Documentation & Communication

- [ ] Update API documentation with CoreState contract
- [ ] Document breaking change from differential → CoreState
- [ ] Create migration guide for backend components
- [ ] Update frontend component props documentation
- [ ] Add philosophy/rationale to codebase

---

## Validation Checklist

Before marking complete, verify:

### Adapter Purity
- [ ] CoreStateAdapter contains no clinical logic
- [ ] Adapter does not rank entities
- [ ] Adapter does not build relationships
- [ ] Adapter does not compute confidence
- [ ] Adapter only transforms format

### Backend Completeness
- [ ] CoreState includes all required fields
- [ ] reasoningTrace is complete (not empty)
- [ ] activeEdges are explicitly computed (not inferred)
- [ ] rejectedEntityIds are explicit (not guessed)

### Frontend Correctness
- [ ] Sphere receives VisualState (not raw differential)
- [ ] All visual state comes from adapter output
- [ ] No component recomputes entity relationships
- [ ] Debug overlay shows reasoning trace accurately

### Safety
- [ ] No clinical logic is in visualization layer
- [ ] No diagnostic decisions made outside core
- [ ] All core reasoning is visible (not hidden)
- [ ] Physicians see core's actual state

---

## Rollback Plan

If integration fails:

1. Restore previous `/analyze` endpoint response format
2. Revert CognitiveCore component changes
3. Use old differential-parsing adapter temporarily
4. Document what failed for future retry

**Note:** Do NOT hide failures. If adapter design is wrong, surface it (don't add patches to make it work).

---

## Timeline

- [ ] Backend: Phase 1 (2-3 days)
- [ ] Frontend: Phase 2 (2-3 days)
- [ ] Testing: Phase 3 (1-2 days)
- [ ] Documentation: Phase 4 (1 day)

**Total:** ~1-2 weeks for full integration

---

## Success Criteria

✅ **Sphere visualizes exact core state**
✅ **No logic in adapter**
✅ **CoreState is explicit (not reconstructed)**
✅ **All tests pass**
✅ **Physician can see core's reasoning**
✅ **Bugs are visible (not hidden in adapter)**

---

## Questions?

Refer to:
- `CORE_STATE_ADAPTER_REPORT_REVISED.md` — Complete architecture
- `ADAPTER_PHILOSOPHY.md` — Design rationale
- `ARCHITECTURE_CORRECTION_SUMMARY.md` — What changed and why
