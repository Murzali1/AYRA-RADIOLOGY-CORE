# AYRA Architecture v1.0 — Lock Document

**Date:** 2026-07-06

**Status:** LOCKED — No architectural changes without explicit approval

**Purpose:** Establish immutable architectural contract before expanding knowledge graph

---

## Architecture Definition

AYRA consists of **5 core layers** that form an immutable contract.

This document defines what each layer does, what it owns, and what is forbidden.

---

## Layer 1: Clinical Parser

**Responsibility:** Convert free clinical language into structured Findings.

**Owns:**
- Language extraction
- Keyword recognition
- Segment identification
- Normalization
- Anatomy mapping

**Never:**
- ❌ Diagnoses
- ❌ Reasons clinically
- ❌ Makes decisions
- ❌ Interprets evidence

**Contract:**
```
Input: Russian clinical text
Output: Study containing Finding objects
Each Finding contains: pattern, location, distribution, extent, characteristics
No medical interpretation
```

**Future changes allowed:**
- ✅ Better Russian language handling
- ✅ New pattern keywords
- ✅ New segment/anatomy support
- ✅ Better normalization

---

## Layer 2: Study

**Responsibility:** Orchestrate multiple Findings from one CT study.

**Owns:**
- Finding collection
- Which finding is active
- Completion status
- Routing between findings
- Orchestration state

**Never:**
- ❌ Reasons
- ❌ Diagnoses
- ❌ Selects evidence
- ❌ Computes network activation

**Contract:**
```
Study manages: [Finding1, Finding2, ..., FindingN]
Study knows: which finding is currently active
Study never: makes clinical decisions
Study routes: findings to Graph, answers from physician to Finding
```

**Future changes allowed:**
- ✅ Better orchestration strategies
- ✅ Pause/resume support
- ✅ Multi-study tracking
- ✅ Study comparison

---

## Layer 3: Finding

**Responsibility:** Represent one radiological finding with complete state.

**Owns:**
```
finding_id
pattern                    # What (morphologic characteristic)
laterality                 # Where (side)
lobe                      # Where (level)
segment                   # Where (specific)
distributions             # Where (spatial pattern)
extent                    # How much
characteristics           # Associated features
negations                 # What is NOT present

observed_nodes: Set[str]  # From parser
negative_nodes: Set[str]  # Explicitly absent
unknown_nodes: Set[str]   # Uncertain
missing_evidence: Set[str]# High-value gaps
status                    # Lifecycle state
```

**Never:**
- ❌ Reasons about activation
- ❌ Computes network propagation
- ❌ Decides evidence gaps
- ❌ Selects next question
- ❌ Makes diagnoses

**Contract:**
```
Finding = pure state container
to_active_nodes() converts to graph-compatible format
Finding stores, Graph reasons
```

**Future changes allowed:**
- ✅ Additional state fields
- ✅ Better state tracking
- ✅ Temporal history
- ✅ Comparison metadata

---

## Layer 4: ClinicalGraphEngine

**Responsibility:** THE ONLY reasoning engine in AYRA.

**Owns:**
- Network activation
- Propagation
- Diagnostic direction computation
- Network impact analysis
- Evidence gap identification
- Next question selection
- Decision making

**Never:**
- ❌ Additional reasoning engines created elsewhere
- ❌ Diagnosis rules in Python
- ❌ Hardcoded if-then logic for diseases
- ❌ Checklists or fixed question sequences

**Contract:**
```
Input: Set[str] of active nodes (from one Finding)
Computation: Network propagation with weighted edges
Output: {
  next_evidence_node: str,
  evidence_gap_value: float,
  remaining_gaps: Dict[str, float],
  completion_signal: bool
}

This is the ONLY place where clinical reasoning happens.
```

**What CAN change:**
- ✅ New graph nodes
- ✅ New graph edges
- ✅ New edge weights
- ✅ Updated propagation algorithm
- ✅ Improved network impact computation
- ✅ Better evidence gap ranking

**What CANNOT change:**
- ❌ Add second reasoning engine
- ❌ Add diagnosis rules in Python
- ❌ Hardcode "if honeycombing then UIP"
- ❌ Create rule-based alternates

**Critical:** Graph reasoning is CENTRALIZED in clinical_knowledge_graph.json + ClinicalGraphEngine.

---

## Layer 5: Report Builder

**Responsibility:** Consume completed Findings and produce structured report.

**Owns:**
- Finding aggregation
- Report formatting
- Medical language generation
- Section organization
- Evidence presentation

**Never:**
- ❌ Reasons about diagnosis
- ❌ Makes independent clinical decisions
- ❌ Creates diagnostic logic
- ❌ Interprets evidence

**Contract:**
```
Input: Study with completed Findings
Processing: Read finding states, format findings into report sections
Output: Structured clinical report text
Never adds new clinical interpretation beyond completed findings
```

