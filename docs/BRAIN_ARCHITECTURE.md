# AYRA Single Graph Brain Architecture

**Why:** Single Unified Reasoning Engine  
**What:** ClinicalGraphEngine + Clinical Knowledge Graph  
**How:** Observation → Graph Query → Next Question

---

## Why We Chose Single Graph Brain

### Problems with Multiple Reasoning Engines

**Old Architecture (V4 - Abandoned):**
- HypothesisEngineV2 for direction identification
- QuestionPlanner for question selection
- _observation_to_question() hardcoded mapping
- Multiple sources of medical logic
- Contradictory rules in Python code vs. rules in code
- Difficult to debug
- Hard to extend
- Impossible to verify clinical correctness

**Symptoms:**
- Different engines gave conflicting recommendations
- New patterns required changes in 3+ places
- Clinical logic scattered across multiple files
- No clear "source of truth"
- Tests depended on implementation details, not medical knowledge

### Benefits of Single Graph Brain

✅ **Single source of truth:** Clinical Knowledge Graph  
✅ **Explicit clinical reasoning:** Every edge has a weight  
✅ **Transparent:** Can inspect why any question was selected  
✅ **Maintainable:** Add knowledge via JSON, not Python  
✅ **Auditable:** Every diagnostic path traceable to graph edges  
✅ **Extensible:** New patterns don't break existing logic  
✅ **Testable:** Graph queries are deterministic  

---

## Architecture Principles

### Principle 1: Declarative > Imperative

**Old (Imperative):**
```python
if has_consolidation and has_honeycombing:
    if is_lower_lobe:
        suggest_uip()
    else:
        suggest_nsip()
```

**New (Declarative):**
```json
{
  "from": "honeycombing",
  "to": "uip_fibrotic_disease",
  "relation": "supports",
  "weight": 6,
  "clinical_note": "Honeycombing is diagnostic for UIP"
}
```

Graph is the "what", not "how to compute it".

### Principle 2: Knowledge ≠ Reasoning

**Knowledge** (in graph):
- "Honeycombing supports UIP" (weight: 6)
- "Consolidation supports infection" (weight: 4)

**Reasoning** (in engine):
- Score directions by summing edge weights
- Select node with highest value
- Exclude known nodes

Separation of concerns.

### Principle 3: Layers Over Chains

**Old:** Observation → Direction (direct edge)

**New:** 
- Observation → Morphologic Pattern
- Morphologic Pattern → Radiologic Syndrome
- Radiologic Syndrome → Diagnostic Direction

Intermediate layers increase explainability:
- "Why ask about honeycombing?"
- "Because reticulation + traction activated fibrotic_pattern"
- "Which activated fibrosing_ild_syndrome"
- "Which supports UIP diagnosis"

### Principle 4: Weights Over Booleans

**Old:**
```python
supports = [
    'consolidation', 'air_bronchogram', 'pleural_effusion'
]
contradicts = ['no_consolidation']
```

**New:**
```json
{ "from": "consolidation", "to": "infection", "weight": 4 },
{ "from": "air_bronchogram", "to": "infection", "weight": 3 },
{ "from": "pleural_effusion", "to": "infection", "weight": 2 },
{ "from": "no_consolidation", "to": "infection", "weight": -2 }
```

Weights allow nuanced scoring. Consolidation alone (weight 4) differs from consolidation + air bronchogram (weight 4+3=7).

---

## Component Roles

### ClinicalGraphEngine

**Role:** Execute queries on Clinical Knowledge Graph

**Responsibilities:**
1. Load and validate graph
2. Activate nodes based on known observations
3. Score diagnostic directions
4. Rank candidate questions by diagnostic value
5. Return next best question with reasoning

**Does NOT:**
- Store medical knowledge (graph does)
- Modify graph (only reads)
- Contain diagnostic rules
- Hardcode patterns or questions

**Key Methods:**

