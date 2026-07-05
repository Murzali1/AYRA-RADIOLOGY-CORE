# AYRA: A Weighted Clinical Activation Graph

**Architecture Paradigm:** Activation Propagation Through Weighted Node-Edge Network

**Version:** 1.0 (First Principles)

**Date:** 2026-07-05

---

## 1. Vision

AYRA is not a system that executes decisions.

AYRA is not a machine that follows rules.

AYRA is not a program that implements algorithms.

AYRA is a **network of clinical meanings connected by weighted relationships** through which activation propagates until uncertainty resolves.

Think of AYRA not as software, but as a **clinical thinking substrate**—like the human cortex, but made of radiological concepts.

---

## 1.5. Minimal Ontology Contract (LOCKED ARCHITECTURE)

AYRA's entire reasoning substrate consists of exactly TWO primitives:

### Primitive 1: Node

```
{
  id: string,
  type: string (optional, for classification only),
  label_ru: string,
  label_en: string,
  metadata: object (optional, clinical context)
}
```

Any clinical concept is a node. No special types. No privileged categories.

### Primitive 2: Edge

```
{
  from: node_id,
  to: node_id,
  relation: string (one of: 6 types below),
  weight: float (positive or negative),
  conditions: object (optional, context gates),
  metadata: object (optional, clinical rationale)
}
```

Any relationship between concepts is an edge. Weight encodes directionality and strength.

---

## Edge Types (Closed Vocabulary)

AYRA uses exactly 6 edge types. **No new types added without architecture board approval.**

### 1. evidence
**Purpose:** Clinical evidence connection between concepts.

**Weight:** Positive (supports) or negative (contradicts).

**Examples:**
```
honeycombing → uip_fibrotic_disease (weight: +4.0)  [strong support]
tree_in_bud → uip_fibrotic_disease (weight: -3.0)   [contradicts]
subpleural → uip (weight: +3.5)                       [support]
cavitation → organizing_pneumonia (weight: -2.0)    [contradicts]
```

**Principle:** All clinical reasoning is evidence propagation. Positive weights support activation. Negative weights suppress.

### 2. activation
**Purpose:** Activates context or semantic region.

**Weight:** Typically positive (context activates when source activates).

**Examples:**
```
reticulation → fibrotic_ild_context (weight: +1.0)
tree_in_bud → infectious_context (weight: +1.0)
ground_glass → alveolar_inflammatory_context (weight: +1.0)
```

**Principle:** Contexts gate which questions are allowed, which diagnoses are considered.

### 3. question_target
**Purpose:** Question node resolves a specific evidence/observation node.

**Weight:** Always 1.0 (binary: either the question addresses this node or not).

**Examples:**
```
q_honeycombing → honeycombing (weight: 1.0)
q_cavitation → cavitation (weight: 1.0)
q_upper_lobe → upper_lobe_distribution (weight: 1.0)
```

**Principle:** Questions are semantic handles to activate unknown nodes. One question may target one observation node.

### 4. requirement
**Purpose:** Target node is a prerequisite/gate for evaluating another node.

**Weight:** Typically 1.0-1.5 (indicates necessity).

**Examples:**
```
uip_fibrotic_disease → req_uip_honeycombing (weight: 1.5)
tuberculosis_active → req_tb_cavitation (weight: 1.5)
```

**Principle:** Epistemic gates. Some diagnoses cannot be evaluated without resolving specific observations.

### 5. safety
**Purpose:** Links a node to a must-not-miss clinical risk.

**Weight:** Typically high (3.0-5.0) to signal criticality.

**Examples:**
```
focal_ground_glass → adenocarcinoma_risk (weight: 3.0)
honeycombing → advanced_fibrosis_risk (weight: 4.0)
cavitation → infection_risk (weight: 4.5)
```

**Principle:** Safety nodes have high propagation weight. Must-not-miss risks activate whenever their source activates.

