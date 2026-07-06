# Clinical Knowledge Expansion Protocol

**Version:** 1.0.0  
**Date:** 2026-07-06  
**Status:** LOCKED  
**Purpose:** Safe, systematic expansion of clinical_knowledge_graph.json

---

## Executive Summary

This protocol defines the **only approved way** to add medical knowledge to AYRA's clinical knowledge graph. It ensures:

- ✅ New knowledge integrates cleanly with existing graph
- ✅ ClinicalGraphEngine can reason about new knowledge
- ✅ No architecture redesign required
- ✅ Full clinical safety validation
- ✅ Graph remains internally consistent
- ✅ No semantic pollution or duplication
- ✅ All changes are testable and reversible

**Golden Rule:** Knowledge is added to the graph, NOT to Python code.

---

## Part 1: Node Types and Definitions

### Node Categories

The clinical knowledge graph contains four types of nodes:

#### 1. Finding Nodes (Observable)
**Purpose:** Radiological features visible on CT scan

**Characteristics:**
- Morphologic (pattern, distribution, extent)
- Anatomic (location, laterality, segment)
- Characteristic features (associated findings)

**Examples:**
```
ground_glass          # Pattern
reticulation          # Pattern
honeycombing          # Pattern
tree_in_bud           # Pattern
consolidation         # Pattern
cavitation            # Pattern
traction_bronchiectasis  # Characteristic
upper_lobe            # Location
subpleural            # Location
peribronchovascular   # Distribution
```

**Constraint:** Finding nodes describe WHAT IS VISIBLE. No interpretation. No diagnosis.

#### 2. Diagnosis Nodes (Interpretive)
**Purpose:** Clinical conclusions reached from findings

**Characteristics:**
- Disease entity
- Syndrome name
- Pattern classification
- Risk category

**Examples:**
```
UIP                   # Disease pattern
organizing_pneumonia  # Disease
tuberculosis_active   # Disease
hypersensitivity_pneumonitis  # Disease
ground_glass_opacity  # Pattern classification (can be diagnosis)
```

**Constraint:** Diagnosis nodes represent clinical interpretations derived from findings via evidence edges.

#### 2a. Safety-Critical Diagnosis Nodes
**Purpose:** Diagnoses with serious consequences if missed

**Characteristics:**
- High patient risk if missed
- Requires explicit safety validation
- MUST have safety edges defined

**Examples:**
```
tuberculosis_active   # Airborne transmission risk
malignancy            # Life-threatening
pulmonary_embolism    # Acute mortality risk
pneumothorax          # Acute emergency
```

**Constraint:** Safety-critical diagnoses MUST have explicit safety edges to findings that exclude/contraindicate the diagnosis.

#### 3. Requirement Nodes (Conditional)
**Purpose:** Prerequisites that enable certain diagnoses

**Characteristics:**
- Distribution pattern requirement
- Severity requirement
- Timing requirement

**Examples:**
```
bilateral_requirement     # Disease must be bilateral
diffuse_requirement       # Must involve both lungs
acute_onset_requirement   # Recent symptom onset
```

**Constraint:** Requirements are constraints on diagnosis validity, not findings themselves.

#### 4. Characteristic Nodes (Auxiliary)
**Purpose:** Features that modify or refine interpretations

**Characteristics:**
- Associated features
- Temporal aspects
- Severity modifiers

**Examples:**
```
upper_lobe_predominance   # Location modifier
acute_presentation        # Temporal modifier
progressive_course        # Course modifier
```

**Constraint:** Characteristics provide context but don't standalone diagnose.

---

## Part 2: Edge Types and Rules

### Allowed Edge Relations

Only these relation types are permitted:

#### 1. `supports` — Evidence Relation
**Meaning:** Finding supports/suggests this diagnosis

**Direction:** Finding → Diagnosis

