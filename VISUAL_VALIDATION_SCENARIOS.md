# VISUAL VALIDATION — Three Clinical Scenarios

**Phase:** Visual Validation (No JSON, Only Thinking)  
**Criterion:** Without UI panels, physician understands why AYRA asks each question

---

## Scenario 1: Ground Glass Only

### Input
"Матовое стекло в верхней доле правого лёгкого"  
(Ground glass in right upper lobe)

### Timeline: Sphere Visualization

#### T=0ms: Scene Empty
```
Central sphere, empty darkness
Waiting for thought to birth
```

#### T=100ms: Location Birth [FRAME 1]
```
Node appears: "RIGHT SIDE"
├─ Position: 12 o'clock (right hemisphere)
├─ Color: Blue (location shell)
├─ Opacity: Birth animation (0→1 over 300ms)
├─ Scale: Birth bounce (0.8→1.0)
└─ Label: Visible, right-aligned

Node appears: "UPPER LOBE"
├─ Position: 1 o'clock (upper hemisphere, right)
├─ Color: Blue (location shell)
├─ Opacity: Birth animation (0→1 over 300ms, delayed 150ms)
├─ Scale: Birth bounce (0.8→1.0)
└─ Label: Visible, above first node

[Visual effect: Two blue location nodes materialize]
[Physician sees: "The system is identifying location"]
```

#### T=400ms: Pattern Birth [FRAME 2]
```
Node appears: "GROUND GLASS"
├─ Position: Center-right (directly below locations)
├─ Color: Green (finding shell)
├─ Opacity: Birth animation (0→1)
├─ Scale: Birth bounce (0.8→1.0)
├─ Label: Visible, bright
└─ Glow: Soft green aura (pattern being recognized)

[Visual effect: Green finding node blooms at center]
[Physician sees: "Ground glass pattern identified"]
```

#### T=600ms: Location → Finding Edges Appear [FRAME 3]
```
Edge 1: RIGHT SIDE ──localizes──> GROUND GLASS
├─ Color: Light blue (location edge)
├─ Width: Thin (0.5px)
├─ Opacity: Draw animation (0→0.6 over 300ms)
├─ Label: "localizes" (appears on hover)
└─ Direction: Arrow pointing from RIGHT SIDE toward GROUND GLASS

Edge 2: UPPER LOBE ──localizes──> GROUND GLASS
├─ Color: Light blue (location edge)
├─ Width: Thin (0.5px)
├─ Opacity: Draw animation (0→0.6 over 300ms, sequential)
├─ Label: "localizes" (appears on hover)
└─ Direction: Arrow pointing from UPPER LOBE toward GROUND GLASS

[Visual effect: Lines grow from location nodes to finding]
[Physician sees: "This finding IS in these locations"]
[Physics: Nodes slightly repel, edges act as gravity]
```

#### T=800ms: Syndrome Birth [FRAME 4]
```
Node appears: "GGO PATTERN"
├─ Position: Lower-right (below GROUND GLASS)
├─ Color: Yellow (syndrome shell)
├─ Opacity: Birth animation (0→1)
├─ Scale: Birth bounce (0.8→1.0)
├─ Label: Visible, pulsing
└─ Glow: Medium yellow aura (pattern recognized)

[Visual effect: Yellow syndrome node appears]
[Physician sees: "System recognizes this as GGO pattern"]
```

#### T=1000ms: Pattern → Syndrome Edge Appears [FRAME 5]
```
Edge: GROUND GLASS ──characterizes──> GGO PATTERN
├─ Color: Medium yellow (pattern edge)
├─ Width: Medium (1px)
├─ Opacity: Draw animation (0→0.7)
├─ Strength animation: Pulse (0.6→0.8→0.6) to show importance
├─ Label: "characterizes" (shows on hover)
└─ Direction: Arrow from GROUND GLASS to GGO PATTERN

[Visual effect: Line grows between finding and syndrome]
[Physics: GGO PATTERN node pulled toward GROUND GLASS]
[Physician sees: "This pattern FORMS from the finding"]
```

