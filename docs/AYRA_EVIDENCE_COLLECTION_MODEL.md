# PHASE 10: AYRA Evidence Collection Model

**Architecture Paradigm:** Goal-Driven Evidence Gathering for Diagnostic Space Reduction

**Version:** 1.0 (Framework Definition)

**Date:** 2026-07-05

---

## Core Principle

AYRA does NOT search for a diagnosis.

AYRA guides the clinician to **collect missing evidence for active diagnostic directions**.

The diagnostic space emerges from accumulated evidence, not from choosing a winner.

---

## 1. Diagnostic Direction

A diagnostic direction is a **clinical hypothesis** that can be more or less strongly supported by evidence.

### Examples

- **uip_fibrotic_disease** — Usual Interstitial Pneumonia (fibrotic pattern)
- **nsip** — Nonspecific Interstitial Pneumonia (fibrotic pattern)
- **organizing_pneumonia** — Organizing Pneumonia (inflammatory pattern)
- **infection_acute** — Acute infectious process (bronchiolitis, pneumonia)
- **tuberculosis_active** — Active tuberculosis (mycobacterial infection)
- **hypersensitivity_pneumonitis** — HP (immunological reaction)

### State in Activation Landscape

Each diagnostic direction exists as a node in the activation graph.

Its current activation level represents: "How much is the accumulated evidence supporting this hypothesis?"

```
uip_fibrotic_disease.activation = 0.72
nsip.activation = 0.45
op.activation = 0.22
```

This is NOT "UIP is 72% likely." This is "Given current evidence, UIP region is most strongly activated."

---

## 2. Evidence Node

An evidence node is **any observable or testable clinical fact**.

### Subcategories

**Morphologic Evidence**
- honeycombing
- reticulation
- consolidation
- tree_in_bud
- air_bronchogram
- air_trapping
- centrilobular_nodules

**Distribution Evidence**
- subpleural_distribution
- basal_predominance
- bilateral
- upper_lobe_distribution
- peripheral_distribution
- central_distribution

**Associated Findings**
- traction_bronchiectasis
- pleural_effusion
- cavitation
- lymphadenopathy
- upper_lobe_distribution
- no_honeycombing (negation)
- no_air_trapping (negation)

**Context Evidence**
- fibrotic_ild_context (activated by multiple fibrotic markers)
- infectious_context (activated by TB/infection markers)

### Evidence State

Each evidence node has:
- **activation** ∈ [0, 1] : strength of presence
- **known** : boolean, true if physician has answered about this
- **negation** : if known absence (no_X) is confirmed

```
honeycombing.known = true
honeycombing.activation = 1.0 (definitely present)

air_trapping.known = false
air_trapping.activation = 0.0 (unknown)

no_consolidation.known = true
consolidation.activation = 0.0 (known absent)
```

---

## 3. Evidence Profile

An evidence profile describes **what evidence is needed to evaluate a diagnostic direction**.

### Profile Components

#### Required Evidence
Evidence that MUST be present for direction to be viable.

**UIP Profile - Required Evidence:**
- honeycombing (or traction_bronchiectasis as proxy)
- traction_bronchiectasis
- subpleural_distribution
- basal_predominance
- bilateral

*Interpretation:* UIP cannot exist without fibrotic markers + subpleural-basal distribution.

**TB Profile - Required Evidence:**
- tree_in_bud (or consolidation as proxy)
- upper_lobe_distribution
- cavitation

*Interpretation:* TB diagnosis requires airway/nodular pattern + upper lobe location + cavitation.

**OP Profile - Required Evidence:**
- consolidation (or air_bronchogram as proxy)
- peripheral_distribution
- air_bronchogram

*Interpretation:* OP requires consolidation + peripheral + air bronchogram.

#### Major Supporting Evidence
Evidence that strongly supports direction if present.

**UIP Major:**
- honeycombing (most specific)
- subpleural_basal_predominance
- no_ground_glass (absence of inflammatory pattern)
- no_air_bronchogram (specific for fibrosis, not OP)

**TB Major:**
- cavitation (highly specific for TB)
- upper_lobe_distribution (epidemiologically typical)
- lymphadenopathy (supportive)

**OP Major:**
- air_bronchogram (highly specific)
- peripheral_distribution (typical for OP)
- consolidation (required pattern)

#### Minor Supporting Evidence
Evidence that contributes but is not diagnostic alone.

**UIP Minor:**
- reticulation (nonspecific for ILD)
- traction_bronchiectasis (supportive but not specific)
- bilateral (nonspecific)