```python
def choose_next_question(known_observations: set) -> Dict:
    """Select next best question from graph"""
    # 1. Activate nodes (mark known + negations)
    activated = self.activate_nodes(known_observations)
    
    # 2. Score directions (sum edge weights)
    direction_scores = self.score_diagnostic_directions(activated)
    
    # 3. Find unknown testable nodes
    candidates = self.get_unknown_testable_nodes(activated)
    
    # 4. Score each candidate by diagnostic value
    for candidate in candidates:
        value = self.calculate_node_value(candidate, activated, direction_scores)
    
    # 5. Select highest value node's question
    best_question = self.question_for_node(best_node)
    
    # 6. Return with reasoning
    return {
        'question_id': best_question['id'],
        'question_ru': best_question['text'],
        'target_node': best_node,
        'value_score': value,
        'active_directions': list(direction_scores.keys()),
        'reason': self.explain_why(best_node, direction_scores)
    }
```

### Clinical Knowledge Graph

**Role:** Repository of all clinical knowledge

**Structure:**
```json
{
  "nodes": {
    "patterns": [...],
    "characteristics": [...],
    "morphologic_patterns": [...],
    "radiologic_syndromes": [...],
    "questions": [...],
    "diagnostic_directions": [...]
  },
  "edges": [
    { "from": "X", "to": "Y", "relation": "supports|weakens|conflicts|tests|...", "weight": -10..6 }
  ]
}
```

**Node Types:**

| Type | Examples | Weight Range |
|------|----------|--------------|
| pattern | ground_glass | 0 (immutable) |
| characteristic | consolidation, honeycombing | 0 (immutable) |
| morphologic_pattern | alveolar_pattern, fibrotic_pattern | 0 (immutable) |
| radiologic_syndrome | alveolar_inflammatory, fibrosing_ild | 0 (immutable) |
| question | q_consolidation, q_honeycombing | 0 (immutable) |
| diagnostic_direction | uip_fibrotic_disease, nsip | 0 (immutable) |

**Edge Types:**

| Relation | Weight Range | Meaning |
|----------|--------------|---------|
| supports | 1–6 | Node makes direction more likely |
| weakens | -1 to -6 | Node makes direction less likely |
| conflicts_with | -10 | Mutually exclusive (symmetric) |
| tests | 1 | Question targets characteristic |
| depends_on | 1–5 | Node requires prerequisite |
| localizes | 1–4 | Distribution refines pattern |

**Scoring:**
```
direction_score(D) = Σ edge_weight(N→D) for all N in activated_nodes
```

---

## Active Data Flow

### Initialization (start)

```
Doctor text
  ↓ [FreeTextParser]
StructuredFinding
  ↓ [ClinicalCase.from_structured_finding()]
ClinicalCase { global_facts: {'pattern': 'ground_glass', 'associated_findings': ['consolidation']} }
  ↓ [_extract_known_observations()]
known_observations = {'ground_glass', 'consolidation'}
  ↓ [ClinicalGraphEngine.choose_next_question()]
  
  GRAPH QUERY:
  1. activate_nodes({'ground_glass', 'consolidation'})
     → known: {'ground_glass', 'consolidation'}
     → negated: {'no_consolidation'}
  
  2. score_diagnostic_directions()
     → organizing_pneumonia: 3 (from consolidation) + 4 (from air_bronchogram edge) = ...
     → infection_acute: 3 + 4 + ... = ...
     → uip_fibrotic_disease: -1 (no fibrosis markers)
  
  3. get_unknown_testable_nodes()
     → candidates: [honeycombing, reticulation, air_bronchogram, traction_bronchiectasis, ...]
     → exclude: [ground_glass, consolidation, no_consolidation]
  
  4. calculate_node_value() for each candidate
     → honeycombing: 6 (strong UIP support) × 2 (uncertainty) = 12
     → reticulation: 4 (NSIP support) × 1.5 = 6
     → air_bronchogram: 3 (depends_on consolidation) × 1 = 3
  
  5. select best: honeycombing (value 12)
     → returns: q_honeycombing
  
NextQuestion { question_id: 'q_honeycombing', question_ru: '...', target_node: 'honeycombing' }
```

### Dialogue Loop (answer → next)