#### T=1300ms: Diagnosis Birth (Multiple) [FRAME 6]
```
Node appears: "POSSIBLE INFECTION"
├─ Position: Bottom-center (focal position, lower hemisphere)
├─ Color: Red with bright aura (diagnosis shell, focal)
├─ Opacity: Birth animation (0→1)
├─ Scale: Birth bounce (0.8→1.0) + extra (1.0→1.1 for emphasis)
├─ Label: Visible, bright white text, centered
├─ Glow: Large red aura (focal node)
├─ Pulse: 1Hz breathing animation (0.95→1.05)
└─ Brightness: Higher than other nodes

Node appears: "REQUIRES CLINICAL CORRELATION"
├─ Position: Bottom-left (alternative position)
├─ Color: Orange with dim aura (diagnosis shell, alternative)
├─ Opacity: Birth animation (0→1, delayed 100ms)
├─ Scale: Birth bounce (0.8→1.0)
├─ Label: Visible, gray text (less prominent)
├─ Glow: Small orange aura (alternative)
└─ Brightness: Dimmer than focal

[Visual effect: Two diagnosis nodes bloom at bottom]
[Physician sees: "System has two hypotheses; one is primary"]
[Hierarchy: Red (certain) vs Orange (uncertain)]
```

#### T=1600ms: Finding → Diagnosis Edges [FRAME 7]
```
Edge 1: GROUND GLASS ──supports──> POSSIBLE INFECTION
├─ Color: Bright red (strong support)
├─ Width: Thick (1.5px, shows importance)
├─ Opacity: Stable (0.8)
├─ Strength animation: Continuous pulse (evidence flowing)
├─ Label: "supports" + confidence (0.75)
└─ Direction: Multiple arrows converging on focal diagnosis

Edge 2: GROUND GLASS ──supports──> REQUIRES CLINICAL CORRELATION
├─ Color: Light orange (weak support)
├─ Width: Thin (0.8px)
├─ Opacity: Lower (0.5)
├─ Strength animation: Occasional pulse
├─ Label: "supports" + confidence (0.2)
└─ Direction: Single arrow to alternative

[Visual effect: Support edges grow from finding to both diagnoses]
[Physics: POSSIBLE INFECTION pulled up by strong edge, becomes focal]
[Physician sees: "This finding supports both, but one more than other"]
```

#### T=1900ms: Syndrome → Diagnosis Edge [FRAME 8]
```
Edge: GGO PATTERN ──supports──> POSSIBLE INFECTION
├─ Color: Red (supporting focal diagnosis)
├─ Width: Medium (1.2px)
├─ Opacity: Stable (0.75)
├─ Strength animation: Pulse matching finding edge (shows convergence)
├─ Label: "supports" + confidence (0.80)
└─ Direction: Arrow from syndrome to focal diagnosis

[Visual effect: Additional edge from syndrome to diagnosis]
[Physics: Multiple edges pull POSSIBLE INFECTION upward]
[Network geometry: Focal diagnosis becomes clear center of gravity]
[Physician sees: "Both finding AND pattern support this diagnosis"]
```

#### T=2200ms: Question Birth [FRAME 9]
```
Node appears: "? TRACTION BRONCHIECTASIS"
├─ Position: Far bottom (question position, deepest node)
├─ Color: Cyan with pulsing border (question shell)
├─ Opacity: Birth animation (0→1)
├─ Scale: Birth bounce (0.8→1.0) + question mark icon
├─ Label: Visible, question mark icon, cyan text
├─ Icon: Animated question mark (rotates slowly)
├─ Animation: Continuous "pulse of inquiry" (glow expands/contracts)
└─ Audio: Subtle chime (if audio enabled)

[Visual effect: Question node appears at inquiry position]
[Physician sees: "AYRA formulates a question"]
```