**TB Minor:**
- upper_lobe_distribution (epidemiologic, not pathognomonic)
- bilateral (indicates disseminated, not specific)

**OP Minor:**
- ground_glass (common but not specific)
- bilateral (suggests systemic process)

#### Contradicting Evidence
Evidence that argues AGAINST the direction.

**UIP Contradicting:**
- marked_air_trapping (suggests HP or small airway disease, not UIP)
- diffuse_centrilobular_nodules (bronchiocentric, not usual interstitial pattern)
- dominant_consolidation (suggests acute OP/infection, not chronic UIP)
- infectious_markers (tree_in_bud, cavitation)

**TB Contradicting:**
- no_upper_lobe_distribution (TB is epidemiologically upper lobe)
- no_cavitation (cavitation expected in active TB)
- no_lymphadenopathy (TB lymphadenopathy is typical)
- subpleural_basal_only (TB upper, not basilar)

**OP Contradicting:**
- no_consolidation (OP is fundamentally consolidative)
- no_peripheral_distribution (OP is peripheral)
- no_air_bronchogram (OP has bronchi in consolidation)
- honeycombing (indicates chronic fibrosis, not acute OP)

#### Safety: Must-Not-Miss Evidence
Critical evidence that, if present, would shift reasoning regardless of primary hypothesis.

**Always check:**
- cavitation (TB indicator, infection risk)
- honeycombing (advanced fibrosis indicator)
- malignancy_markers (if suspected)
- immunocompromised_findings (if high-risk patient)

---

## 4. Evidence Gap

An evidence gap is **a piece of evidence needed for a diagnostic direction that is currently unknown**.

### Gap Identification

For each active diagnostic direction, identify:
- Required evidence not yet known
- Major supporting evidence not yet known
- Contradicting evidence not yet confirmed absent

### Gap Example

**Scenario:** Patient with reticulation + traction bronchiectasis (known)

**Active directions:** UIP (activation 0.68), NSIP (activation 0.45), HP (activation 0.15)

**UIP Evidence Profile:**
```
Required:
  ✓ honeycombing — KNOWN (present, activation 1.0)
  ✓ traction_bronchiectasis — KNOWN (present, activation 1.0)
  ✓ subpleural_distribution — UNKNOWN ← GAP
  ✓ basal_predominance — UNKNOWN ← GAP
  ? bilateral — UNKNOWN ← GAP

Major Supporting:
  ? no_ground_glass — UNKNOWN ← GAP
  ? no_air_bronchogram — UNKNOWN ← GAP
```

**Evidence Gaps for UIP:**
1. subpleural_distribution (required)
2. basal_predominance (required)
3. bilateral (required)
4. no_ground_glass (major supporting)
5. no_air_bronchogram (major supporting)

**NSIP Gaps:**
```
Required:
  ✓ reticulation — KNOWN
  ? subpleural_sparing — UNKNOWN ← GAP (NSIP has less subpleural predilection)
  
Major:
  ? ground_glass — UNKNOWN ← GAP (NSIP has more GGO than UIP)
```

---

## 5. Next Question Selection Logic

### Algorithm (Conceptual)

**Step 1: Identify All Gaps**

For each active diagnostic direction (activation > threshold), list missing evidence.

**Step 2: Score Gaps by Discriminative Power**

For each gap, calculate: "How much would knowing this evidence reshape the activation landscape?"

```
gap_value = 
  Σ(directions where this evidence would dramatically change activation)
  × (magnitude of expected activation change)
  × (current activation of affected directions)
```

Example:
- Gap: "cavitation" 
- TB direction would strongly activate if known (Δ = +0.4)
- OP direction would weaken if known (Δ = -0.3)
- gap_value = (0.4 + 0.3) × (TB activation 0.35 + OP activation 0.22) ≈ high

- Gap: "bilateral"
- All directions respond somewhat (Δ = ±0.1)
- gap_value = moderate (less discriminative)

**Step 3: Apply Context Filters**

Some gaps may be:
- Already practically resolved (X-ray shows clearly no cavitation)
- Impossible to test with current imaging (patient has contraindication)
- Outside current clinical scope

**Step 4: Select Top Gap**

Choose the gap with highest discriminative value that is:
- Testable with current imaging
- Clinically relevant to active directions
- Not already effectively resolved

**Step 5: Convert Gap to Question**

The gap targets a specific evidence node.

That evidence node has incoming edges from question nodes.

Select the question and ask it.

```
Gap: cavitation (evidence node)
  ← incoming edge from q_cavitation (question node)
  → question_ru = "Есть ли полости распада?"

Ask: "Есть ли полости распада?"
```