**Future changes allowed:**
- ✅ Better report formatting
- ✅ New report sections
- ✅ Per-finding reports
- ✅ Temporal reports
- ✅ Multi-finding comparison reports

---

## One Source of Truth

### Clinical knowledge exists ONLY in:

**`clinical_knowledge_graph.json`**

This file contains:
- All diagnostic nodes
- All observations
- All relationships
- All weights
- All propagation rules

### Everything else executes it:

- Parser extracts nodes
- Finding stores nodes
- ClinicalGraphEngine propagates through graph
- Report Builder presents findings

No clinical knowledge lives in:
- ❌ Python code
- ❌ Rule files
- ❌ Hardcoded conditions
- ❌ Question sequences
- ❌ Decision trees

**Rule:** If clinical knowledge is not in `clinical_knowledge_graph.json`, it does not exist in AYRA.

---

## Allowed Future Changes

### Graph Expansion (Always OK)

✅ Add new diagnostic nodes  
✅ Add new observation nodes  
✅ Add new edges between nodes  
✅ Adjust edge weights  
✅ Add new diseases  
✅ Expand existing diseases  
✅ New relationships between diseases  

### Parser Improvements (Always OK)

✅ Better Russian language support  
✅ New anatomy keywords  
✅ New segment formats  
✅ Improved normalization  
✅ New characteristic patterns  
✅ Better negation handling  

### Study & Finding Enhancements (Always OK)

✅ New status states  
✅ New metadata fields  
✅ Better orchestration  
✅ Pause/resume support  
✅ Temporal tracking  
✅ Finding comparison  

### Report Improvements (Always OK)

✅ New report sections  
✅ Better formatting  
✅ Per-finding reports  
✅ Multi-finding analysis  
✅ Comparative reports  
✅ Temporal reports  

### Infrastructure (Always OK)

✅ UI improvements  
✅ Performance optimization  
✅ Testing frameworks  
✅ Logging  
✅ Monitoring  
✅ Deployment changes  

---

## Forbidden Without Architecture Review

### Second Reasoning Engine

❌ "Let me add a second engine for a different disease"  
❌ "Let me create a rule-based reasoner alongside the graph"  
❌ "Let me add diagnosis rules in Python"  

**Why:** Splits authority. Leads to inconsistency. Defeats the graph design.

### Diagnosis Rules in Python

❌ `if "honeycombing" in nodes and "traction" in nodes: diagnosis = "UIP"`  
❌ `if pattern == "ground_glass": ask about consolidation`  
❌ `checklist = [q1, q2, q3] if disease == X`  

**Why:** Hardcodes knowledge. Can't be updated without code changes. Not discoverable in graph.

### New Architecture Layers

❌ "Let me add a scoring layer"  
❌ "Let me add a validation layer"  
❌ "Let me add a rules engine"  

**Why:** Increases complexity. Splits responsibility. Defeats clean separation.

### New Edge Types

❌ "Let me add a 'rule' edge type"  
❌ "Let me add a 'diagnostic' edge type"  

**Why:** Edge types define reasoning semantics. Changing them changes how engine works.

### Hardcoded Checklists

❌ "For ILD, always ask these 5 questions"  
❌ `fixed_questions = {disease: [q1, q2, q3]}`  

**Why:** Defeats evidence-guided approach. Questions should emerge from network, not checklist.

---

## Definition of AYRA

### What AYRA IS

**A graph-driven clinical evidence acquisition system that guides the radiologist toward the most informative next observation.**

Specifically:
- Takes radiologist observations
- Builds weighted evidence network
- Identifies diagnostic directions
- Computes network impact for unknown observations
- Asks about highest-impact unknowns
- Updates based on answers
- Repeats until sufficient evidence

### What AYRA is NOT

**AYRA is NOT a chatbot**
- No conversational AI
- No natural language generation for reasoning
- No LLM-based diagnosis

**AYRA is NOT an LLM wrapper**
- No "ask ChatGPT for diagnosis"
- No external AI making decisions
- No API to external reasoning

**AYRA is NOT a report generator**
- Report generation is layer 5 (output)
- Not the core mission
- Just consumes findings and formats

---

## Expansion Protocol

### Adding a New Disease

**Allowed:**
1. Add nodes to `clinical_knowledge_graph.json`
2. Add edges between nodes
3. Set edge weights
4. Manual validation with clinician
5. No Python code changes to reasoning

**Example: Adding Pulmonary Edema**

```
In clinical_knowledge_graph.json:
- Add node: "pulmonary_edema"
- Add node: "kerley_b_lines"
- Add node: "septal_thickening"
- Add edges: 
  - pulmonary_edema → kerley_b_lines (strong evidence, weight 0.9)
  - pulmonary_edema → septal_thickening (moderate evidence, weight 0.7)
- Add edges to differentials (what excludes this? what supports?)
- Validate with radiologist
- Deploy graph update

No Python changes needed.
```