#### T=2500ms: Diagnosis → Question Edge [FRAME 10]
```
Edge: POSSIBLE INFECTION ──leads_to_question──> ? TRACTION BRONCHIECTASIS
├─ Color: Cyan (inquiry edge)
├─ Width: Medium (1.2px)
├─ Opacity: Draw animation (0→0.7)
├─ Strength animation: Continuous flow toward question (shows reasoning)
├─ Arrow style: Dashed line (indicating inquiry/uncertainty)
├─ Label: "leads_to_question" (shows on hover)
└─ Direction: Arrow from diagnosis to question

[Visual effect: Dashed cyan line from diagnosis to question]
[Physician sees: "Diagnosis GENERATED this question"]
[Causal chain visible: Finding→Pattern→Diagnosis→Question]
```

#### T=3000ms: Stable State [FRAME 11]
```
COMPLETE COGNITIVE NETWORK VISIBLE:

┌─────────────────────────────────────────────┐
│                                             │
│         RIGHT SIDE ────┐   UPPER LOBE ──┐ │
│              localizes \ /                 │
│                        ↓ localizes         │
│                  GROUND GLASS (🟢)         │
│                    │   ↓                    │
│                    │ characterizes          │
│                    │   ↓                    │
│                    │ GGO PATTERN (🟡)       │
│                    │   /                    │
│    supports (0.75) │  / supports (0.80)     │
│                    ↓ ↓                      │
│        POSSIBLE INFECTION (🔴⭐)            │
│                    ↓                        │
│           leads_to_question                 │
│                    ↓                        │
│      ? TRACTION BRONCHIECTASIS (🔵?)        │
│                                             │
│  Alternative:                               │
│  REQUIRES CLINICAL CORRELATION (🟠)         │
│         ↖ weak support (0.2)               │
│                                             │
└─────────────────────────────────────────────┘

Colors visible:
- Blue nodes: Locations
- Green nodes: Findings
- Yellow nodes: Syndromes
- Red nodes: Primary diagnosis (focal)
- Orange nodes: Alternative diagnosis
- Cyan nodes: Questions

Edges visible:
- Blue lines: Location relationships (localizes)
- Yellow lines: Pattern relationships (characterizes)
- Red lines: Strong support (finding→diagnosis)
- Orange lines: Weak support (finding→alternative)
- Cyan dashed: Reasoning path (diagnosis→question)

Network effects:
- Nodes: Stable positions, gentle breathing
- Edges: Continuous color pulse (evidence flow)
- Focal node: Brightest, largest, pulsing
- Question node: Animated question mark

[Physician sees: COMPLETE REASONING TOPOLOGY]
[Thinking visible: Why GGO matters, why infection suspected, why traction matters]
[No UI panels needed: Sphere tells the story]
```

#### T=3500ms-5000ms: Waiting for Answer
```
Question node pulses, asking
All edges maintain pulsing flow
Focal diagnosis stays bright
Alternative dims further

Physician can now:
- Hover over edges to see rationale
- Click nodes to see properties
- Rotate sphere to see different angles
- Understand complete reasoning

WITHOUT SAYING ANYTHING, physician sees:
1. WHERE the finding is (location edges)
2. WHAT pattern it forms (pattern edges)
3. WHY diagnosis is primary (support edges)
4. WHAT to check next (question)
```

---

## Scenario 2: Ground Glass + Traction Bronchiectasis

### Input
"Матовое стекло в верхней доле правого лёгкого, видны тракционные бронхоэктазии"  
(Ground glass with traction bronchiectasis)

### Timeline Changes from Scenario 1

#### T=0-1600ms: Same as Scenario 1
```
Location nodes appear
Finding node appears
Syndrome (GGO) appears
All edges connecting them appear
Same as Scenario 1
```

#### T=1600ms: NEW Finding Birth [FRAME 7B]
```
Node appears: "TRACTION BRONCHIECTASIS"
├─ Position: Right side (additional finding, same shell as GROUND GLASS)
├─ Color: Green (finding shell)
├─ Opacity: Birth animation (0→1)
├─ Scale: Birth bounce (0.8→1.0)
├─ Label: Visible, bright
└─ Glow: Green aura (additional finding)

[Visual effect: Second green node appears]
[Physician sees: "Additional finding identified"]
```

