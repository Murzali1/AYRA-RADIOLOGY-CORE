# PHASE 10: AYRA Evidence Collection Model (Rewritten)

**Architecture Paradigm:** Evidence Nodes as Network Activators, Not Diagnosis Properties

**Version:** 2.0 (Evidence Network Perspective)

**Date:** 2026-07-05

---

## Core Principle

**OLD THINKING (Rejected):**
```
Diagnosis owns evidence.
UIP requires: honeycombing, traction, subpleural, basal, bilateral
OP requires: consolidation, peripheral, air_bronchogram
```

**NEW THINKING (Correct):**
```
Evidence nodes are independent citizens of the clinical graph.

Each evidence node connects to MULTIPLE diagnostic directions through weighted edges.

Diagnosis is an ACTIVATED REGION, not an owner of evidence.

AYRA collects evidence by reshaping the activation landscape through network propagation.
```

---

## 1. Everything is Node

AYRA's substrate is homogeneous:

- **honeycombing** is a node
- **UIP** is a node  
- **subpleural_distribution** is a node
- **q_honeycombing** (the question) is a node

No special categories. No node types privileged over others.

All reasoning flows through the same propagation mechanics.

---

## 2. Evidence Network (Not Evidence Profile)

An Evidence Network is **the set of weighted edges connecting evidence nodes to diagnostic direction nodes**.

### Evidence Nodes Are Independent

Evidence nodes do not "belong to" any diagnosis.

Evidence nodes connect OUTWARD to multiple diagnoses through independent edges.

```
honeycombing (node)
  ├─ supports → uip_fibrotic_disease (weight: 4.0)
  ├─ supports → nsip (weight: 2.5)
  ├─ supports → fibrotic_ild_context (weight: 3.0)
  └─ contradicts → organizing_pneumonia (weight: -2.0)
```

Key insight: honeycombing does NOT "belong to" UIP. It supports UIP among others.

### One Evidence Node, Many Directions

```
tree_in_bud (node)
  ├─ supports → tuberculosis_active (weight: 4.0)
  ├─ supports → infection_context (weight: 3.5)
  ├─ supports → bronchiolitis (weight: 3.0)
  └─ contradicts → uip_fibrotic_disease (weight: -3.0)
```

tree_in_bud activates infection pathways AND suppresses fibrotic pathways.

### Associated Findings Propagate Independently

```
cavitation (node)
  ├─ supports → tuberculosis_active (weight: 4.5)
  ├─ supports → abscess_fungal_context (weight: 3.0)
  ├─ supports → required_observation_tb (weight: 1.5)
  └─ contradicts → organizing_pneumonia (weight: -2.5)
```

Cavitation does not "indicate TB" (singular decision).

Cavitation activates TB region, activates other infection regions, suppresses OP.

---

## 3. Evidence Network Example: Three Independent Nodes

### Scenario: Patient with Ground Glass + Traction + Focal Distribution

**Network State Initially:**

```
ground_glass (activation 0.8) → connects to multiple regions
traction_bronchiectasis (activation 0.7) → connects to multiple regions
focal_subpleural (activation 0.6) → connects to multiple regions

Network edges activate:
  uip_fibrotic_disease (0.72)
  nsip (0.45)
  organizing_pneumonia (0.18)
```

**Critical Fact:** UIP is NOT activated because it "requires" honeycombing.

UIP is activated because ground_glass, traction, and subpleural have SUPPORTING EDGES to it.

---

## 4. Evidence Node Independence Principle

No evidence node is defined by which diagnosis it "belongs to."

Instead, each evidence node is connected to the graph through edges that specify:

1. **Support edges** (positive weights)
   - This evidence supports activation of this direction

2. **Contradiction edges** (negative weights)
   - This evidence argues against this direction

3. **Context activation edges**
   - This evidence activates a reasoning context

4. **Required observation edges**
   - This evidence is a prerequisite for evaluating this direction

Example:

```
subpleural_distribution (node)
  ├─ supports → uip_fibrotic_disease (weight: 4.0)      # Major support
  ├─ supports → nsip (weight: 3.0)                      # Moderate support
  ├─ supports → hypersensitivity_pneumonitis (weight: 2.5)  # Minor support
  ├─ contradicts → central_airway_disease (weight: -3.0)  # Contradicts
  └─ requires_observation_for → uip_fibrotic_disease (weight: 1.5)  # Gate
```

