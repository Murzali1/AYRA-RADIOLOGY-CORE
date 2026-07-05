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

## 9. Graph Evolution

### Adding Knowledge

New pattern (e.g., aspiration):
1. Add node: aspiration_marker
2. Add edges: aspiration_marker → alveolar_syndrome (support)
3. Add edges: lower_lobe_distribution → aspiration (support)
4. Add edges: aspiration → req_aspiration_location (requires)
5. Done.

No algorithm changes. No code changes.

Propagation automatically incorporates new knowledge.

### Knowledge Validation

Is new knowledge correct?

Test: Does activation landscape make clinical sense?

```
Clinical scenario: lower_lobe + consolidation + no_fever
Expected: aspiration should activate
Test: Does graph produce high aspiration activation?
```

If yes: knowledge is consistent with existing graph.
If no: edge weights or relations need adjustment.

### Iterative Refinement

Refine by adjusting edge weights until activation landscapes match clinical intuition.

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

## 11. Future

### Immediate Extensions

**Temporal Edges**
```
finding_A --before--> finding_B (weight: 1.0)
```
Encodes sequential knowledge (e.g., cavitation appears before hemoptysis).

**Modality-Specific Activation**
```
ground_glass.activation_from_ct = 0.8
ground_glass.activation_from_xray = 0.3
```
Same node, different input channels.

**Bayesian Edges** (future)
```
edge.weight_posterior = bayesian_update(edge.weight_prior, evidence)
```

### Philosophical Extensions

**Morphological Consciousness**
What if we ask: what are the minimally sufficient nodes to maintain system identity?

Remove a node that's never activated → system still works.
Remove a node that's always active → system breaks.

Minimal nodes form the **cortex**, others are **elaborations**.

**Counterfactual Reasoning**
Suppress a node artificially (e.g., assume honeycombing absent) and observe cascade.

What diagnoses disappear? What remains?

This is clinical reasoning: "if honeycombing were absent, I would think..."

**Anomaly Detection**
Pattern in graph: if X activates, Y always follows.

Real case: X activates but Y doesn't.

Flag as anomaly. Possible novel disease, possible error in imaging.

---

## Conclusion

AYRA is not software implementing diagnostic rules.

AYRA is a **weighted network that thinks through activation propagation**.

No algorithms. No rule engines. No decision trees.

Just nodes, edges, and the physics of activation flowing through a clinical graph.

The diagnosis emerges. The questions emerge. The safety emerges.

All from the same substrate: a weighted directed graph where clinical concepts are nodes and their relationships are edges.

This is how the cortex thinks.

This is how AYRA thinks.

---

**Next:** Implement this architecture in visualization. Make the activation landscape visible. Let clinicians see the thinking.