#### T=1800ms: Location → Second Finding Edge [FRAME 8B]
```
Edge: RIGHT SIDE ──localizes──> TRACTION BRONCHIECTASIS
Edge: UPPER LOBE ──localizes──> TRACTION BRONCHIECTASIS
├─ Same as previous location edges
├─ Color: Light blue
└─ Create network mesh with locations

[Visual effect: Second finding also localized]
[Network: Both findings share same location roots]
```

#### T=2000ms: Second Finding → Syndrome Edge [FRAME 9B]
```
Edge: TRACTION BRONCHIECTASIS ──characterizes──> GGO PATTERN
├─ Color: Medium yellow
├─ Width: Medium (1px)
├─ Opacity: Draw animation (0→0.7)
└─ Direction: Arrow from second finding to syndrome

[Visual effect: Both findings now support same syndrome]
[Network: Syndrome becomes convergence point]
[Physician sees: "Multiple findings form same pattern"]
```

#### T=2200ms: Diagnosis Changed [FRAME 10B]
```
POSSIBLE INFECTION node still focal, but:

NEW Edge: TRACTION BRONCHIECTASIS ──supports──> POSSIBLE INFECTION
├─ Color: Bright red (STRONG support - traction means inflammation!)
├─ Width: Thick (1.5px, thicker than before)
├─ Opacity: Stable (0.85)
├─ Strength animation: Vigorous pulse (high confidence)
├─ Confidence: 0.85 (higher than ground_glass alone at 0.75)
└─ Label: "supports" + confidence (0.85)

[Visual effect: Thick red edge from traction to diagnosis]
[Physics: POSSIBLE INFECTION pulled stronger (more confident)]
[Physician sees: "Traction strongly confirms diagnosis"]
```

#### T=2400ms: Alternative Diagnosis Dims Further [FRAME 11B]
```
REQUIRES CLINICAL CORRELATION node:
├─ Opacity: Decreases (0.8→0.5)
├─ Brightness: Decreases
├─ Color: Becomes grayer/duller
├─ Glow: Shrinks

Edge to alternative:
├─ Opacity: Decreases (0.5→0.2)
├─ Width: Thins (0.8→0.5px)
└─ Confidence shown: 0.15 (even lower now)

[Visual effect: Alternative diagnosis fades]
[Physician sees: "This hypothesis less likely now"]
```

#### T=2600ms: Same Question Birth [FRAME 12B]
```
Node appears: "? TRACTION BRONCHIECTASIS"
[Same as Scenario 1, but now it's confirming existing finding]

BUT: Connection changes!

Edge: TRACTION BRONCHIECTASIS ──leads_to_question──> ? TRACTION BRONCHIECTASIS
├─ Color: Cyan
├─ Width: Thick (confirms finding)
├─ Arrow style: SOLID (not dashed - confirms, not inquires)
└─ Label: "confirms_finding"

Edge: POSSIBLE INFECTION ──leads_to_question──> ? TRACTION BRONCHIECTASIS
├─ Color: Cyan
├─ Width: Medium (supporting reasoning)
├─ Arrow style: Dashed (inquiry edge)
└─ Label: "confirms_diagnosis"

[Visual effect: Question connected to BOTH finding and diagnosis]
[Physician sees: "Check existing traction AND confirm diagnosis"]
```