### 6. conflict
**Purpose:** Explicit contradiction or incompatibility between concepts.

**Weight:** Negative (typically -2.0 to -5.0).

**Examples:**
```
dominant_consolidation → typical_uip_pattern (weight: -3.0)
bilateral_symmetric → aspiration_pneumonia (weight: -2.5)
no_honeycombing → uip_mandatory_diagnostic_gate (weight: -5.0)
```

**Principle:** Conflicts suppress activation. Negative weight indicates mutual incompatibility.

---

## Adding New Edge Types

**FORBIDDEN** without Chief/Doctor approval:

Adding edge types requires documenting:
1. Why existing 6 types insufficient
2. Propagation mechanics (how weight flows)
3. Clinical interpretation
4. Example edges with weights

**ALLOWED** without approval:

New edges using existing 6 types + arbitrary metadata.

Example:
```
{
  from: "new_finding",
  to: "new_diagnosis",
  relation: "evidence",
  weight: 2.5,
  metadata: {
    clinical_rationale: "High specificity for this condition",
    peer_reviewed_source: "Citation",
    evidence_strength: "MODERATE"
  }
}
```

Metadata is free-form. Edge type is constrained.

---

## Philosophical Foundation: Supports/Contradicts Are Not Primitives

**OLD THINKING (Rejected):**
```
Primitive concepts:
- supports
- contradicts
- requires
```

**NEW THINKING (Correct):**
```
Primitive concepts:
- Node (any clinical concept)
- Edge with weight (direction + strength)

Supports/contradicts are semantic INTERPRETATIONS of weight sign:
- Positive weight = supports/activates
- Negative weight = contradicts/suppresses
- |weight| = magnitude of effect
```

Example:

```
honeycombing → uip (weight: +4.0)
  Interpretation: honeycombing SUPPORTS uip
  
tree_in_bud → uip (weight: -3.0)
  Interpretation: tree_in_bud CONTRADICTS uip
```

Weight is the fundamental primitive. Semantic labels (supports, contradicts) are derived from weight sign.

---

## 2. Node Philosophy

### Primitives

A node is **any clinical concept that can be known or unknown**.

Known nodes carry activation value. Unknown nodes are dormant.

### Taxonomy (Examples, Not Exhaustive)

**Patterns** (activated by imaging)
- ground_glass
- reticulation
- tree_in_bud
- honeycombing
- consolidation

**Observations** (specific characteristics of patterns)
- traction_bronchiectasis
- air_bronchogram
- pleural_effusion
- cavitation
- lymphadenopathy

**Distribution** (spatial properties)
- subpleural
- basal
- bilateral
- upper_lobe
- peripheral
- central

**Syndromes** (mid-level abstractions)
- fibrotic_ild_syndrome
- alveolar_consolidation_syndrome
- small_airway_syndrome
- infectious_bronchiolitis_syndrome

**Diagnostic Directions** (hypotheses being evaluated)
- uip_fibrotic_disease
- nsip
- organizing_pneumonia
- infection_acute
- hypersensitivity_pneumonitis
- tuberculosis_active

**Questions** (requests for information)
- "Видны ли полости распада?"
- "Есть ли субплевральное расположение?"
- "Есть ли air bronchogram?"

**Contexts** (clinical reasoning scopes)
- fibrotic_ild_context
- infectious_context
- small_airway_context
- alveolar_inflammatory_context

**Required Observations** (epistemic gates)
- req_uip_honeycombing (UIP cannot exist without honeycombing present)
- req_nsip_reticulation (NSIP requires reticulation)
- req_tb_cavitation (TB requires cavitation to confirm)

**Safety Goals** (protective nodes)
- do_not_miss_malignancy
- do_not_miss_fibrosis
- do_not_miss_infection

**Clinical Goals** (target nodes for activation)
- confirm_uip
- exclude_hp
- rule_out_infection
- distinguish_op_from_hp

### Key Principle: No Node Is Special