```
Doctor answer: "no_consolidation"
  ↓ [ClinicalLanguageEngine.understand()]
extracted_facts = {'associated_findings': 'no_consolidation'}
  ↓ [Update ClinicalCase]
case.global_facts['associated_findings'] = 'no_consolidation'
  ↓ [Update known_observations]
known_observations = {'ground_glass', 'no_consolidation'}
  ↓ [ClinicalGraphEngine.choose_next_question()]
  
  GRAPH QUERY:
  1. activate_nodes({'ground_glass', 'no_consolidation'})
     → known: {'ground_glass', 'no_consolidation'}
     → negated: {'consolidation'} (conflict)
  
  2. score_diagnostic_directions()
     → infection_acute: -2 (no_consolidation weakens)
     → organizing_pneumonia: -3 (no_consolidation weakens more)
     → uip_fibrotic_disease: + (slight)
  
  3. get_unknown_testable_nodes()
     → candidates: [reticulation, air_trapping, honeycombing, ...]
  
  4. calculate_node_value() for each
     → reticulation: most discriminative (separates ILD from acute)
  
  5. select: reticulation
     → returns: q_reticulation
  
NextQuestion
```

---

## How to Add New Pattern

### Step 1: Define Pattern Characteristics

```json
{
  "id": "reticulation",
  "type": "pattern",
  "label_ru": "ретикуляция",
  "synonyms_ru": ["reticular pattern"],
  "description": "Fine linear opacities forming a net-like pattern",
  "clinical_weight": 0.8
}
```

Add to `nodes.patterns[]`.

### Step 2: Define Characteristics (+/- pairs)

```json
{
  "id": "traction_bronchiectasis",
  "type": "characteristic",
  "label_ru": "тракционные бронхоэктазы",
  "description": "Bronchial dilation due to surrounding fibrosis",
  "clinical_weight": 0.9
},
{
  "id": "no_traction_bronchiectasis",
  "type": "characteristic",
  "label_ru": "отсутствие тракционных бронхоэктаз",
  "description": "No traction bronchiectasis",
  "clinical_weight": 0.5
}
```

Add to `nodes.characteristics[]`.

### Step 3: Add Morphologic Pattern Nodes

```json
{
  "id": "interstitial_pattern",
  "type": "morphologic_pattern",
  "label_ru": "интерстициальный паттерн",
  "description": "Pattern indicating interstitial involvement",
  "clinical_weight": 0.85
}
```

Add to `nodes.morphologic_patterns[]`.

### Step 4: Add Radiologic Syndrome Nodes

```json
{
  "id": "fibrosing_ild_syndrome",
  "type": "radiologic_syndrome",
  "label_ru": "синдром фиброзирующего интерстициального заболевания",
  "description": "Syndrome representing chronic fibrotic interstitial lung disease",
  "clinical_weight": 0.9
}
```

Add to `nodes.radiologic_syndromes[]`.

### Step 5: Add Observation → Morphologic Pattern Edges

```json
{
  "from": "traction_bronchiectasis",
  "to": "interstitial_pattern",
  "relation": "supports",
  "weight": 4,
  "clinical_note": "Traction is hallmark of interstitial disease"
}
```

Add to `edges[]`.

### Step 6: Add Morphologic Pattern → Syndrome Edges

```json
{
  "from": "interstitial_pattern",
  "to": "fibrosing_ild_syndrome",
  "relation": "supports",
  "weight": 3,
  "clinical_note": "Interstitial pattern corresponds to fibrotic syndrome"
}
```

Add to `edges[]`.

### Step 7: Add Syndrome → Direction Edges

```json
{
  "from": "fibrosing_ild_syndrome",
  "to": "uip_fibrotic_disease",
  "relation": "supports",
  "weight": 5,
  "clinical_note": "Fibrotic syndrome strongly supports UIP"
}
```

Add to `edges[]`.

### Step 8: Add Question Node

```json
{
  "id": "q_traction_bronchiectasis",
  "type": "question",
  "label_ru": "Есть ли тракционные бронхоэктазы?",
  "description": "Question testing for traction bronchiectasis",
  "asking_order_priority": 2
}
```

Add to `nodes.questions[]`.

### Step 9: Add Test Edge

```json
{
  "from": "q_traction_bronchiectasis",
  "to": "traction_bronchiectasis",
  "relation": "tests",
  "weight": 1,
  "clinical_note": "Question directly tests traction bronchiectasis"
}
```