#### T=3000ms: Stable State [FRAME 13B]
```
ENHANCED COGNITIVE NETWORK:

┌──────────────────────────────────────────────┐
│                                              │
│    RIGHT SIDE ─────┐  UPPER LOBE ────┐     │
│           localizes\         localizes\     │
│                    ↓                   ↓     │
│            GROUND GLASS (🟢)  TRACTION (🟢) │
│               ↓      \         /            │
│          characterizes⤨ characterizes       │
│               ↓        X        ↓            │
│             GGO PATTERN (🟡)                 │
│          ╱          ╲                       │
│    0.75 ╱            ╲ 0.85 (STRONGER!)     │
│        ↙              ↘                     │
│  POSSIBLE INFECTION (🔴⭐)                   │
│               ↓                             │
│      leads_to_question                      │
│               ↓                             │
│  ? TRACTION BRONCHIECTASIS (🔵)             │
│  (Now confirming, not just asking)          │
│                                              │
│  Network Effect:                             │
│  - Two findings converge on same pattern     │
│  - Both support same diagnosis               │
│  - Diagnosis confidence INCREASED            │
│  - Question becomes CONFIRMATION             │
│                                              │
└──────────────────────────────────────────────┘

[Physician sees: STRONGER EVIDENCE]
[Thinking: Two independent findings → same diagnosis]
[Confidence visible: Stronger edges, brighter focal node]
```

---

## Scenario 3: Ground Glass + Traction + Honeycombing

### Input
"Матовое стекло, тракционные бронхоэктазии, сотовая трансформация в верхней доле"  
(Ground glass + traction + honeycombing pattern)

### Timeline Changes

#### T=0-2200ms: Same as Scenario 2
```
All previous nodes and edges appear
Three findings: GROUND GLASS, TRACTION, now add:
```

#### T=2200ms: Honeycombing Finding Birth [FRAME 10C]
```
Node appears: "HONEYCOMBING"
├─ Position: Upper-right (third finding)
├─ Color: Green (finding shell)
├─ Opacity: Birth animation (0→1)
├─ Scale: Birth bounce (0.8→1.0)
├─ Label: Visible, bright
└─ Glow: Green aura with intensity (strongest finding)

[Visual effect: Third green node appears]
[Physician sees: "Honeycombing detected - most serious finding"]
```

#### T=2400ms: Location → Honeycombing Edge [FRAME 11C]
```
Edge: RIGHT SIDE ──localizes──> HONEYCOMBING
Edge: UPPER LOBE ──localizes──> HONEYCOMBING
└─ All three findings share location roots

[Visual effect: Network mesh grows denser]
```

#### T=2600ms: Honeycombing → Syndrome [FRAME 12C]
```
Edge: HONEYCOMBING ──characterizes──> GGO PATTERN
[New edge added to syndrome]

BUT NEW SYNDROME APPEARS:

Node appears: "FIBROSIS PATTERN"
├─ Position: Below GGO PATTERN
├─ Color: Orange/red (advanced syndrome)
├─ Label: "FIBROSIS PATTERN"
└─ Significance: Critical pattern

Edge: HONEYCOMBING ──characterizes──> FIBROSIS PATTERN
├─ Color: Bright red (strong indicator)
├─ Width: Thick (1.5px)
└─ Opacity: 0.8

[Visual effect: Second syndrome appears, connected to traction]
[Physician sees: "Honeycombing indicates FIBROSIS, not just inflammation"]
```

#### T=2800ms: Diagnosis Network Transformation [FRAME 13C]
```
POSSIBLE INFECTION node:
├─ Opacity: DECREASES (0.8→0.3)
├─ Brightness: DIMS significantly
├─ Glow: Nearly disappears
└─ Position: Sinks lower (less focal)

NEW Diagnosis Node appears: "UIP PATTERN"
├─ Position: Bottom-center (NEW focal position)
├─ Color: Deep red with bright aura (diagnosis shell, NOW focal)
├─ Opacity: Birth animation (0→1)
├─ Scale: Birth bounce (0.8→1.0) + extra emphasis
├─ Label: "UIP PATTERN" (in capital, centered)
├─ Glow: Large bright red aura (highest priority)
└─ Pulse: Fast breathing (1.5Hz - urgent)

[Visual effect: Diagnosis completely shifts]
[Physician sees: "DIAGNOSIS CHANGED - This is now UIP, not infection"]
[Dramatic network reorganization]
```