A diagnostic direction node (UIP) has the exact same ontology as a pattern node (ground_glass).

A question node has the same structure as a syndrome node.

Safety goals are nodes like any other.

The graph does not distinguish between them—only the activation propagation mechanics do.

---

## 3. Edge Philosophy

### Primitives

An edge is **a weighted directed relationship** from one node to another.

### Edge Anatomy

```
{
  from: <node_id>,
  to: <node_id>,
  relation: <type>,
  weight: <activation_amplification_factor>,
  conditions: <constraints>,
  metadata: <clinical_rationale>
}
```

### Relation Types

**supports**
- ground_glass → fibrotic_ild_syndrome (weight: 2.5)
- reticulation → uip_fibrotic_disease (weight: 3.5)
- honeycombing → uip_fibrotic_disease (weight: 4.0)

When source node activates, amplifies target node's activation by weight factor.

**activates_context**
- reticulation → fibrotic_ild_context (weight: 1.0)
- tree_in_bud → infectious_context (weight: 1.0)

When source activates, target context becomes active reasoning scope.

**allows_question**
- fibrotic_ild_context → q_honeycombing (weight: 1.0)
- infectious_context → q_cavitation (weight: 1.0)

Specifies which questions are allowable within which contexts.

**requires_observation**
- uip_fibrotic_disease → req_uip_honeycombing (weight: 1.5)
- tuberculosis_active → req_tb_cavitation (weight: 1.5)

Specifies epistemic gates: diagnosis cannot be sufficiently confirmed without this observation being resolved.

**targets_observation**
- q_honeycombing → honeycombing (weight: 1.0)

Question targets specific node to activate.

**tests**
- q_honeycombing → honeycombing (weight: 1.0)

Question is designed to probe this node.

**allows_distribution**
- reticulation → subpleural (weight: 1.0)
- tree_in_bud → upper_lobe (weight: 1.0)

Specifies which spatial distributions are compatible with pattern.

**conflicts_with**
- reticulation → no_reticulation (weight: -5.0)

Negative weight: if one activates, suppresses the other.

### Key Principle: Weight Is Not Probability

Weight is **activation amplification factor**, not confidence or probability.

weight=4.0 means "when source activates, amplify target by factor of 4"

weight=-5.0 means "when source activates, suppress target by factor of 5"

---

## 4. Activation Propagation

### State

Every node has two properties:

- **activation level** ∈ [0, 1] : current strength of belief
- **active** : boolean, true if activation > threshold (typically 0.2)

### Dynamics

**Initial Activation** (from imaging)
```
ground_glass.activation = 0.8
reticulation.activation = 0.6
consolidation.activation = 0.0
honeycombing.activation = 0.0
```

**Propagation Round 1**
```
For each active node A:
  For each outgoing edge A → B:
    B.activation += A.activation × edge.weight × context_gate
```

**Example:**
```
reticulation.activation = 0.6

reticulation → fibrotic_ild_syndrome (weight 3.0)
  fibrotic_ild_syndrome.activation += 0.6 × 3.0 = 1.8
  → clamped to 1.0

reticulation → uip_fibrotic_disease (weight 3.5)
  uip_fibrotic_disease.activation += 0.6 × 3.5 = 2.1
  → clamped to 1.0

reticulation → subpleural (weight 1.0)
  subpleural.activation += 0.6 × 1.0 = 0.6
```

**Propagation Rules**

1. Activation flows in edge direction only
2. Activation is additive (multiple edges can increase same node)
3. Activation is clamped to [0, 1]
4. Propagation continues iteratively until convergence (typically 3-5 rounds)
5. Context gates can suppress propagation (fibrotic_ild_context blocks infectious questions)
6. Negative weights suppress activation (conflicts_with relation)

### Convergence

Activation reaches stable equilibrium when:
- All active nodes have been processed
- No node activation changes by more than ε (typically 0.01) in a round
- Reaching iteration limit (safety)