subpleural does not "belong to" UIP.

subpleular creates network impact across multiple diagnoses, with different edge weights.

---

## 5. Multi-Direction Support: The Network Lens

### Same Evidence, Different Impact

```
consolidation (node)
  ├─ supports → organizing_pneumonia (weight: 3.5)
  ├─ supports → infection_acute (weight: 3.0)
  ├─ supports → aspiration_pneumonia_future (weight: 2.5)
  ├─ contradicts → typical_uip (weight: -2.0)
  └─ contradicts → pure_ground_glass_hp (weight: -1.5)
```

One node, multiple simultaneous activations.

### Contradicting Evidence

```
marked_air_trapping (node)
  ├─ supports → hypersensitivity_pneumonitis (weight: 4.0)
  ├─ supports → small_airway_disease_context (weight: 3.5)
  ├─ contradicts → uip_fibrotic_disease (weight: -3.5)
  └─ contradicts → typical_fibrotic_ild (weight: -2.5)
```

marked_air_trapping doesn't "belong to" any one diagnosis.

It ACTIVATES HP region and SUPPRESSES fibrotic regions simultaneously.

---

## 6. Evidence Network Visualization

For patient with: ground_glass + traction + honeycombing + subpleural

```
                    uip_fibrotic_disease (0.92)
                    /  /  /  /
    ground_glass (0.8) ──0.8──→
    traction (0.7) ─────0.6──→
    honeycombing (0.95) ───4.0──→
    subpleural (0.9) ─────3.5──→

                    nsip (0.35)
                    /  
    ground_glass ──0.6──→
    traction ─────0.5──→
    subpleural ───2.0──→

                    organizing_pneumonia (0.08)
                    ╱ ╱
    ground_glass ───0.4───→
    honeycombing ─(conflict)-2.0→
```

**Network topology:** Evidence nodes are sources. Diagnostic regions are activated by multiple evidence paths.

**Not hierarchy:** Flat network where activation propagates.

---

## 7. Evidence Gap: Network Perspective

### OLD THINKING (Rejected)
```
"UIP's evidence profile is missing honeycombing"
Gap = missing item from diagnosis's checklist
```

### NEW THINKING (Correct)
```
"honeycombing node exists in network but its activation is UNKNOWN"
Evidence Gap = unknown node with high NETWORK IMPACT POTENTIAL
```

### Evidence Gap Definition

An evidence gap is **an unknown node in the network that, if activated, would significantly reshape the activation landscape across multiple directions**.

**Criteria for high-impact gap:**

1. Node is currently unknown (activation = 0, status = unqueried)
2. Node has multiple outgoing edges to diagnostic directions
3. Activating this node would CHANGE activation of different directions by different amounts
4. The node is clinically testable

### Example: Patient with reticulation + traction, unknown honeycombing

```
Current state:
  uip: 0.68
  nsip: 0.45
  op: 0.15

Unknown node: honeycombing
  If activated:
    uip → would gain 0.95 × 4.0 = 3.8 (clamped 1.0) = +0.32 delta
    nsip → would lose 0.95 × 0.3 (contradiction) = -0.13 delta
    op → would lose 0.95 × 0.5 (contradiction) = -0.10 delta

Network impact: 0.32 + 0.13 + 0.10 = 0.55 (VERY HIGH)
```

This unknown node has HIGH network impact because:
- It supports UIP strongly (+0.32)
- It contradicts NSIP (-0.13)
- It contradicts OP (-0.10)

Resolving this node would dramatically reshape landscape.

---

## 8. Question Selection: Network Impact Algorithm

### Question Selection = Highest Network Impact

**Step 1: Identify All Unknown Nodes**

Find all nodes with:
- activation = 0 (unknown)
- status = unqueried
- at least one outgoing edge to an active direction

**Step 2: Calculate Network Impact for Each**

For each unknown node:
```
network_impact =
  Σ (|edge_weight × current_direction_activation|)
  for all directions connected by edges
```

Example:

```
Unknown node: subpleural_distribution
Edges:
  → uip (weight 3.5, current_activation 0.68) → impact = 3.5 × 0.68 = 2.38
  → nsip (weight 3.0, current_activation 0.45) → impact = 3.0 × 0.45 = 1.35
  → op (weight 1.0, current_activation 0.15) → impact = 1.0 × 0.15 = 0.15
Total network_impact = 2.38 + 1.35 + 0.15 = 3.88 (VERY HIGH)

Unknown node: bilateral
Edges:
  → uip (weight 2.0, current_activation 0.68) → impact = 1.36
  → op (weight 2.0, current_activation 0.15) → impact = 0.30
  → nsip (weight 1.5, current_activation 0.45) → impact = 0.68
Total network_impact = 2.34 (MODERATE)

Unknown node: air_trapping
Edges:
  → hp (weight 3.0, current_activation 0.08) → impact = 0.24
Total network_impact = 0.24 (LOW, because HP is inactive)
```

**Step 3: Select Top Impact Node**

Choose the unknown node with highest network_impact.

**Step 4: Convert to Question**

The node targets a specific evidence entity. Find the question node connected to it.

```
Node: honeycombing (selected as highest impact)
  ← incoming from: q_honeycombing
  question_ru = "Видна ли сотовая перестройка?"

Ask it.
```

---

## 9. Evidence Reshaping Activation Landscape

### Before: Reticulation + Traction (Unknown Honeycombing)

```
uip:              0.68 ◀─── modest support
nsip:             0.45 ◀─── competing hypothesis
op:               0.15 ◀─── low activation
```

Network edges propagate evidence through graph. Multiple edges from pattern nodes to diagnoses.

**Landscape interpretation:**
- UIP has strongest edges
- NSIP competing (has supportive edges but fewer)
- OP low (minimal supporting edges)

### After: Honeycombing Confirmed (activation = 1.0)

```
honeycombing (1.0) ──────4.0───→ uip:  0.95 ◀─── CONFIRMED (high activation)
               │───────-0.3───→ nsip: 0.32 ◀─── SUPPRESSED (contradicts)
               └───────-0.5───→ op:   0.05 ◀─── SUPPRESSED
```

**Landscape interpretation:**
- UIP now dominant (0.95, strong activation from honeycombing)
- NSIP suppressed (0.32, honeycombing contradicts it)
- OP minimal (0.05, honeycombing contradicts it)

**Network mechanic:** One node's activation cascades through its outgoing edges, reshaping the entire landscape.

### Next Unknown: Subpleural Distribution

```
Current landscape:
  uip: 0.95 (confirmed but still needs subpleural gate)
  nsip: 0.32 (declining but not zero)

Unknown node: subpleural_distribution
Network_impact = 3.5 × 0.95 + 3.0 × 0.32 + ... = HIGH

Select it.
```

Answer confirmed (subpleural = 1.0):

```
subpleural (1.0) ────3.5──→ uip: 0.98 ◀─── FURTHER CONFIRMED
             │────3.0──→ nsip: 0.10 ◀─── NEARLY EXCLUDED
```

---

## 10. Key Principles

### Principle 1: No Ownership

Evidence nodes are not owned by diagnoses.

Evidence nodes are independent graph citizens that activate/suppress multiple directions.

### Principle 2: Edges Define Relationships

The relationship between evidence and diagnosis is defined by:
- Edge direction (from evidence to diagnosis)
- Edge weight (strength of relationship)
- Edge type (supports, contradicts, requires, gates)

Not by profile lists or checklist ownership.

### Principle 3: Network Impact, Not Checklist

Evidence is collected by selecting the unknown node with **highest network impact**.

Not by working through a diagnosis's requirement list.

### Principle 4: Simultaneous Multi-Direction Activation

Multiple diagnostic regions activate simultaneously.

This is correct behavior.

Uncertainty is preserved in the activation landscape.

### Principle 5: Graph Remains the Only Engine

No separate Evidence Collection Engine.

ClinicalGraphEngine propagates activation through existing network.

Evidence nodes activate through the same edges as any other node.

### Principle 6: Question Targets Node, Not Direction

Questions do not target "get information for UIP."

Questions target "resolve unknown node honeycombing in network."

That node happens to support UIP (and several other directions).

---

## 11. Evidence Network Examples

### Example 1: Honeycombing Centrality

```
honeycombing (unknown node)
  ├─ supports → uip (4.0)
  ├─ supports → fibrotic_ild_context (3.0)
  ├─ supports → advanced_fibrosis_marker (2.0)
  ├─ contradicts → acute_pneumonia (−3.0)
  ├─ contradicts → organizing_pneumonia (−2.0)
  └─ contradicts → infectious_context (−2.5)

Network impact: Very high (supports multiple, contradicts multiple)
Question priority: HIGH (this unknown reshapes landscape dramatically)
```