#### T=3000ms: New Support Edges [FRAME 14C]
```
Edge: TRACTION BRONCHIECTASIS ──supports──> UIP PATTERN
├─ Color: Bright red
├─ Width: Very thick (2px - strongest edge)
├─ Confidence: 0.95 (very high)
└─ Label: "supports" + 0.95

Edge: HONEYCOMBING ──supports──> UIP PATTERN
├─ Color: Bright red
├─ Width: Very thick (2px)
├─ Confidence: 0.98 (extremely high)
└─ Label: "supports" + 0.98

Edge: GGO PATTERN ──supports──> UIP PATTERN
├─ Color: Bright red
├─ Width: Thick (1.5px)
├─ Confidence: 0.85
└─ Label: "supports" + 0.85

[Visual effect: Multiple thick red edges converging on NEW focal diagnosis]
[Physics: UIP PATTERN pulled upward by strong support edges]
[Physician sees: "ALL evidence points to UIP"]
```

#### T=3200ms: Alternative Diagnosis Disappears [FRAME 15C]
```
REQUIRES CLINICAL CORRELATION node:
├─ Opacity: Collapses to 0 (disappears)
├─ Node: Fades out of view
└─ Edges: Detach and dissolve

[Visual effect: Alternative hypothesis removed from network]
[Physician sees: "That hypothesis is now irrelevant"]
```

#### T=3400ms: New Question Birth [FRAME 16C]
```
Question changes to: "? ARCHITECTURAL DISTORTION"
├─ Position: Bottom-center (new inquiry position)
├─ Color: Cyan with pulsing border
├─ Label: "? ARCHITECTURAL DISTORTION"
└─ Icon: Question mark animation

[Visual effect: New question appears]
[Physician sees: "Next clinical question is about architectural changes"]
```

#### T=3600ms: Question Edges [FRAME 17C]
```
Edge: UIP PATTERN ──leads_to_question──> ? ARCHITECTURAL DISTORTION
├─ Color: Cyan
├─ Width: Thick (confirmed reasoning)
├─ Arrow style: Solid (high confidence query)
└─ Label: "confirms_hypothesis"

Edge: HONEYCOMBING ──leads_to_question──> ? ARCHITECTURAL DISTORTION
├─ Color: Cyan
├─ Width: Thick
└─ Label: "confirms_finding"

[Visual effect: Multiple thick cyan edges to question]
[Physician sees: "Question comes directly from strongest evidence"]
```

#### T=4000ms: Stable State [FRAME 18C]
```
COMPLETE TRANSFORMED NETWORK:

┌────────────────────────────────────────────┐
│                                            │
│  RIGHT SIDE ──┐  UPPER LOBE ───┐         │
│      │localizes└────┬────localizes└─┐     │
│      ↓              ↓               ↓      │
│  GROUND GLASS  TRACTION  HONEYCOMBING      │
│  (🟢)          (🟢)       (🟢 STRONGEST)   │
│      ╲            │         ╱              │
│       ╲           │        ╱               │
│        characterizes characterizes         │
│         ╲        │        ╱                │
│          ↘       ↓       ╱                 │
│            GGO PATTERN  FIBROSIS PATTERN   │
│            (🟡)         (🟡 NEW!)          │
│              ╲            ╱                │
│               ╲          ╱                 │
│         0.85   ╲        ╱ 0.98             │
│                 ↘      ↙   (VERY STRONG!)  │
│              UIP PATTERN (🔴⭐⭐⭐)         │
│              (NOW FOCAL! URGENT!)         │
│                    ↓                       │
│          leads_to_question                 │
│                    ↓                       │
│  ? ARCHITECTURAL DISTORTION (🔵)           │
│                                            │
│ OLD DIAGNOSIS (POSSIBLE INFECTION)         │
│ ───> FADED TO GRAY (irrelevant now)        │
│                                            │
│ Network Transformation:                    │
│ - Evidence accumulated                     │
│ - Diagnosis CHANGED (infection→fibrosis)   │
│ - Confidence INCREASED                     │
│ - Question EVOLVED to next step            │
│                                            │
└────────────────────────────────────────────┘

[COMPLETE COGNITIVE TRANSFORMATION VISIBLE]
[Physician sees: REAL CLINICAL REASONING]
[No words needed: Network tells diagnostic story]
[Without UI: Only sphere, physician understands WHY]
```