The equilibrium persists until new clinical information arrives (new imaging, new answer to a question).

Result: **activation landscape** representing current state of clinical hypothesis space.

**Key:** Equilibrium is not finality. New information will reshape the landscape.

---

## 5. Question Generation

### Why Questions Exist

A question is a **request to activate missing information** that will change activation landscape significantly.

### Question Selection Algorithm

No algorithm. Just propagation mechanics.

**Step 1: Identify Candidates**

Find all inactive nodes that are reachable from active nodes via edges.

```
Active nodes: {ground_glass, reticulation, traction_bronchiectasis}

Reachable inactive nodes (via active edges):
- honeycombing (reticulation → req_uip_honeycombing → honeycombing)
- air_trapping (reticulation supports HP, HP requires air_trapping)
- cavitation (tree_in_bud + infectious_context allows cavitation question)
- subpleural_distribution (distribution layer)
- ...
```

**Step 2: Score by Information Gain**

For each inactive candidate node:
```
information_gain = 
  Σ(downstream nodes that would activate if this node activated)
  × (strength of downstream activation)
```

Example:
- Activating honeycombing → direct support to UIP → cascading activation
  - gain: high
- Activating air_trapping → supports HP → minor contribution
  - gain: medium

**Step 3: Apply Context Gates**

Filter candidates by active contexts:
- In fibrotic_ild_context: allow UIP/NSIP questions, exclude infection questions
- In infectious_context: allow TB/OP questions

**Step 4: Select Top**

Sort by information_gain, apply context gates → select highest node

**Step 5: Convert to Question**

The selected node has incoming edge from some question node.

If honeycombing is selected:
- Find edge: q_honeycombing → honeycombing
- Retrieve q_honeycombing.question_ru = "Видна ли сотовая перестройка?"
- Ask it.

### Key Insight

Questions don't exist in a predetermined sequence.

Questions emerge as the natural consequence of "what information would most change the activation landscape?"

---

## 6. Clinical Activation Landscape

### Diagnosis Does NOT Equal Highest Activation

**Critical Principle:**

Diagnosis is NOT the node with the highest activation value.

A diagnostic direction is a **region within the clinical activation landscape**, not a point.

AYRA does not search for a diagnosis.

AYRA identifies activated diagnostic regions and reduces uncertainty by asking for the highest-value missing evidence.

### Multiple Simultaneous Activations

Example equilibrium state:
```
uip_fibrotic_disease:     0.92 ← high activation
nsip:                     0.45 ← competing hypothesis
organizing_pneumonia:     0.22 ← possible but less likely
infection_acute:          0.15 ← low activation
hypersensitivity_pneumonitis: 0.08 ← very low
tuberculosis_active:      0.02 ← minimal
```

**What this means:**
- UIP has strongest support from evidence
- NSIP remains plausible (0.45 is significant, not negligible)
- OP is a minor consideration
- Other diagnoses are low but not zero

**This is NOT:**
- "UIP is the diagnosis"
- "System chose UIP"
- "UIP has won"

**This IS:**
- "UIP is the most strongly activated hypothesis given current evidence"
- "NSIP remains a real uncertainty"
- "Next question should discriminate UIP vs NSIP"

### Uncertainty is Preserved, Not Hidden

If top two diagnoses both activate ≈ 0.6:
```
hypothesis_A:  0.58
hypothesis_B:  0.55
hypothesis_C:  0.42
```

This is **clinical truth**, not a system failure.

The system preserves genuine uncertainty.

The next question is selected to reshape this landscape, preferentially activating or suppressing one region.

### Confidence from Landscape Shape

```
confidence_in_top = 
  (top.activation - second.activation)
  / (top.activation + second.activation)

High gap (0.5+)   → clear regional predominance
Medium gap (0.2-0.5) → competing regions
Low gap (<0.1)    → multiple equiprobable hypotheses
```

