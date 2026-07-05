# Clinical Knowledge Graph System

## Overview

The Clinical Knowledge Graph represents medical reasoning as a scalable, maintainable knowledge network rather than hardcoded rules or matrices.

**Key Shift:**
- **From:** Diagnostic direction matrices, hardcoded rules
- **To:** Graph-based reasoning with nodes, weighted edges, and graph algorithms

## Architecture

**Version 2.2:** Multi-layer clinical reasoning with complete visual metadata for UI, scaling, and goal-directed question selection via Required Observation Layer.

### Components

1. **clinical_knowledge_graph.json** — Knowledge base (V2.2)
   - 61 nodes with complete visual metadata:
     - 1 pattern (ground_glass)
     - 18 characteristics (+/- pairs)
     - 5 morphologic patterns (intermediate layer)
     - 5 radiologic syndromes (intermediate layer)
     - 10 required observations (goal-directed layer - NEW V2.2)
     - 9 questions
     - 5 diagnostic directions
     - 8 locations
   - 80 edges with animation and visualization config
   - Core relation types: supports, tests, conflicts_with, depends_on
   - **NEW (V2.1):** Visual colors, icons, layers, importance scores, audit status
   - **NEW (V2.2):** Required Observation Layer (requires_observation, targets_observation, satisfied_by, negated_by)
   - Intermediate layers enable observation → pattern → syndrome → diagnosis reasoning
   - Required Observation Layer enables goal-directed question selection
   - Ready for visualization UI
   - Ready for scaling to multiple patterns

2. **question_bank.json** — Question definitions
   - 9 questions for ground glass pattern
   - Multilingual (Russian/English)
   - Options, priorities, diagnostic value

3. **clinical_graph_engine.py** — Query engine with multi-layer activation
   - `load_graph()` — Load knowledge base (auto-detects all node types)
   - `activate_nodes(known_observations)` — Mark known findings and their negations
   - `score_diagnostic_directions()` — Score diagnoses via observation → intermediate → direction paths
   - `get_unknown_testable_nodes()` — Find candidates for next question
   - `calculate_node_value()` — Evaluate diagnostic utility of each candidate
   - `choose_next_question()` — Select optimal next question
   - `explain_question_choice()` — Clinical reasoning for selection

### Node Types

| Type | Examples | Purpose |
|------|----------|---------|
| pattern | ground_glass | Root finding category |
| characteristic | consolidation, honeycombing, no_consolidation | Observable features (±) |
| **morphologic_pattern** | **alveolar_pattern, interstitial_pattern, fibrotic_pattern** | **Observation abstraction layer** |
| **radiologic_syndrome** | **alveolar_inflammatory_syndrome, fibrosing_ild_syndrome** | **Syndrome classification layer** |
| location | bilateral, lower_lobe, subpleural | Anatomical descriptors |
| question | q_consolidation, q_honeycombing | Radiologist prompts |
| diagnostic_direction | uip_fibrotic_disease, infection_acute | Open diagnostic pathways |

### Edge Relations

| Relation | Weight Range | Meaning |
|----------|--------------|---------|
| supports | 1–6 | Finding favors diagnosis |
| weakens | -1 to -6 | Finding disfavors diagnosis |
| excludes | -10 | Finding rules out diagnosis |
| tests | 1 | Question targets characteristic |
| conflicts_with | -10 | Mutually exclusive nodes |
| depends_on | 1–5 | Node requires prerequisite |
| localizes | 1–4 | Distribution refines pattern |
| suggests_next | 2–5 | Diagnostic chain hint |

## Workflow

### 1. Initialization
```python
engine = ClinicalGraphEngine()  # Loads graph + question bank
```

### 2. Clinical Reasoning Path (V2.0)
```
Observation (ground_glass, consolidation)
    ↓ [activates]
Morphologic Pattern (alveolar_pattern, interstitial_pattern, fibrotic_pattern)
    ↓ [activates]
Radiologic Syndrome (alveolar_inflammatory_syndrome, fibrosing_ild_syndrome)
    ↓ [scores]
Diagnostic Direction (organizing_pneumonia, uip_fibrotic_disease, infection_acute)
```

### 3. Question Selection
```python
known_observations = {'ground_glass', 'consolidation', 'reticulation'}
question = engine.choose_next_question(known_observations)

# Execution path:
# 1. Activate intermediate layers (morphologic patterns, syndromes)
# 2. Score diagnostic directions via all active nodes
# 3. Select question that best discriminates between active diagnoses

# Returns:
# {
#   'question_id': 'q_honeycombing',
#   'question_ru': 'Видна ли сотовая перестройка?',
#   'target_node': 'honeycombing',
#   'value_score': 95.3,
#   'active_directions': ['uip_fibrotic_disease', 'nsip'],
#   'reason': 'Discriminates between uip_fibrotic_disease, nsip'
# }
```

### 4. Answer Processing
Physician answers YES/NO → Update known_observations → Loop

## Self-Test Results (V2.0)

