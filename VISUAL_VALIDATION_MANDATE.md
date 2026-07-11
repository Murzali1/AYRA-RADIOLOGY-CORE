# VISUAL VALIDATION MANDATE

**Phase:** Visual Validation (Sphere Visualization Proof)  
**Starts:** Now  
**Ends:** When sphere shows clinical thinking without UI panels

---

## The Requirement

**Forbidden from this moment:**
- ❌ Design new diagnostic engines
- ❌ Modify CoreState structure
- ❌ Change CoreStateAdapter logic
- ❌ Alter the Universal Entity Registry
- ❌ Return to JSON-based validation

**Required from this moment:**
- ✅ Prove that physician sees clinical thinking in the sphere
- ✅ Show node lifecycle (birth, awareness, fading)
- ✅ Show edge appearance and strengthening
- ✅ Show diagnosis transformation
- ✅ Show question birth from diagnosis
- ✅ Show Guardian intervention (if applicable)

---

## Success Criteria: The Golden Rule

**Sphere alone (no UI panels) must answer:**

1. **Why did AYRA ask this question?**
   - Physician watches sphere, sees:
     - Which nodes are focal (bright, large)
     - Which edges are strongest (thick, bright)
     - How evidence flows to diagnosis
     - Why question emerges from diagnosis

2. **How did AYRA reach this diagnosis?**
   - Physician watches sphere, sees:
     - Evidence accumulation (edges appearing)
     - Alternative hypotheses dimming
     - Focal diagnosis strengthening
     - Which findings matter most

3. **What would change the diagnosis?**
   - Physician watches sphere, sees:
     - Which nodes connect to diagnosis
     - Which edges are strongest
     - What new finding would change network
     - Where evidence matters most

**If physician can answer all three from sphere visualization alone → PASS**

---

## The Three Test Scenarios

### Scenario 1: Ground Glass Only
- **Shows:** How basic finding becomes diagnosis
- **Tests:** Localization→Finding→Syndrome→Diagnosis→Question chain
- **Validates:** Sequential reasoning visible

### Scenario 2: Ground Glass + Traction
- **Shows:** How second finding strengthens diagnosis
- **Tests:** Evidence accumulation, confidence increase
- **Validates:** Diagnosis gets stronger, alternatives fade

### Scenario 3: Ground Glass + Traction + Honeycombing
- **Shows:** How diagnosis completely changes
- **Tests:** Diagnosis shift, alternative elimination
- **Validates:** Clinical reasoning transformation visible

---

## Visual Elements Sphere Must Implement

### Node Lifecycle
```
Birth (0-300ms):
  - Opacity: 0→1
  - Scale: 0.8→1.0 (bounce)
  - Glow: Appears with birth
  - Position: Materializes at shell location

Awareness (300ms-2s):
  - Opacity: Stable 1.0 or pulsing (if focal/question)
  - Scale: 1.0 or 1.0-1.05 breathing
  - Glow: Constant or pulsing
  - Position: Fixed (pulled by edges)

Reflection (2s-5s):
  - Opacity: Stable or pulsing
  - Interactions: Accepts clicks, shows data
  - Edges: Connected nodes attract

Fading (5s+):
  - Opacity: 1.0→0 (if hypothesis rejected)
  - Scale: 1.0→0.95 (shrinking)
  - Glow: Dims
  - Edges: Disconnect
```

### Edge Visualization
```
Type: Localizes (Location→Finding)
  - Color: Light blue
  - Width: 0.5px
  - Opacity: 0.6

Type: Characterizes (Finding→Syndrome)
  - Color: Yellow
  - Width: 1.0px
  - Opacity: 0.7

Type: Supports (Finding/Syndrome→Diagnosis)
  - Color: Red (strong) or Orange (weak)
  - Width: Depends on strength (0.8-1.5px)
  - Opacity: 0.7-0.8
  - Animation: Pulse (evidence flow)
  - Thickness scale: 0.75 confidence = 1.0px, 0.95 confidence = 1.5px

Type: LeadsToQuestion (Diagnosis→Question)
  - Color: Cyan
  - Width: 1.0-1.5px
  - Opacity: 0.8
  - Arrow style: Dashed (inquiry) or Solid (confirms)

Drawing animation:
  - Duration: 200-300ms per edge
  - Pattern: Line grows from source to target
  - Sequential: Edges appear in reasoning order
```

### Node Shell Colors
```
Location: Blue
  - Represents spatial context
  - First layer of reasoning

Finding: Green
  - Represents observable evidence
  - Direct observations from CT

Syndrome: Yellow
  - Represents pattern recognition
  - Multiple findings → pattern

Diagnosis: Red (focal) or Orange (alternative)
  - Represents clinical hypothesis
  - Red = current thinking
  - Orange = alternative (dimmed)

Question: Cyan with pulsing border
  - Represents inquiry
  - Icon: Animated question mark
  - Appears last

Guardian: Purple/Red flashing
  - Represents safety intervention
  - Rare, dramatic appearance
```