### Success Criterion

New disease is ready when:

✅ Nodes defined in graph  
✅ Edges defined in graph  
✅ Weights set based on clinical evidence  
✅ Radiologist validated  
✅ Zero Python code changes  
✅ Zero new architecture  
✅ Zero new reasoning engines  

---

## Violation Prevention

### How We Prevent Hardcoding

When tempted to write:
```python
if pattern == "honeycombing":
    next_question = "Is there traction?"
```

Instead:
- Add edge in graph: `honeycombing → traction_bronchiectasis`
- Set weight based on clinical support
- Engine computes question from graph

### How We Prevent Rule Engines

When tempted to write:
```python
class DiseaseRuleEngine:
    def diagnose(self, nodes):
        if X in nodes and Y in nodes:
            return "disease_Z"
```

Instead:
- Add nodes/edges to graph
- ClinicalGraphEngine propagates
- Activation emerges from network

### How We Prevent Checklists

When tempted to write:
```python
disease_questions = {
    "UIP": ["Has traction?", "Has honeycombing?", ...],
    "ILD": ["Is it diffuse?", ...],
}
```

Instead:
- Graph edges define relationships
- Engine computes question from evidence gaps
- No fixed sequences

---

## Governance

### Architectural Changes Require

✅ Documented rationale  
✅ Chief/Doctor approval  
✅ Impact analysis  
✅ Updated CLAUDE.md  
✅ New architecture document  
✅ Test coverage for new layer  
✅ Validation with stakeholders  

### Graph Changes Do NOT Require Architecture Review

✅ New nodes — graph expansion  
✅ New edges — relationship discovery  
✅ Weight adjustments — evidence refinement  
✅ Parser improvements — language coverage  
✅ Report improvements — presentation  
✅ UI improvements — user experience  

These are operational improvements, not architectural changes.

---

## Design Rationale

### Why This Architecture

**Separation of concerns:**
- Parser extracts
- Study orchestrates
- Finding stores
- Engine reasons
- Report presents

Each layer has one job. Clear boundaries. Easy to test. Easy to extend.

**Centralized reasoning:**
- Clinical knowledge in ONE place: graph
- One reasoning engine: ClinicalGraphEngine
- No redundant logic
- No inconsistency

**Evidence-driven:**
- Questions emerge from network
- Not from checklists
- Not from rules
- Not from hardcode
- From graph propagation

**Extensible:**
- New disease = new nodes/edges
- No code changes
- No new layers
- Just expand knowledge

---

## Maintenance

### This Document Is Living

When the architecture changes:

1. Update this document
2. Include rationale
3. Document new layer purpose
4. Update "Forbidden" section
5. Update "Allowed" section

### This Document Is Authoritative

When in doubt about architecture:

1. Check this document
2. If not mentioned, architecture review required
3. If mentioned as "always OK", proceed
4. If mentioned as "forbidden", stop and escalate

---

## Summary

### AYRA v1.0 Architecture

| Layer | Owns | Never |
|-------|------|-------|
| Parser | Language extraction | Reasoning |
| Study | Multiple findings | Clinical decisions |
| Finding | Finding state | Propagation |
| Engine | Clinical reasoning | Anything else |
| Report | Formatting findings | Diagnosis |

### One Truth

Clinical knowledge → `clinical_knowledge_graph.json` → Everything else executes it

### Expansion Formula

New disease = New nodes + New edges + Validation

No Python code changes needed.

---

## What This Lock Prevents

### Scenario 1: Temptation to Add Rules

"For UIP we should always ask about traction"

❌ Don't hardcode in Python  
✅ Add edge in graph: UIP → traction (weight 0.8)  
✅ Engine asks naturally

### Scenario 2: Temptation to Add Diagnosis Engine

"Let me add rule-based diagnosis alongside the graph"

❌ Don't create second engine  
✅ Add nodes/edges to graph  
✅ One engine reasons about everything

### Scenario 3: Temptation to Add Layer

"Let me add a scoring layer above the graph"

❌ Don't add new layer  
✅ Adjust weights in graph  
✅ One engine computes scores

### Scenario 4: Temptation to Skip Graph

"Let me just hardcode this disease logic"

❌ Don't hardcode  
✅ Add to graph  
✅ Maintain single source of truth

---

## Final Statement

AYRA Architecture v1.0 is defined by:

1. **Five layers with clear responsibility**
2. **One source of truth (clinical_knowledge_graph.json)**
3. **One reasoning engine (ClinicalGraphEngine)**
4. **Evidence-driven question selection**
5. **Graph-based expansion (no code changes for new diseases)**

This architecture is LOCKED.

Future work expands the knowledge graph.

Future work does NOT redesign the architecture.

---

# AYRA Architecture v1.0 is LOCKED.