### Example 2: Tree-in-Bud Infection Marker

```
tree_in_bud (unknown node)
  ├─ supports → tuberculosis_active (4.0)
  ├─ supports → infection_context (3.5)
  ├─ supports → bronchiolitis_context (3.0)
  ├─ contradicts → typical_uip_pattern (−3.0)
  ├─ contradicts → fibrotic_ild_context (−2.5)
  └─ contradicts → organized_pneumonia (−1.5)

Network impact: Very high (infection marker with multiple edges)
Question priority: HIGH (discriminates infection vs fibrotic pathways)
```

### Example 3: Cavitation — Infection Specificity

```
cavitation (unknown node)
  ├─ supports → tuberculosis_active (4.5)
  ├─ supports → fungal_infection_context (3.5)
  ├─ supports → abscess_context (2.5)
  ├─ requires_observation_for → tuberculosis (1.5)
  └─ contradicts → organizing_pneumonia (−2.5)

Network impact: Very high (high-specificity marker, discriminates TB from others)
Question priority: CRITICAL (cavitation highly discriminative)
```

### Example 4: Basal Distribution — Modulator

```
basal_predominance (unknown node)
  ├─ supports → uip (3.5)
  ├─ supports → nsip (2.5)
  ├─ contradicts → aspiration_pneumonia_typical (−2.0)
  └─ contradicts → acute_bronchiolitis (−1.5)

Network impact: Moderate (supports fibrotic family, less discriminative)
Question priority: MEDIUM (applies to fibrotic hypotheses, less specific)
```

---

## 12. Safety in Evidence Network

### Must-Not-Miss Nodes

Certain evidence nodes have high criticality:

- **cavitation** → infection risk, TB indicator
- **honeycombing** → advanced fibrosis, poor prognosis
- **malignancy_markers** → urgent escalation
- **immunocompromise_markers** → changes entire hypothesis set

These nodes are prioritized in network impact calculation due to:
- High edge weights to critical diagnoses
- Contradict multiple dangerous false negatives

Safety emerges naturally from network topology.

---

## 13. Network Evolution: Adding New Evidence

To add new evidence node to network:

1. Create node (e.g., "new_finding")
2. Define edges to diagnostic directions:
   - new_finding → uip (weight: 2.5)
   - new_finding → nsip (weight: 1.5)
   - new_finding → hp (weight: 3.0)
   - new_finding → op (weight: −1.0) [contradiction]
3. Define context activation edges
4. Done.

No changes to diagnoses.

No "profiles" to update.

Just add the node and its edges.

---

## 14. Alignment With Minimal Ontology Contract

Evidence Collection Model is fully compliant with AYRA Minimal Ontology Contract.

### Evidence Network in Contract Terms

**Minimal Ontology Contract defines:**
- Primitive 1: Node (any clinical concept)
- Primitive 2: Edge (typed weighted relationship)

**Evidence Network realizes this as:**
- Evidence nodes = nodes (honeycombing, tree_in_bud, cavitation, etc.)
- Support relationships = edges with type "evidence" and positive weight
- Contradiction relationships = edges with type "evidence" and negative weight

**Example mapping:**

```
Contract primitive: Edge
  {
    from: "honeycombing",
    to: "uip_fibrotic_disease",
    relation: "evidence",
    weight: 4.0
  }

Evidence Network interpretation:
  honeycombing supports uip_fibrotic_disease through positive weight
```

### Evidence Gap in Contract Terms

**Contract concept:** Unknown node with high network impact

**Evidence Gap definition:**
```
network_impact = 
  Σ(|edge.weight × direction.activation|)
  for all edges from this unknown node
```

**Contract edge semantics:**
- Positive weight edge = evidence would activate target
- Negative weight edge = evidence would suppress target
- |weight| × activation = magnitude of reshaping
- Gap value = sum of all magnitude impacts

---

## 15. Migration Plan

### Phase A: Rewrite Concept Only (✅ DONE)