### Physics Effects
```
Node attraction:
  - Stronger edges = stronger attraction
  - Focal nodes pulled up
  - Alternative nodes pushed down
  - Question node positioned at inquiry center

Network organization:
  - Findings cluster by shared evidence
  - Diagnoses separate by confidence
  - Edges act as springs (variable length)
  - Question pulls down from diagnosis
```

---

## Validation Workflow

### Step 1: Implement Sphere Visualization Layer
**Requirements:**
- ✅ Node birth animations
- ✅ Edge drawing animations
- ✅ Node lifetime states (birth/awareness/reflection/fading)
- ✅ Physics-based node positioning
- ✅ Color differentiation by shell type
- ✅ Confidence visualization (edge strength)
- ✅ Question node special styling

### Step 2: Test Scenario 1 (Ground Glass Only)
**Show sphere animating:**
1. Location nodes appear (blue)
2. Finding node appears (green)
3. Localization edges appear
4. Syndrome node appears (yellow)
5. Characterization edge appears
6. Diagnosis nodes appear (red + orange)
7. Support edges appear
8. Question node appears (cyan)
9. Reasoning edges appear

**Validate:**
- Sequence is correct
- All animations visible
- Colors distinct
- Edges show relationships
- Question clearly emerges from diagnosis

### Step 3: Test Scenario 2 (Ground Glass + Traction)
**Show sphere animating:**
1. Everything from Scenario 1
2. Second finding appears (traction)
3. Second support edge appears (thicker)
4. Diagnosis confidence increases (node gets brighter)
5. Alternative hypothesis dims
6. Same question (but stronger edges)

**Validate:**
- Evidence accumulation visible
- Diagnosis strengthening visible
- Alternative fading visible
- Question clarity increased

### Step 4: Test Scenario 3 (Ground Glass + Traction + Honeycombing)
**Show sphere animating:**
1. Everything from Scenario 2
2. Third finding appears (honeycombing)
3. New syndrome appears (fibrosis)
4. Current diagnosis fades (infection irrelevant)
5. New diagnosis appears and becomes focal (UIP)
6. Multiple strong support edges appear
7. Question changes (architectural distortion)

**Validate:**
- Diagnosis transformation visible
- Evidence reinterpretation visible
- Alternative elimination visible
- New clinical question justified by evidence

---

## Pass/Fail Criteria

### ✅ PASS Condition
**Physician (with no medical AI experience) watches sphere and can:**

1. **Explain sequence:** "The system first identified location, then the finding, then a pattern, then a diagnosis, then a question"

2. **Explain reasoning:** "Ground glass in upper right lobe → GGO pattern → possible infection → checking for traction"

3. **Explain confidence:** 
   - Scenario 1: "One piece of evidence"
   - Scenario 2: "Two pieces, diagnosis stronger"
   - Scenario 3: "Multiple pieces, diagnosis completely changed"

4. **Explain question logic:**
   - Scenario 1: "Why check traction? To distinguish fibrosis from infection"
   - Scenario 2: "Traction confirmed, strengthens infection hypothesis"
   - Scenario 3: "Honeycombing means fibrosis, so check architecture"

### ❌ FAIL Condition
**Any of:**
- Physician cannot explain sequence without studying sphere
- Nodes appear randomly without causal connection
- Edges invisible or confusing
- Diagnosis appears without visible support
- Question unconnected to diagnosis
- Alternative hypotheses confuse rather than clarify
- Cannot distinguish focal vs alternative diagnoses
- Animation timing makes flow unclear
- Colors not distinct enough
- Physics causes nodes to overlap confusingly

---

## Next Steps (Do NOT Do Yet)

**After Visual Validation PASS:**

1. Sphere visualization validated
2. Clinical reasoning transparent
3. Physician understands without text

**Then:** Design the actual AYRA interface

- Input interface (text + voice)
- Output interface (findings + questions)
- History visualization
- Reasoning trace export

**But ONLY after sphere proves it can show thinking.**

---

## The Philosophy

**Old medical software:** Input → Black box → Output (physician must trust)

**AYRA vision:** Input → Visible thinking → Output (physician understands)

**Visual validation proves:** Thinking is visible. No magic. No black box.

**Success:** Physician watches sphere and says, "I see why AYRA asked that."

**Failure:** Physician says, "I have no idea what the sphere is showing me."

---

## Current Status

| Component | Status | Valid? |
|-----------|--------|--------|
| CoreState | ✅ Complete | Yes - exports edges |
| CoreStateAdapter | ✅ Complete | Yes - passes edges |
| Sphere Physics | ⏳ To implement | Not yet tested |
| Node Lifecycle | ⏳ To implement | Not yet tested |
| Edge Drawing | ⏳ To implement | Not yet tested |
| Color Palette | ✅ Defined | Ready |
| Test Scenarios | ✅ Defined | Ready |

**Blocking:** Sphere visualization implementation

**Next:** Build sphere visualization that shows clinical thinking.

---

## When Visual Validation is Complete

You will know because:

1. Sphere animates all three scenarios
2. Physician watches each scenario
3. Physician explains reasoning WITHOUT prompting
4. Sphere shows complete clinical topology
5. Questions are clearly justified by evidence

**Then:** "AYRA shows thinking. Move to interface design."

**Until then:** "Sphere is still a diagram. Not yet thinking made visible."