**Weight:** 0.0 to 1.0 (confidence strength)
- 0.9-1.0: Strong evidence
- 0.7-0.8: Moderate evidence
- 0.5-0.6: Weak/suggestive evidence
- < 0.5: Rare in this diagnosis

**Examples:**
```
ground_glass → organizing_pneumonia (weight: 0.85)
cavitation → tuberculosis_active (weight: 0.90)
tree_in_bud → hypersensitivity_pneumonitis (weight: 0.80)
```

**Clinical Meaning:** "This finding increases likelihood of this diagnosis"

**Validation:**
- Evidence edge MUST go from finding to diagnosis
- Never diagnosis to diagnosis
- Never finding to finding
- Weight based on clinical frequency/reliability

#### 2. `requires` — Mandatory Finding Relation
**Meaning:** This diagnosis requires this finding to be valid

**Direction:** Diagnosis → Finding

**Weight:** Always 1.0 (binary: must have or diagnosis invalid)

**Examples:**
```
UIP → honeycombing (weight: 1.0)
UIP → traction_bronchiectasis (weight: 1.0)
tuberculosis_active → cavitation (weight: 1.0)
```

**Clinical Meaning:** "Cannot diagnose this without this finding present"

**Validation:**
- Requires edges are binary (weight = 1.0)
- Only diagnosis → finding direction
- Usually 2-3 per diagnosis maximum
- Defines minimal diagnostic criteria

#### 3. `conflicts` — Mutual Exclusion Relation
**Meaning:** These findings/diagnoses contradict each other

**Direction:** Node → Node (either direction)