Example:
- If UIP=0.92 and NSIP=0.45: gap=0.34 → moderate confidence, ask discriminator
- If UIP=0.60 and NSIP=0.58: gap=0.02 → high uncertainty, need substantial evidence

Confidence is about landscape topology, not absolute values.

### Why Competing Activation Matters

Multiple simultaneously active diagnostic regions mean:
- Evidence supports multiple hypotheses
- Absence of evidence against a hypothesis is not evidence against it
- Next question must be chosen to maximally reshape the landscape
- Clinical reasoning continues until uncertainty is acceptable (not eliminated)

---

## 7. Core Principle: Uncertainty Reduction, Not Diagnosis Selection

### AYRA Never Searches for a Diagnosis

AYRA does not have a goal to "find the diagnosis."

AYRA has a single goal: **reduce uncertainty within the clinical activation space**.

### Mechanism

1. **Initial State:** Activation landscape shows multiple plausible regions
2. **Uncertainty Metric:** Calculate entropy of diagnostic region activations
3. **Next Question:** Select missing evidence node that maximally reduces entropy
4. **New State:** Add evidence, recompute activations, observe landscape reshaping
5. **Repeat:** Until uncertainty is acceptable for clinical decision

### Why This Matters

- AYRA is not trying to prove a diagnosis
- AYRA is trying to narrow the activation space
- Multiple diagnoses remaining active is normal and preserved
- The system is doing its job when uncertainty is reduced, not when one hypothesis wins

### Clinical Implication

A clinician might stop AYRA's questioning at any point and say: "Given the activation landscape, I'm comfortable with the clinical decision even though uncertainty remains."

AYRA respects this. Uncertainty is data, not failure.

---

## 8. Safety Emergence

### Safety as Nodes

Safety goals are not special:
- do_not_miss_malignancy
- do_not_miss_fibrosis
- do_not_miss_infection

These are just nodes in the graph.

### Safety Edges

Safety edges propagate backward from diagnoses:

```
organizing_pneumonia → req_op_consolidation (weight: high)
→ if OP is under consideration, must activate consolidation observation

If consolidation is absent (no_consolidation):
  no_consolidation → ~req_op_consolidation (conflict)
  → OP activation suppressed
```

### Safety is Emergent

No separate safety checker.

Safety emerges naturally from:
- Edges that encode clinical dependencies
- Required observation gates
- Conflict edges that suppress contradictions

If dataset violates safety constraints, graph activation reflects this as anomaly.

---

## 9. Adding New Disease or Pattern (Locked Protocol)

### What You CAN Do

Add new diagnostic direction or pattern:

1. **Create node for diagnosis/pattern**
   ```json
   {
     "id": "aspiration_pneumonia",
     "label_ru": "Аспирационная пневмония",
     "label_en": "Aspiration Pneumonia",
     "type": "diagnostic_direction"
   }
   ```

2. **Add evidence edges from existing evidence nodes to this diagnosis**
   ```json
   {
     "from": "lower_lobe_distribution",
     "to": "aspiration_pneumonia",
     "relation": "evidence",
     "weight": 3.5,
     "metadata": {"clinical_rationale": "Aspiration gravity-dependent"}
   },
   {
     "from": "consolidation",
     "to": "aspiration_pneumonia",
     "relation": "evidence",
     "weight": 3.0
   },
   {
     "from": "history_of_aspiration",
     "to": "aspiration_pneumonia",
     "relation": "evidence",
     "weight": 4.0
   }
   ```

3. **Add contradiction edges to exclude false positives**
   ```json
   {
     "from": "upper_lobe_distribution",
     "to": "aspiration_pneumonia",
     "relation": "evidence",
     "weight": -2.0
   },
   {
     "from": "bilateral_symmetric",
     "to": "aspiration_pneumonia",
     "relation": "conflict",
     "weight": -3.0
   }
   ```