- ✅ Document evidence network perspective
- ✅ Reject evidence profile ownership model
- ✅ Establish "evidence is node, diagnosis is activated region" principle
- ✅ AYRA_EVIDENCE_COLLECTION_MODEL.md v2.0 (network perspective)
- ✅ AYRA_ACTIVATION_GRAPH_ARCHITECTURE.md (locked Minimal Ontology Contract)

### Phase B: Audit Graph for Alignment

Inspect knowledge/graph/clinical_knowledge_graph.json:

Verify compliance with Minimal Ontology Contract:
- All edges have one of 6 relation types: evidence, activation, question_target, requirement, safety, conflict
- Evidence edges flow from observations to diagnoses
- Weights are numeric (positive/negative)
- No diagnosis-owned lists

Expected: Graph already correct (edges already exist from evidence→diagnosis).

Language audit: Ensure no ownership metaphors in metadata.

Example verification:
```
Is honeycombing an "evidence" edge to uip? YES (type: evidence, weight: +4.0)
Is honeycombing an "evidence" edge to nsip? YES (type: evidence, weight: +2.5)
Is honeycombing an "evidence" edge to op? YES (type: evidence, weight: -2.0)

Is honeycombing a property of any diagnosis node? NO
Is any diagnosis node defined as owner of honeycombing? NO
```

### Phase C: Validate Evidence Network Representation

Audit that every clinical relationship is represented as:

1. **A typed edge** (one of 6 types)
2. **With semantic weight** (positive/negative indicating relationship)
3. **Between independent nodes** (no ownership)

NOT as:
- A property of a diagnosis
- A checklist owned by a direction
- A diagnosis-specific requirement list

Checklist:
- [ ] Every evidence-diagnosis relationship is an "evidence" edge
- [ ] No edges with undefined relation type
- [ ] No "diagnosis_owns_evidence" edges
- [ ] No edges lacking weight
- [ ] Negative weights used only where semantically correct (contradiction/conflict)

### Phase D: Manual Clinical Validation

Three manual test cases validating Evidence Network selection:

1. **UIP Case:** Reticulation + traction + unknown honeycombing
   - System calculates network_impact for honeycombing
   - Impact = |4.0 × 0.87| + |2.5 × 0.62| + |-2.0 × 0.15| ≈ HIGH
   - System selects honeycombing (highest network impact)
   - After confirmation: UIP activates (0.87→0.95), NSIP suppresses (0.62→0.32)
   - Verify: Activation reshaping matches network_impact calculation

2. **TB Case:** Tree-in-bud + upper_lobe + unknown cavitation
   - System calculates network_impact for cavitation
   - Impact = |4.5 × TB_activation| + |3.5 × fungal_activation| + |-2.5 × OP_activation|
   - System selects cavitation (discriminative for TB)
   - After confirmation: TB activates, OP suppresses, fungal remains plausible
   - Verify: Question selection matches Evidence Gap algorithm

3. **OP Case:** Consolidation + peripheral + unknown air_bronchogram
   - System calculates network_impact for air_bronchogram
   - Impact = |3.5 × OP_activation| + |-2.0 × UIP_activation| 
   - System selects air_bronchogram (distinguishes OP from UIP)
   - After confirmation: OP confirmed, UIP suppressed
   - Verify: Network impact predicts activation reshaping

---

## 15. Why This Matters

### Philosophical Correctness

The clinical graph reflects reality:
- Evidence exists independently (a chest CT shows what it shows)
- Diagnoses are hypotheses (they activate and suppress based on evidence)
- Multiple hypotheses coexist in uncertainty
- Questions target evidence gaps, not diagnosis checklists

### Scalability

Adding new diagnoses requires NO changes to existing evidence nodes.

Just add edges.

```
new_diagnosis_X
  ← edges from existing evidence nodes
  (no changes to evidence nodes themselves)
```

### Transparency

Clinical reasoning is visible in graph topology.

No hidden decision rules in code.

No diagnostic ownership of evidence.

All relationships: explicit edges in graph.

---

## Conclusion

AYRA Evidence Collection Model is fundamentally a **network of evidence nodes** that activate and suppress diagnostic directions.

Not profiles owned by diagnoses.

Not checklists worked through sequentially.

**Network topology → Evidence gaps → Question selection → Landscape reshaping.**

One mechanism. One graph. One propagation engine.

---

**Next Step:** Phase B—audit graph to ensure evidence-node perspective (no ownership language, all edges present).