**Weight:** Always 1.0 (binary: they conflict or don't)

**Examples:**
```
pneumothorax → consolidation (weight: 1.0)
ground_glass → cavitation (weight: 1.0) [in same location]
acute_presentation → chronic_fibrosis (weight: 1.0)
```

**Clinical Meaning:** "Cannot have both of these simultaneously"

**Validation:**
- Conflicts are binary (weight = 1.0)
- Use sparingly (only real incompatibilities)
- Document reason in clinical_note

#### 4. `differentiates` — Discrimination Relation
**Meaning:** This finding helps distinguish between diagnoses

**Direction:** Finding → Diagnosis A, Finding → Diagnosis B (comparative)

**Weight:** 0.0 to 1.0 (discrimination strength)
- 0.9-1.0: Highly specific for this diagnosis
- 0.7-0.8: Moderately specific
- 0.5-0.6: Weakly specific

**Examples:**
```
cavitation → tuberculosis_active (weight: 0.95) [differentiates from OP]
tree_in_bud → hypersensitivity_pneumonitis (weight: 0.85) [vs. drug allergy]
honeycombing → UIP (weight: 0.90) [vs. NSIP]
```

**Clinical Meaning:** "This finding more likely points to this diagnosis than alternatives"

**Validation:**
- Same edge weight used in `supports` relation (don't duplicate)
- Differentiates edges are optional (clarification, not required)

#### 5. `safety` — Safety-Critical Relation
**Meaning:** This finding EXCLUDES or CONTRADICTS this diagnosis

**Direction:** Finding → Diagnosis (with negation)

**Weight:** Always 1.0 (binary: finding rules out diagnosis)

**Examples:**
```
pneumothorax → tuberculosis_active (safety edge: weight 1.0)
  [Small pneumothorax doesn't mean no TB, but if pneumothorax exists...]
normal_hilum → lymphoma (safety edge: weight 1.0)
  [If hilum normal, lymphoma much less likely]
```

**Clinical Meaning:** "This finding makes diagnosis less likely or invalid"

**Validation:**
- Safety edges are binary (weight = 1.0)
- Required for safety-critical diagnoses
- Document contraindication clearly
- Used to prevent false positives

---

## Part 3: Node Addition Protocol

### Step 1: Finding Node Addition

**When to add:** New radiological finding type not covered by existing nodes

**Process:**

1. **Define the finding** (what is it? how do radiologists describe it?)
   - Pattern name (if morphologic)
   - Location (if anatomic)
   - Characteristics (if associated)

2. **Check semantic uniqueness**
   - Does this finding already exist under different name?
   - Is this just a modifier/characteristic of existing finding?
   - If exists: USE EXISTING NODE, don't duplicate

3. **Add to appropriate node category**
   ```json
   {
     "patterns": [
       "ground_glass",
       "new_finding_name"
     ]
   }
   ```

4. **Document in node metadata**
   - Name: Standard radiological term
   - Category: patterns | locations | characteristics
   - Definition: Clinical definition
   - Note: When/how this appears

5. **No edges required yet**
   - Edges added in diagnosis addition step
   - Finding node stands alone initially

### Step 2: Diagnosis Node Addition

**When to add:** New disease/diagnosis not covered by existing nodes

**Process:**

1. **Define the diagnosis**
   - Disease entity
   - Clinical definition
   - ICD code (optional)
   - Typical patient population

2. **Identify mandatory findings** (requires edges)
   - What findings MUST be present?
   - Usually 2-3 findings minimum
   - Document clinical criteria

3. **Identify supporting findings** (supports edges)
   - What findings suggest this?
   - Gather clinical literature
   - Assign weights based on:
     - Sensitivity in this disease
     - Specificity for this disease
     - Frequency in patient population

4. **Identify conflicting findings** (conflicts edges)
   - What findings contradict this diagnosis?
   - When can they coexist? (document exception)

5. **For safety-critical diagnoses, identify safety edges**
   - What findings make this diagnosis LESS likely?
   - What findings rule it out?
   - Assign safety edges

6. **Add diagnosis node**
   ```json
   {
     "diagnoses": [
       "tuberculosis_active"
     ]
   }
   ```

7. **Add all edges**
   - Requires edges (findings that must be present)
   - Supports edges (findings that suggest this)
   - Conflicts edges (findings that contradict)
   - Safety edges (if safety-critical)

### Step 3: Complete Edge Matrix

For each new diagnosis, create complete edge set:

```
NEW DIAGNOSIS: tuberculosis_active

REQUIRES (mandatory findings):
  - finding_X → tuberculosis_active (weight: 1.0)
  - finding_Y → tuberculosis_active (weight: 1.0)

SUPPORTS (evidence edges):
  - finding_A → tuberculosis_active (weight: 0.85)
  - finding_B → tuberculosis_active (weight: 0.70)
  - finding_C → tuberculosis_active (weight: 0.65)

CONFLICTS (mutual exclusions):
  - finding_M ←→ tuberculosis_active (weight: 1.0) [rare coexistence]

SAFETY (diagnosis exclusion):
  - finding_S → tuberculosis_active (safety edge: weight 1.0)
    [This finding makes TB very unlikely]
```

---

## Part 4: Edge Weight Selection

### Weight Assignment Framework

#### For `supports` edges (finding → diagnosis):

**Weight = Sensitivity × Specificity Heuristic**

```
High confidence (0.85-1.0):
  - Finding is highly specific to this diagnosis
  - OR strongly associated with diagnosis
  - Examples: cavitation for TB, honeycombing for UIP

Moderate confidence (0.70-0.84):
  - Finding moderately associated with diagnosis
  - Common but not specific
  - Examples: ground glass for OP, tree-in-bud for HP

Low-moderate confidence (0.55-0.69):
  - Finding suggests diagnosis but low specificity
  - Could be many diagnoses
  - Examples: bilateral distribution for ILD

Low confidence (0.40-0.54):
  - Finding rarely seen with this diagnosis
  - Should be unusual edge
  - Avoid: prefer NO edge over very low weight

No edge (0.0):
  - Finding never seen with diagnosis
  - No clinical association
```

#### For `differentiates` edges (finding → diagnosis in comparison):

**Weight = Specificity relative to alternatives**

```
High specificity (0.85-1.0):
  - Finding points strongly to this diagnosis over others
  - Example: cavitation strongly suggests TB over pneumonia

Moderate specificity (0.70-0.84):
  - Finding moderately specific to this diagnosis
  - Example: upper lobe predominance for TB

Low specificity (0.50-0.69):
  - Finding provides weak discrimination
  - Example: chronic presentation (many ILDs present chronically)
```

#### For `requires` edges (diagnosis → finding):

**Weight: Always 1.0 (binary)**

Use only for truly mandatory findings without which diagnosis is impossible.

```
Binary decision:
  Weight = 1.0: Finding MUST be present (diagnostic criterion)
  No edge: Finding MAY be present but not required
```

---

## Part 5: Clinical Safety Validation

### Pre-Addition Safety Checklist

Before adding any new diagnosis node, verify:

#### ✅ Evidence-Based
- [ ] At least 2 mandatory findings defined
- [ ] At least 3 supporting findings defined
- [ ] Weights based on clinical literature, not opinion
- [ ] Sources documented in clinical_note

#### ✅ Safety-Critical Validation (if applicable)
- [ ] Safety-critical diagnosis? (high mortality, infection, etc.)
- [ ] Safety edges defined for all contraindications
- [ ] False positive rate considered
- [ ] Clinical consequences of missing diagnosis documented

#### ✅ Non-Contradictory
- [ ] No conflicting requires edges
- [ ] No impossible combinations
- [ ] Clinical logic is sound

#### ✅ Semantically Unique
- [ ] Not duplicate of existing diagnosis
- [ ] Clear from existing diagnoses
- [ ] No synonyms in graph already

#### ✅ Testable
- [ ] Can ClinicalGraphEngine load new nodes?
- [ ] Can graph propagation compute with new edges?
- [ ] Does question selection still work?

---

## Part 6: Testing Graph Changes

### Required Tests Before Deployment

#### 1. JSON Validity
```python
import json
with open("clinical_knowledge_graph.json") as f:
    graph = json.load(f)  # Must not raise
assert isinstance(graph, dict)
assert "nodes" in graph
assert "edges" in graph
```

#### 2. Edge Type Validation
```python
allowed_relations = {
    "supports", "requires", "conflicts", 
    "differentiates", "safety"
}

for edge in graph["edges"]:
    assert edge.get("relation") in allowed_relations
```

#### 3. Node Reference Validation
```python
all_nodes = set()
for category, nodes in graph["nodes"].items():
    for node in nodes:
        all_nodes.add(node)

for edge in graph["edges"]:
    assert edge["from"] in all_nodes, f"Unknown node: {edge['from']}"
    assert edge["to"] in all_nodes, f"Unknown node: {edge['to']}"
```

#### 4. Edge Direction Validation
```python
# supports edge: finding → diagnosis
# requires edge: diagnosis → finding (weight = 1.0)
# conflicts edge: any → any (weight = 1.0)
# differentiates edge: finding → diagnosis
# safety edge: finding → diagnosis (weight = 1.0)
```

#### 5. ClinicalGraphEngine Compatibility
```python
from ayra.core.clinical_graph_engine import ClinicalGraphEngine

engine = ClinicalGraphEngine(graph_path="...")
# Must not raise
assert engine is not None
```

#### 6. Question Selection Still Works
```python
# Test that engine can select next questions
# with new nodes active

test_nodes = {new_finding_node, another_finding}
result = engine.select_next_question(test_nodes)
assert "next_evidence_node" in result
```

#### 7. No Semantic Duplication
```python
# Check for nodes with same meaning under different names
# Common mistakes:
#   - "tuberculosis" and "TB"
#   - "pneumonia" and "bacterial_pneumonia"
#   - "upper_lobe" and "apical_lobe"

# Use clinical judgment or fuzzy matching
```

---

## Part 7: Preventing Graph Pollution

### Rules to Prevent Graph Degradation

#### ❌ DON'T: Add Diagnosis Rules in Python
**Wrong:**
```python
if "cavitation" in nodes:
    diagnosis = "tuberculosis"
```

**Right:**
```
# In graph:
cavitation → tuberculosis_active (weight: 0.90)
# Engine computes diagnosis from graph propagation
```

#### ❌ DON'T: Create Duplicate Nodes
**Before adding node:**
```python
new_node = "TB"
existing = "tuberculosis_active"
# These are the same! Use existing node.
```

#### ❌ DON'T: Use Vague Weights
**Wrong:**
```json
{"from": "finding", "to": "diagnosis", "weight": 0.5}
```
Without justification. Why 0.5? Is that sensitivity? Specificity?

**Right:**
```json
{
  "from": "finding", 
  "to": "diagnosis", 
  "weight": 0.75,
  "clinical_note": "Sensitivity ~75% in this population, specificity ~65%"
}
```

#### ❌ DON'T: Create Self-Loops
**Wrong:**
```json
{"from": "node_X", "to": "node_X"}
```

**Right:**
```python
if from_node == to_node:
    raise ValueError("Self-loops not allowed")
```

#### ❌ DON'T: Forget Safety Edges
For tuberculosis (safety-critical):

**Before deployment, ensure:**
```
tuberculosis_active requires: cavitation, upper_lobe, ...
tuberculosis_active supported by: ...
tuberculosis_active conflicts with: acute_pneumonia
tuberculosis_active safety edges to: ...
```

Without safety edges, false positives are possible.

#### ❌ DON'T: Use Conflicting Requires Edges
**Wrong:**
```json
[
  {"from": "diagnosis", "to": "finding_A", "relation": "requires", "weight": 1.0},
  {"from": "diagnosis", "to": "finding_B", "relation": "requires", "weight": 1.0},
  {"from": "finding_A", "to": "finding_B", "relation": "conflicts", "weight": 1.0}
]
```
These findings conflict but both are required!

**Right:**
Choose findings that can coexist, or reconsider requires edges.

---

## Part 8: Graph Consistency Rules

### Invariants That Must Hold

#### Invariant 1: Edge References Valid Nodes
```
∀ edge ∈ graph.edges:
  edge.from ∈ all_nodes AND edge.to ∈ all_nodes
```

#### Invariant 2: Only Allowed Relations
```
∀ edge ∈ graph.edges:
  edge.relation ∈ {"supports", "requires", "conflicts", "differentiates", "safety"}
```

#### Invariant 3: Weight Constraints
```
∀ edge ∈ graph.edges:
  0.0 ≤ edge.weight ≤ 1.0
  
∀ edge ∈ {requires, conflicts, safety}:
  edge.weight == 1.0 (binary edges)
```

#### Invariant 4: No Self-Loops
```
∀ edge ∈ graph.edges:
  edge.from ≠ edge.to
```

#### Invariant 5: Requires Findings Must Be Valid
```
∀ diagnosis with requires edge:
  requires findings don't conflict with each other
```

#### Invariant 6: JSON Valid
```
∀ graph:
  json.loads(json.dumps(graph)) succeeds
```

---

## Part 9: Review Checklist

### Before Committing Graph Changes

**Medical Accuracy:**
- [ ] Findings match radiological standard terminology
- [ ] Diagnoses match clinical definitions
- [ ] Edge weights based on clinical evidence
- [ ] No made-up associations

**Safety-Critical:**
- [ ] All safety-critical diagnoses have safety edges
- [ ] No high-mortality diagnoses without safety validation
- [ ] False negative rate considered
- [ ] False positive rate addressed

**Architecture Integrity:**
- [ ] No changes to ClinicalGraphEngine
- [ ] No Python diagnosis rules added
- [ ] No hardcoded checklist sequences
- [ ] Graph remains only source of knowledge

**Technical Quality:**
- [ ] All tests pass
- [ ] JSON valid
- [ ] No self-loops
- [ ] No duplicate nodes
- [ ] No duplicate edges
- [ ] Node references valid
- [ ] Weight constraints satisfied

**Documentation:**
- [ ] clinical_note provided for each edge
- [ ] Source/evidence documented
- [ ] Weight justification explained
- [ ] Safety considerations noted

---

## Part 10: Rollback Procedure

### If Issues Found After Deployment

**Step 1: Identify Issue**
```bash
# Check for errors
python -c "
import json
with open('clinical_knowledge_graph.json') as f:
    graph = json.load(f)
print('Valid:', len(graph['edges']), 'edges')
"
```

**Step 2: Revert to Backup**
```bash
# Graph changes are committed to git
git log --oneline knowledge/graph/clinical_knowledge_graph.json

# Revert to previous version
git checkout <previous-commit> -- knowledge/graph/clinical_knowledge_graph.json
```

**Step 3: Root Cause Analysis**
```markdown
What went wrong?
- Invalid edge weight?
- Duplicate node?
- Missing required edge?
- Self-loop created?

Fix in isolation, test thoroughly, re-add.
```

**Step 4: Re-add Carefully**
- Fix identified issue
- Add only to development branch
- Run full test suite
- Code review
- Deploy after approval

---

## Summary: The Protocol In One Diagram

```
START: New Knowledge Needed
  ↓
Is it a finding?
  YES → Define finding node → Check uniqueness → Add to nodes
  NO ↓
Is it a diagnosis?
  YES → Step 1: Identify findings (requires)
        Step 2: Identify supporting findings (supports)
        Step 3: Identify conflicting findings (conflicts)
        Step 4: If safety-critical, identify safety edges
        Step 5: Add diagnosis node
        Step 6: Add all edges
  NO → (Other node type - follow similar process)
  ↓
TESTING
  - JSON valid? ✅
  - Edges valid? ✅
  - No self-loops? ✅
  - ClinicalGraphEngine works? ✅
  - Questions still selectable? ✅
  - No duplicates? ✅
  ↓
REVIEW CHECKLIST
  - Medical accuracy? ✅
  - Safety validated? ✅
  - Architecture intact? ✅
  ↓
COMMIT & DEPLOY
  (with backup)
```

---

## Allowed Changes

### ✅ Always Allowed (No Approval Needed)

- Add new finding node to graph
- Add new diagnosis node to graph
- Add evidence edge (supports)
- Add requirement edge (requires)
- Add safety edge for safety-critical diagnosis
- Adjust edge weight (0.1-0.2 range)
- Add conflict edge for truly incompatible findings

### ❌ Forbidden (Always Requires Architectural Review)

- Modify ClinicalGraphEngine code
- Add diagnosis rules in Python
- Create new edge type
- Modify existing nodes (except adding edges)
- Change graph structure
- Add new architecture layers

---

## References

- AYRA Architecture v1.0 Lock (docs/architecture/AYRA_ARCHITECTURE_LOCK_v1.md)
- Clinical Knowledge Graph specification
- ClinicalGraphEngine propagation algorithm
- Test suite: tests/test_clinical_knowledge_expansion_protocol.py

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-07-06 | Initial protocol |

---

## Questions & Clarifications

**Q: Can I add a finding and diagnosis in one commit?**
A: Yes, as long as all edges are complete and tested.

**Q: What if I'm not sure about the weight?**
A: Use conservative estimate (lower weight), document uncertainty, plan to refine with clinical validation.

**Q: What if a finding contradicts a requires edge?**
A: Rethink the requires edge. Maybe it's not truly required. Or conflict edge is too strong.

**Q: Can I change existing edge weights?**
A: Yes, 0.1-0.2 adjustments for refinement. Larger changes need clinical justification.

**Q: Who approves new graph changes?**
A: Chief/Doctor reviews for clinical accuracy. Must pass all tests.

**Q: How often can I expand the graph?**
A: As often as needed, one change at a time, with full testing and review for each.

---

**This protocol is locked. Deviations require explicit architectural approval.**