4. **Add context activation (optional)**
   ```json
   {
     "from": "aspiration_pneumonia",
     "to": "aspiration_context",
     "relation": "activation",
     "weight": 1.0
   }
   ```

5. **Add requirement gates (optional)**
   ```json
   {
     "from": "aspiration_pneumonia",
     "to": "req_aspiration_location",
     "relation": "requirement",
     "weight": 1.5
   }
   ```

6. **Add questions that target evidence nodes**
   ```json
   {
     "from": "q_lower_lobe_distribution",
     "to": "lower_lobe_distribution",
     "relation": "question_target",
     "weight": 1.0
   }
   ```

7. **Manual clinical testing**
   - Create 3-5 test scenarios
   - Run scenarios through system
   - Verify activation landscape matches clinical intuition
   - Adjust edge weights until correct

### What You CANNOT Do

❌ **Add Python logic for this diagnosis**
```python
if consolidation and lower_lobe and history_aspiration:
    return "aspiration_pneumonia"  # FORBIDDEN
```

❌ **Add second reasoning engine**
```python
class AspirationEngine:
    def score_aspiration(self):  # FORBIDDEN
```

❌ **Hardcode diagnosis-owned rules**
```python
aspiration_requirements = ["lower_lobe", "consolidation"]  # FORBIDDEN
```

❌ **Add new edge types**
```json
{
  "relation": "aspiration_specific_marker"  # FORBIDDEN — use existing 6 types
}
```

### Why This Works

Graph edges encode clinical knowledge.

Activation propagation = clinical reasoning.

New diagnosis = new node with edges to existing evidence nodes.

No code changes because the engine only does one thing: propagate activation.

### Knowledge Validation

Test: Does activation landscape make clinical sense?

```
Clinical scenario: lower_lobe + consolidation + no_fever
Expected: aspiration_pneumonia should activate significantly
Actual: Does graph produce high aspiration_pneumonia activation?
```

If yes: knowledge correct. Deploy.
If no: adjust edge weights or add missing evidence nodes.

Iterative refinement: Adjust weights until activation matches clinical intuition.

This is empiricism, not specification.

---

## 10. Scaling to Millions of Nodes

### No Scaling Problem

Propagation is:
- **Local:** Only active nodes send activation
- **Sparse:** Most nodes remain inactive
- **Bounded:** Activation ≤ 1.0

Even with 1 million nodes:
- Only ~50 active nodes at any time (clinically plausible)
- Each round: 50 × avg_outgoing_edges = ~500 operations
- Scales linearly with active node count, not total nodes

### Memory

Each node: ~100 bytes (id, activation, metadata)
1M nodes: ~100MB

Edges: ~5-10 per node on average
5M edges: ~1GB

Practical: Single machine handles graph.

### Federated Reasoning

Multiple AYRA instances could reason over different anatomic regions (left/right lung, upper/lower/middle lobes) and synchronize activation at intersections.

Scales to clinical decision-making ecosystem.

---

## 11. Core Principle: No Diagnostic Logic in Code

### AYRA Contains No Diagnostic Logic

AYRA is **not a decision system**.

AYRA is a **propagation system**.

### What AYRA Does NOT Contain

❌ Diagnostic rules
```python
if honeycombing and subpleural and traction:
    return UIP  # FORBIDDEN
```

❌ Scoring algorithms
```python
def score_uip():
    return 0.3 * honeycombing + 0.4 * traction + ...  # FORBIDDEN
```

❌ Decision trees
```
if consolidation:
    if peripheral:
        return OP
    else:
        return pneumonia  # FORBIDDEN
```

❌ Heuristic rankings
```python
candidate_diagnoses = sorted_by_priority(...)  # FORBIDDEN
```

❌ Workflow logic
```python
if diagnosis_probable:
    ask_next_question()  # FORBIDDEN (should emerge from graph)
```

### What AYRA Contains Instead