Add to `edges[]`.

### Step 10: Add Conflict Edges

```json
{
  "from": "traction_bronchiectasis",
  "to": "no_traction_bronchiectasis",
  "relation": "conflicts_with",
  "weight": -10,
  "clinical_note": "Mutually exclusive"
}
```

Add to `edges[]` (symmetric).

### Step 11: Validate

```bash
python3 ayra/core/clinical_graph_engine.py
```

Expected output:
```
Graph validation: ✓ PASS
  Nodes: 56 (was 51 + 5 new)
  Edges: 59 (was 49 + new edges)
```

### Step 12: Test Integration

```python
engine = ConversationEngine()
result = engine.start("Ретикуляция и тракционные бронхоэктазы")
print(result['next_question'])  # Should ask discriminative question
```

**Done.** No Python code changes needed.

---

## Forbidden Architecture Patterns

### ❌ Pattern 1: Hybrid Reasoning

```python
# FORBIDDEN
if HypothesisEngineV2.analyze():
    use_hypothesis_engine()
else:
    use_graph_engine()
```

**Why:** Multiple reasoning paths create inconsistency.

**Fix:** Always use ClinicalGraphEngine.

### ❌ Pattern 2: Fallback Engines

```python
# FORBIDDEN
question = graph_engine.choose_next_question()
if not question:
    question = question_planner.get_question()
```

**Why:** Fallback is a hidden reasoning engine.

**Fix:** Graph engine always returns valid question or None (case complete).

### ❌ Pattern 3: Python Medical Rules

```python
# FORBIDDEN
def prioritize_question(q):
    if patient_has_fever():
        return infection_questions
    else:
        return fibrosis_questions
```

**Why:** Medical logic must be in graph, not code.

**Fix:** Add clinical nodes/edges to graph for clinical context.

### ❌ Pattern 4: Hardcoded Mappings

```python
# FORBIDDEN
observation_to_question = {
    'consolidation': 'q_consolidation_v42',
    'honeycombing': 'q_honeycombing_v13',
}
```

**Why:** Mappings should flow from graph queries.

**Fix:** Graph defines question → characteristic edges. Engine queries them.

### ❌ Pattern 5: Direct Diagnosis Prediction

```python
# FORBIDDEN
def predict_diagnosis(case):
    if case.has_honeycombing:
        return 'uip'
    else:
        return 'nsip'
```

**Why:** Diagnosis is direction, not prediction.

**Fix:** Use graph to score directions, return open_directions only.

---

## Testing Single Brain Correctness

### Unit Test: Graph Structure

```bash
python3 ayra/core/clinical_graph_engine.py
```

Validates:
- All nodes exist
- All edges reference valid nodes
- Conflict edges symmetric
- Test edges valid

### Unit Test: Question Selection

```python
engine = ClinicalGraphEngine()

# Known: only ground glass
result = engine.choose_next_question({'ground_glass'})
assert result['source'] == 'clinical_graph_engine'
assert result['question_id'].startswith('q_')
assert 'active_directions' in result
```

### Integration Test: ConversationEngine

```python
engine = ConversationEngine()

# Start case
r1 = engine.start("Матовое стекло в нижней доле")
assert r1['source'] == 'clinical_graph_engine'
assert r1['next_question'] is not None

# Answer
r2 = engine.answer(
    question_id=r1['next_question']['question_id'],
    key='associated_findings',
    value='consolidation'
)
assert r2['source'] == 'clinical_graph_engine'
assert len(r2['known_observations']) > len(r1['known_observations'])
```

### Forbidden: No HypothesisEngineV2

```bash
grep -r "HypothesisEngineV2" ayra/core/*.py
# Should return: no results (or only in tests/comments)

grep -r "QuestionPlanner" ayra/core/*.py
# Should return: no results (or only in tests/comments)
```

---

## Conclusion

Single graph brain is the only reasoning engine for AYRA. All medical knowledge is declarative (in the graph). All reasoning is algorithmic (in the engine). This separation enables transparency, auditability, and extensibility.

To add diagnostic capability: **Extend the graph. Never add code reasoning logic.**

---

Last Updated: 2026-07-05  
Status: ACTIVE  
Authority: Chief Architect