---

## 6. Evidence Collection Example Workflow

### Patient Case: Reticulation + Traction + Focal Pattern

**Initial imaging findings:**
```
reticulation.activation = 0.9
traction_bronchiectasis.activation = 0.8
```

**Immediate propagation** (through graph edges):
```
→ fibrotic_ild_context activates (weight 1.0)
→ uip_fibrotic_disease.activation += 0.9 × 3.5 = 3.15 → clamped 1.0
→ nsip.activation += 0.9 × 3.0 = 2.7 → clamped 1.0
```

After convergence:
```
uip_fibrotic_disease: 0.87 (high)
nsip: 0.62 (significant)
op: 0.15 (low)
```

**Evidence gaps identified:**

UIP needs:
- [ ] honeycombing (required)
- [ ] subpleural_distribution (required)
- [ ] basal_predominance (required)
- [ ] no_air_trapping (contradicting must be ruled out)

NSIP needs:
- [ ] subpleural_sparing (required for NSIP distinction)
- [ ] ground_glass (NSIP has more than UIP)

**Discriminative gap analysis:**

Gap "honeycombing":
- UIP: would confirm (Δ = +0.15)
- NSIP: would weaken (Δ = -0.10)
- Discriminative value: HIGH

Gap "subpleural_distribution":
- UIP: required, would confirm (Δ = +0.12)
- NSIP: would weaken (Δ = -0.08)
- Discriminative value: HIGH

Gap "ground_glass":
- UIP: would weaken (Δ = -0.10)
- NSIP: would support (Δ = +0.15)
- Discriminative value: HIGH

**Select top gap:** "honeycombing" (most specific for UIP)

**Ask question:** "Видна ли сотовая перестройка?"

---

### After Answer: Honeycombing Present

```
honeycombing.activation = 1.0 (known, present)
```

**Recompute:**
```
uip_fibrotic_disease.activation += 1.0 × 4.0 = 4.0 → clamped 1.0
nsip.activation -= 1.0 × 0.3 (contradiction) → reduced to 0.32
op.activation -= 1.0 × 0.5 (contradiction) → reduced to 0.05
```

After convergence:
```
uip_fibrotic_disease: 0.95 (very high)
nsip: 0.32 (much lower)
op: 0.05 (minimal)
```

**New gaps:**

UIP remaining needs:
- [ ] subpleural_distribution (required)
- [ ] basal_predominance (required)
- [ ] bilateral (required)

NSIP nearly eliminated, but could still be tested by:
- [ ] ground_glass (would support NSIP if present)
- [ ] subpleural_sparing (would support NSIP)

**Select next gap:** "subpleural_distribution" (UIP required, still unknown)

**Ask question:** "Есть ли субплевральное расположение изменений?"

---

### After Answer: Subpleural Distribution Present

```
subpleural_distribution.activation = 1.0
```

**Landscape reshape:**
```
uip_fibrotic_disease: 0.98 (confirming)
nsip: 0.20 (nearly excluded)
```

At this point, UIP is confirmed with high confidence.

Next questions test remaining UIP requirements or rule out minor alternatives:
- "Есть ли базальное преобладание?"
- "Есть ли двустороннее поражение?"

Or test safety: "Любые признаки малигнизации?"

---

## 7. Key Rules

### Rule 1: No Separate Evidence Engine

Evidence Profile is DATA in the graph, not a separate reasoning system.

ClinicalGraphEngine remains the ONLY reasoning engine.

Evidence propagates through weighted edges, same as any other node.

### Rule 2: Every Question Targets Missing Evidence

No question exists without a corresponding evidence node it tests.

No question can be asked unless that evidence node is:
- Unknown (not yet answered)
- Relevant to at least one active direction
- Discriminative enough to be worth asking

### Rule 3: Evidence Profiles as Graph Data (Future)

Evidence profiles will be represented as:
- **evidence_profile** node type (future)
- **requires_evidence** edge (profile → evidence node)
- **major_supports** edge (profile → evidence node)
- **contradicts** edge (evidence node → profile)

Today: profiles are conceptual. Phase B: profiles become graph nodes.

### Rule 4: No Hardcoded Diagnostic Logic

No Python code contains decision rules like:
- "If honeycombing present, UIP probability = 0.9"
- "If tree_in_bud + upper_lobe, TB score = X"
- "If no cavitation, TB score -= Y"

All such logic flows through graph edges and weights.

### Rule 5: Evidence Profiles Are Declarative

Each diagnostic direction has an associated profile.