---

## Visual Validation Criteria

### ✅ Criterion 1: Node Appearance
**Physician sees when node appears:**
- Location (blue): First
- Finding (green): After location
- Syndrome (yellow): After finding
- Diagnosis (red): After syndrome
- Question (cyan): Last

**What this proves:** Sequential reasoning, not random

### ✅ Criterion 2: Edge Appearance
**Physician sees when edge appears:**
- Location→Finding: Immediately
- Finding→Syndrome: After finding appears
- Finding→Diagnosis: After syndrome
- Syndrome→Diagnosis: Reinforcing
- Diagnosis→Question: After diagnosis focal

**What this proves:** Causal chain visible, edges show reasoning

### ✅ Criterion 3: Edge Strength Evolution
**Scenario 1 to 3 progression:**
- Scenario 1: Single edge supports diagnosis (0.75 confidence)
- Scenario 2: Two edges support diagnosis (0.75 + 0.85, strengthening)
- Scenario 3: Three edges support UIP (0.85 + 0.95 + 0.98, overwhelming)

**What this proves:** Evidence accumulation visualized

### ✅ Criterion 4: Diagnosis Shift
**Scenarios 1→2→3:**
- Scenario 1: Possible Infection (uncertain)
- Scenario 2: Still Possible Infection (stronger)
- Scenario 3: UIP Pattern (focal, urgent)

**What this proves:** Diagnosis evolves with evidence, not static

### ✅ Criterion 5: Question Reasoning
**Physician can explain each question without UI:**
- Scenario 1: "What's the traction status?" (confirms infection vs other)
- Scenario 2: "Check traction" (already found, confirms infection)
- Scenario 3: "Check distortion" (architectural signs point to UIP)

**What this proves:** Question logic transparent in network

### ✅ Criterion 6: Alternative Hypothesis Behavior
**Alternative hypothesis visibility:**
- Scenario 1: Present but dim
- Scenario 2: Dimmer, losing relevance
- Scenario 3: Completely invisible (irrelevant)

**What this proves:** Differential reasoning collapsed to primary as evidence mounts

---

## Success Condition

**Test:** Remove all UI panels. Show only sphere with three scenario animations.

**Pass Criteria:** Physician without any medical AI background watches each scenario and can answer:

1. **Scenario 1:** "Why is AYRA asking about traction?"
   - Correct answer: "To see if it's fibrosis or inflammation"
   
2. **Scenario 2:** "What changed when traction was added?"
   - Correct answer: "Diagnosis confidence increased"
   
3. **Scenario 3:** "Why did the diagnosis completely change?"
   - Correct answer: "Honeycombing is definitive for fibrosis, not infection"

**If physician can answer all three from sphere alone → VISUAL VALIDATION PASS**

---

## Implementation Note

These scenarios describe what sphere MUST DO to pass visual validation. The animations, edges, and node lifecycle are not optional—they are proof that thinking is visible without text or UI.

Sphere visualization layer must implement:
- ✅ Birth animations (nodes materializing over time)
- ✅ Edge drawing animations (relationships appearing sequentially)
- ✅ Node lifetime management (focal nodes bright, alternatives dim)
- ✅ Physics (nodes move toward stronger evidence)
- ✅ Color differentiation (shells by type)
- ✅ Confidence visualization (edge thickness/opacity by strength)
- ✅ Question differentiation (cyan + question mark icon)

Without these, sphere is just a 3D diagram. With them, sphere becomes COGNITION MADE VISIBLE.