```
Graph validation: ✓ PASS
  Nodes: 51 (+10 intermediate), Edges: 49

[TEST 1] known = {'ground_glass'}
  ✓ Intermediate layer activation: ground_glass → {alveolar_pattern, interstitial_pattern}
  ✓ Direction scores: {organizing_pneumonia: 3.0, infection_acute: 3.0, nsip: 3.0, uip: 3.0}
  ✓ Selected: Видна ли сотовая перестройка (honeycombing)?

[TEST 2] known = {'ground_glass', 'consolidation'}
  ✓ Correctly avoided re-asking consolidation
  ✓ Negated: {'no_consolidation'}
  ✓ Consolidation → alveolar_pattern → alveolar_inflammatory_syndrome

[TEST 3] known = {'ground_glass', 'reticulation', 'traction_bronchiectasis'}
  ✓ Reticulation → interstitial_pattern → fibrosing_ild_syndrome
  ✓ Traction bronchiectasis → fibrotic_pattern (weight 4)
  ✓ Selects: honeycombing (UIP diagnostic chain)

[TEST 4] known = {'ground_glass', 'air_trapping'}
  ✓ Air trapping → small_airway_pattern → small_airway_disease_syndrome
  ✓ Direction scores: {HP: 5.0 (highest), others: 3.0}
  ✓ Correctly prioritizes HP diagnostic path

[TEST 5] known = {'ground_glass', 'tree_in_bud'}
  ✓ Tree-in-bud → bronchiolar_pattern → infectious_bronchiolitis_syndrome
  ✓ Direction scores: {infection_acute: 7.0 (highest)}
  ✓ Infection direction activated via intermediate layer
```

## Key Features

### 1. No Redundant Questions
- Automatically prevents re-asking already-known characteristics
- Negates conflicting nodes (e.g., knowing "consolidation" = "no_consolidation" is negated)

### 2. Adaptive Chains
- Suggests next questions based on current findings
- Example: consolidation → ask air_bronchogram → ask tree_in_bud
- No hardcoded sequences; graph edges guide the flow

### 3. Multi-Criteria Value Scoring
- Clinical weight of the node itself
- Edge weight (how strongly finding impacts active directions)
- Direction uncertainty (more ambiguous = more discriminative value)
- Combination: `value = clinical_weight * direction_uncertainty + edge_impact`

### 4. Conflict Handling
- Symmetric conflict edges (bidirectional)
- Automatic negation of opposite characteristics
- Prevents logical contradictions

### 5. Direction Scoring
```
direction_score = Σ(edge_weight) for all edges FROM known nodes TO direction
```
- Positive weight = supports direction
- Negative weight = weakens direction
- Score range: -30 to +30

### 6. Complete Visual Metadata (V2.1)
- **Every node has:** label_ru, label_en, importance (1-10), clinical_group, layer (0-5), visual_color, visual_icon, audit_status
- **Every edge has:** visual_strength, visual_color, animation_type (flow/pulse/fade/none), audit_status
- **Enables:** UI visualization, clinical audit trails, scaling support
- **Example colors:** blue=observation, purple=morphology, green=syndrome, orange=direction, cyan=question

### 7. Required Observation Layer for Goal-Directed Selection (V2.2)
- **10 required observation nodes:** One per active diagnostic direction
- **Purpose:** Transform question selection from "what haven't we asked" to "what do we need to evaluate this direction"
- **Architecture:** diagnostic_direction → required_observation → target_observation
- **Enables:** Clinical goal-directed workflow (evaluate prerequisites for each direction)
- **Clinical Priority:** Each required_observation has 1-10 priority score
- **Examples:** 
  - UIP requires honeycombing (priority 10)
  - HP requires air trapping (priority 9)
  - OP requires consolidation (priority 8)

## Scaling Properties

| Metric | Current (V2.0) | Scalable To |
|--------|---------|------------|
| Nodes (total) | 51 | 300–800 |
| Morphologic patterns | 5 | 10–20 |
| Radiologic syndromes | 5 | 10–20 |
| Characteristics | 18 | 40–80 |
| Questions | 9 | 40–100 |
| Diagnostic directions | 5 | 15–30 |
| Edges | 49 | 2000–10000 |
| Patterns | 1 (ground_glass) | 10–30 |

**Scaling Model:**
- Multi-layer architecture (observation → pattern → syndrome → direction) reduces direct edge density
- Intermediate layers provide semantic compression
- O(n) edge growth remains linear as patterns scale
- New patterns add only ~10-20 edges per new observation node

## Integration with AYRA V4

### Current State
- HypothesisEngineV2 uses hardcoded diagnostic_directions.py
- Limited to frequency-based observation selection

### Future State
```python
# Replace HypothesisEngineV2 with clinical graph
engine = ClinicalGraphEngine()

# Question selection becomes:
question = engine.choose_next_question(known_facts)

# Diagnostic analysis becomes:
direction_scores = engine.score_diagnostic_directions(activated_nodes)
```

### Benefits
1. **Maintainability:** Add/modify knowledge via JSON, not Python code changes
2. **Transparency:** Graph edges are explicit clinical reasoning
3. **Auditability:** Every question selection is explainable
4. **Extensibility:** Add new patterns without code changes

## Limitations (Current)

1. **No probabilities:** Graph weights are discrete, not probabilistic
2. **No temporal reasoning:** Doesn't model disease progression
3. **No patient history:** Doesn't integrate prior exams
4. **No image AI:** Doesn't connect to computer vision features
5. **No feedback loop:** Doesn't learn from discrepancies

These are addressable in future iterations.

## File Locations

- `/knowledge/graph/clinical_knowledge_graph.json` — Knowledge base
- `/knowledge/graph/clinical_knowledge_graph.schema.md` — Schema documentation
- `/knowledge/graph/question_bank.json` — Question definitions
- `/knowledge/graph/relation_types.md` — Edge relation reference
- `/ayra/core/clinical_graph_engine.py` — Query engine

## Testing

```bash
python3 -m ayra.core.clinical_graph_engine
```

Runs 5 self-tests validating:
1. Redundancy prevention
2. Conflict handling
3. Diagnostic chaining
4. Direction activation
5. Question selection