Profile describes evidence needs in clinical terms.

Profile is auditable, modifiable, publishable.

Not hidden in code.

---

## 8. Migration Path

### Phase A: Document Model (NOW)

Define evidence collection architecture conceptually.

Create this document.

Validate with stakeholders.

### Phase B: Add Evidence Profiles to Graph

For three diagnostic directions only:
- uip_fibrotic_disease
- tuberculosis_active  
- organizing_pneumonia

Add new node types:
- **evidence_requirement** (required evidence gate)
- **evidence_profile** (metadata node)

Add edges:
- diagnostic_direction → requires_evidence → evidence_node
- diagnostic_direction → major_supports ← evidence_node
- evidence_node → contradicts → diagnostic_direction

Example:
```
uip_fibrotic_disease 
  --requires_evidence--> req_uip_honeycombing
  --requires_evidence--> req_uip_subpleural
  <--major_supports-- honeycombing
  <--major_supports-- subpleural_distribution
  <--contradicts-- marked_air_trapping
```

### Phase C: Manual Testing

Three manual test cases:
1. **UIP Evidence Collection**
   - Patient: reticulation + traction + focal
   - System should ask: honeycombing, subpleural, basal, bilateral
   - Test: does question sequence match UIP profile?

2. **TB Evidence Collection**
   - Patient: tree_in_bud + upper_lobe
   - System should ask: cavitation, lymphadenopathy
   - Test: does sequence discriminate TB from infection?

3. **OP Evidence Collection**
   - Patient: consolidation + peripheral
   - System should ask: air_bronchogram, distinguishers from OP
   - Test: does sequence prevent misdiagnosis as UIP?

### Phase D: Engine Update (If Necessary)

Only after Phase C manual validation:

May update ClinicalGraphEngine IF needed to:
- Optimize gap scoring
- Add evidence profile lookup methods
- Improve question selection based on gaps

But NO conceptual changes to activation propagation.

The engine will already work with Phase B graph structure.

Phase D is optimization only, not rearchitecture.

---

## 9. Evidence Collection vs. Diagnostic Selection

### The Critical Distinction

**Diagnostic Selection System** (OLD WAY):
```
1. Gather evidence
2. Calculate probability for each hypothesis
3. Return highest probability as diagnosis
```

**Evidence Collection System** (NEW WAY - AYRA):
```
1. Evidence activates compatible hypotheses
2. System identifies missing evidence gaps
3. System asks question to best discriminate active hypotheses
4. Doctor answers
5. Evidence updates, activation landscape reshapes
6. Repeat until clinical confidence sufficient
```

Key difference: We don't seek "the" diagnosis. We seek evidence that separates plausible hypotheses.

---

## 10. Safety in Evidence Collection

### Must-Not-Miss Evidence

Certain evidence, if present, must interrupt the normal evidence-collection flow:

- **Cavitation** → consider TB, malignancy
- **Honeycombing** → advanced fibrosis, poor prognosis
- **Malignancy markers** → stop differential, urgent escalation
- **Immunocompromise evidence** → changes entire hypothesis set

These are represented as:
- High-value edges
- Safety context nodes
- Required observations with high criticality

---

## 11. Scaling Evidence Profiles

### For Each New Diagnostic Direction

Add:
1. Evidence profile definition (what evidence supports/contradicts)
2. Graph nodes for required observations
3. Edges from direction to evidence nodes
4. Question nodes that test that evidence

Example (future): Adding Aspiration Pneumonia

```
Evidence profile:
  Required: lower_lobe, consolidation, history_of_aspiration
  Major: air_bronchogram, dependent_zones
  Contradicts: upper_lobe_distribution, bilateral_symmetric

Add to graph:
  aspiration_pneumonia --requires_evidence--> lower_lobe
  aspiration_pneumonia --major_supports-- consolidation
  upper_lobe_distribution --contradicts--> aspiration_pneumonia
```

No changes to ClinicalGraphEngine code.

Just add nodes and edges.

---

## Conclusion

Evidence Collection Model transforms AYRA from a "diagnostic decision system" to a "clinical thinking assistant."

The system doesn't choose a diagnosis.

The system **guides evidence gathering to clarify the clinical picture** in the presence of diagnostic uncertainty.

This is closer to how expert radiologists actually think:
- See findings
- Formulate hypotheses
- Seek evidence to distinguish hypotheses
- Refine picture with each new observation
- Stop when confident enough to make clinical decision

---

**Next Step:** Phase B—add evidence profiles to Clinical Knowledge Graph for UIP, TB, OP.