✅ **Weighted edges between nodes**
```json
{
  "from": "honeycombing",
  "to": "uip_fibrotic_disease",
  "relation": "evidence",
  "weight": 4.0
}
```

✅ **Activation propagation**
```
honeycombing.activation × edge.weight → uip.activation
```

✅ **Network topology**
```
Every clinical relationship is an edge.
Every node has the same interface.
No special categories.
```

### Clinical Reasoning Emerges

Diagnosis emerges from node activation.

Questions emerge from network impact.

Safety emerges from edge topology.

All without a single line of diagnostic logic in code.

---

## 12. AYRA Architecture: Locked Contract

### Immutable Foundation

AYRA architecture is **FIXED as Weighted Clinical Activation Graph.**

No future changes to:
- Node-Edge primitives
- Activation propagation mechanics
- Edge weight semantics

### What Cannot Change

❌ Core assumption: diagnosis = result of Python logic
❌ Second reasoning engine (safety, utility, readability)
❌ Hard-coded clinical rules
❌ Node-type hierarchies
❌ Special diagnostic ownership

### What CAN Change

✅ Add new nodes (new patterns, diseases, observations)
✅ Add new edges between nodes (new relationships)
✅ Adjust edge weights (refine strength of relationships)
✅ Add edges of existing types (evidence, activation, question_target, requirement, safety, conflict)
✅ Add metadata to edges and nodes (clinical rationale, sources)

### Architecture Lock: Six Edge Types Only

1. **evidence** — Clinical evidence connection (positive/negative weight)
2. **activation** — Activates context or region
3. **question_target** — Question resolves observation node
4. **requirement** — Prerequisite/gate for evaluation
5. **safety** — Must-not-miss clinical risk
6. **conflict** — Explicit contradiction

No new edge types without Chief/Doctor approval AND architectural documentation.

### Version Lock

```
AYRA Specification: Version 1.0
Release: 2026-07-05
Status: LOCKED
```

Future enhancements require versioning:
- v1.1: Minor edge weight refinements
- v2.0: New edge types (requires full board review)
- v3.0: Changes to activation propagation mechanics (requires full rearchitecture)

---

## 13. Future Extensions (Non-Disruptive)

### Compatible Future Directions

**Temporal Edges**
```
finding_A --before--> finding_B (weight: 1.0)
Uses existing relation type: evidence (or new type: temporal — requires v2.0)
```

**Modality-Specific Nodes**
```
ground_glass_from_ct (activation: 0.8)
ground_glass_from_xray (activation: 0.3)
New nodes, same propagation mechanics
```

**Bayesian Weight Updates**
```
edge.weight_posterior = update(edge.weight_prior, evidence)
Updates edge weights dynamically; propagation unchanged
```

**Counterfactual Reasoning**
```
Suppress node artificially, observe cascade.
No code changes; pure graph manipulation.
```

**Anomaly Detection**
```
Pattern: if X activates, Y always follows.
Real case: X activates but Y doesn't.
Flag as anomaly without changing propagation.
```

---

## Conclusion

AYRA is not software implementing diagnostic rules.

AYRA is a **weighted network that thinks through activation propagation**.

Two primitives:
1. **Node:** Any clinical concept
2. **Edge:** Typed weighted relationship

One mechanism:
- Activation flows through edges
- Landscape reshapes with each new evidence
- Questions emerge from network topology

One engine:
- ClinicalGraphEngine propagates activation
- No diagnostic logic in code
- No second reasoning system

No algorithms. No rule engines. No decision trees.

Just nodes, edges, and the physics of activation flowing through a clinical graph.

The diagnosis emerges. The questions emerge. The safety emerges.

All from the same substrate: a weighted directed graph where clinical concepts are nodes and their relationships are edges.

This is how the cortex thinks.

This is how AYRA thinks.

---

**Architecture Status:** LOCKED as Weighted Clinical Activation Graph v1.0

**Immutable Until:** Full architectural review and version bump

**Last Updated:** 2026-07-05

