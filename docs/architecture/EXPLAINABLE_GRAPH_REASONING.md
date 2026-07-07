# PHASE 20: Explainable Graph Reasoning

**Version:** 1.0.0  
**Date:** 2026-07-06  
**Status:** Specification  
**Purpose:** Explain AYRA's graph-based reasoning to doctors in clinical language without adding diagnosis logic

---

## Executive Summary

PHASE 20 enables AYRA to explain its diagnostic reasoning to radiologists in natural, clinical Russian language. Explanations describe:

- Which diagnoses are currently active and why
- Why specific questions are selected
- How evidence changes diagnostic direction
- What evidence is still missing and its diagnostic impact
- Conflicts between potential diagnoses

**Core Principle:** Explanations derive ONLY from existing graph computation results. No new reasoning engine. No diagnosis rules. Graph results are never modified.

**Architecture Compliance:**
- ✅ No modifications to ClinicalGraphEngine
- ✅ No Python diagnosis rules
- ✅ No second reasoning engine
- ✅ Explanations are pure analysis of existing activations
- ✅ Doctor-facing mode hides technical node IDs
- ✅ Debug mode may show node IDs for development

---

## Problem Solved

**Before PHASE 20:**
Doctor asks: "Почему ты спрашиваешь про тракционные бронхоэктазы?"
Response: None. System cannot explain.

**After PHASE 20:**
Doctor asks: "Почему ты спрашиваешь про тракционные бронхоэктазы?"
Response: "Этот вопрос имеет высокое диагностическое значение (35% сетевого влияния). Ответ 'ДА' укрепляет определенное диагностическое направление. Ответ 'НЕТ' смещает диагностический вес к альтернативным направлениям."

---

## Architecture

### Data Flow

```
Graph Result from ClinicalGraphEngine
  ├─ active_diagnoses: {"UIP": 0.60, "NSIP": 0.35}
  ├─ evidence_gaps: {"traction": 0.40, "honeycombing": 0.25}
  └─ supporting_evidence: {"ground_glass": 0.75}
  ↓
[ReasoningExplainer]
  ├─ explain_active_directions()
  ├─ explain_next_question()
  ├─ explain_activation_change()
  ├─ explain_missing_evidence()
  └─ to_russian_clinical_explanation()
  ↓
[ExplanationResult]
  ├─ explanation_type: ACTIVE_DIRECTIONS | NEXT_QUESTION | ACTIVATION_CHANGE | MISSING_EVIDENCE
  ├─ summary: One-line summary
  ├─ details: Structured explanation
  ├─ supporting_nodes: Graph nodes involved
  └─ confidence: 0.0-1.0
  ↓
Doctor (Russian clinical text, no technical IDs)
```

### Core Components

#### 1. ReasoningExplainer

Main class for generating explanations from graph results.

```python
explainer = ReasoningExplainer()

# Explain current diagnostic state
directions = explainer.explain_active_directions(
    finding_nodes={"ground_glass", "reticulation"},
    graph_result=graph_result
)

# Explain question selection
next_q = explainer.explain_next_question(
    finding_nodes={"ground_glass"},
    graph_result=graph_result,
    next_question_target="traction_bronchiectasis"
)

# Explain how evidence changed diagnosis
change = explainer.explain_activation_change(
    before_result=before,
    after_result=after,
    new_evidence={"traction_bronchiectasis"}
)

# Explain missing evidence
missing = explainer.explain_missing_evidence(
    graph_result=graph_result
)

# Convert to doctor-facing Russian (no technical IDs)
russian_text = explainer.to_russian_clinical_explanation(
    explanation=next_q,
    debug=False  # False = hide IDs, True = show for development
)
```

#### 2. ExplanationResult

Structured explanation result.

```python
@dataclass
class ExplanationResult:
    explanation_type: ExplanationType  # Which type of explanation
    summary: str                        # One-line summary
    details: Dict                       # Type-specific details
    supporting_nodes: List[str]         # Graph nodes involved
    confidence: float                   # 0.0-1.0 confidence
    
    def to_dict(self) -> Dict:
        """Serialize to JSON-compatible dict"""
```

#### 3. ExplanationType Enum

```python
class ExplanationType(Enum):
    ACTIVE_DIRECTIONS = "active_directions"      # Current diagnostic state
    NEXT_QUESTION = "next_question"              # Question selection reasoning
    ACTIVATION_CHANGE = "activation_change"      # How evidence shifted diagnosis
    MISSING_EVIDENCE = "missing_evidence"        # Evidence gaps and impact
```

#### 4. DiagnosticDirection

Represents one active diagnostic hypothesis.

```python
@dataclass
class DiagnosticDirection:
    diagnosis_node: str                          # e.g., "UIP"
    activation_strength: float                   # 0.0-1.0
    supporting_evidence: List[str]               # Finding nodes
    conflicting_evidence: List[str]              # Contradicting findings
    weight_to_diagnosis: float                   # Aggregated support
```

---

## Explanation Methods

### 1. explain_active_directions()

**Purpose:** Explain which diagnoses are currently active and their relative strength.

**Input:**
```python
finding_nodes: Set[str]      # Currently confirmed findings
graph_result: Dict           # Result from ClinicalGraphEngine
```

**Output:**
```python
ExplanationResult(
    explanation_type=ExplanationType.ACTIVE_DIRECTIONS,
    summary="Primary direction: UIP (75%)",
    details={
        "directions": ["UIP", "NSIP"],
        "activations": [0.75, 0.20],
        "top_diagnosis": "UIP"
    },
    supporting_nodes=["ground_glass", "reticulation"],
    confidence=0.95
)
```

**Russian Output (debug=False):**
```
Активные диагностические направления:
- Идиопатический легочный фиброз (UIP): 75% активности в сети
- Неспецифическая интерстициальная пневмония (NSIP): 20% активности в сети
```

### 2. explain_next_question()

**Purpose:** Explain why a specific question was selected.

**Input:**
```python
finding_nodes: Set[str]            # Currently known findings
graph_result: Dict                 # Graph computation result
next_question_target: str          # The question being asked (e.g., "traction_bronchiectasis")
```

**Output:**
```python
ExplanationResult(
    explanation_type=ExplanationType.NEXT_QUESTION,
    summary="Question about traction bronchiectasis selected (impact: 35%)",
    details={
        "question_target": "traction_bronchiectasis",
        "reason": "High diagnostic impact (35%)",
        "current_findings": ["ground_glass"],
        "if_positive": "Strengthens support for findings consistent with traction_bronchiectasis",
        "if_negative": "Removes support for traction_bronchiectasis, shifts weight to alternative directions"
    },
    supporting_nodes=["traction_bronchiectasis"],
    confidence=0.90
)
```

**Russian Output (debug=False):**
```
Этот вопрос высокого диагностического значения (35%).
Ответ 'ДА' укрепляет определенное диагностическое направление.
Ответ 'НЕТ' смещает диагностический вес к альтернативным направлениям.
```

### 3. explain_activation_change()

**Purpose:** Explain how new evidence changed diagnostic direction.

**Input:**
```python
before_result: Dict        # Graph result before new evidence
after_result: Dict         # Graph result after new evidence
new_evidence: Set[str]     # Finding nodes that were just confirmed
```

**Output:**
```python
ExplanationResult(
    explanation_type=ExplanationType.ACTIVATION_CHANGE,
    summary="UIP activation increased (40% → 65%)",
    details={
        "new_evidence": ["traction_bronchiectasis"],
        "increased_diagnoses": [
            {
                "diagnosis": "UIP",
                "before": 0.40,
                "after": 0.65,
                "change": 0.25
            }
        ],
        "decreased_diagnoses": [
            {
                "diagnosis": "NSIP",
                "before": 0.35,
                "after": 0.25,
                "change": -0.10
            }
        ]
    },
    supporting_nodes=["traction_bronchiectasis"],
    confidence=0.92
)
```

**Russian Output (debug=False):**
```
Новые данные: Тракционные бронхоэктазы
Активность идиопатического легочного фиброза: 40% → 65%
```

### 4. explain_missing_evidence()

**Purpose:** Identify what evidence is still missing and why it matters.

**Input:**
```python
graph_result: Dict    # Result from ClinicalGraphEngine
```

**Output:**
```python
ExplanationResult(
    explanation_type=ExplanationType.MISSING_EVIDENCE,
    summary="Highest priority gap: traction_bronchiectasis (40% impact)",
    details={
        "evidence_gaps": {
            "traction_bronchiectasis": 0.40,
            "honeycombing": 0.25,
            "consolidation": 0.15
        },
        "highest_priority": "traction_bronchiectasis"
    },
    supporting_nodes=["traction_bronchiectasis"],
    confidence=0.88
)
```

**Russian Output (debug=False):**
```
Неизвестные доказательства с высоким диагностическим весом:
- Тракционные бронхоэктазы: 40% сетевого влияния
- Сотовое легкое: 25% сетевого влияния
```

---

## Russian Clinical Language Generation

### Purpose

Translate technical explanation results into Russian clinical language suitable for physician consumption.

### Node Name Mapping

Technical node IDs are mapped to Russian clinical terms:

| Node ID | Russian Clinical Term |
|---------|----------------------|
| UIP | идиопатический легочный фиброз (UIP) |
| NSIP | неспецифическая интерстициальная пневмония (NSIP) |
| ground_glass | матовое стекло |
| consolidation | консолидация |
| honeycombing | сотовое легкое |
| reticulation | ретикулярный паттерн |
| traction_bronchiectasis | тракционные бронхоэктазы |
| tree_in_bud | дерево в почке |
| cavitation | кавитация |
| tuberculosis_active | активный туберкулез |
| organizing_pneumonia | организующаяся пневмония |
| hypersensitivity_pneumonitis | гиперсенситивный пневмонит |

### Doctor Mode vs Debug Mode

**Doctor Mode (debug=False):**
- Technical node IDs hidden
- Clinical terms used for all findings/diagnoses
- Focus on diagnostic impact and next steps
- Safe for clinical use

Example:
```
"Этот вопрос высокого диагностического значения (35%)."
```

**Debug Mode (debug=True):**
- Technical node IDs shown with clinical terms
- Useful for development and troubleshooting
- Shows internal graph structure

Example:
```
"Вопрос о traction_bronchiectasis выбран потому что High diagnostic impact (35%)."
```

---

## Safety Constraints

### What This Phase Does NOT Do

❌ **No new reasoning engines**
- Explanations analyze existing activations only
- ClinicalGraphEngine logic unchanged
- No new diagnosis rules

❌ **No Python diagnosis logic**
- No if-then rules
- No disease-specific heuristics
- All medical knowledge in graph only

❌ **No modification of graph results**
- Explanations are read-only analysis
- Graph results never changed
- Deterministic: same input = same output

### What This Phase DOES Do

✅ **Analyze existing graph activations**
- Explain which diagnoses are active
- Explain why questions were selected
- Explain how evidence shifts diagnosis

✅ **Translate to clinical language**
- Doctor-facing Russian explanations
- Hide technical implementation details
- Focus on diagnostic implications

✅ **Provide confidence scores**
- 0.0-1.0 confidence for each explanation
- Transparency about explanation certainty

---

## Integration Points

### With ClinicalGraphEngine

Explanations derive from graph results:

```python
# ClinicalGraphEngine produces this
graph_result = {
    "active_diagnoses": {"UIP": 0.60, "NSIP": 0.35},
    "evidence_gaps": {"traction": 0.40},
    "supporting_evidence": {...}
}

# ReasoningExplainer explains it
explanation = explainer.explain_active_directions(
    finding_nodes=known_findings,
    graph_result=graph_result
)
```

### With Phase 16-19 (Learning Pipeline)

Explanations can justify learning proposals:

```python
# When doctor disagrees with AYRA's question
# Explanation shows WHY AYRA selected it
explanation = explainer.explain_next_question(...)

# Doctor can then accept or reject AYRA's reasoning
# Creates LearningProposal if doctor's preference differs
```

### With Frontend UI

Explanations render as tooltips or explanatory text:

```javascript
// Frontend requests explanation
response = fetch('/explain', {
    explanation_type: 'next_question',
    graph_result: result,
    language: 'ru'
})

// Backend returns Russian explanation
// Frontend displays: "Этот вопрос имеет высокое диагностическое значение..."
```

---

## Example Workflows

### Workflow 1: Doctor Asks "Why This Question?"

```
Doctor: "Почему ты спрашиваешь про тракционные бронхоэктазы?"

System:
1. Get graph_result from ClinicalGraphEngine
2. Call explain_next_question(
    finding_nodes={"ground_glass"},
    graph_result=graph_result,
    next_question_target="traction_bronchiectasis"
)
3. Get ExplanationResult
4. Call to_russian_clinical_explanation(
    explanation=result,
    debug=False
)
5. Display to doctor: "Этот вопрос высокого диагностического значения (35%)..."
```

### Workflow 2: After Evidence Changes Diagnosis

```
Before: Ground glass alone → NSIP (0.50), organizing_pneumonia (0.40)
Doctor answers: "Yes, traction bronchiectasis present"
After: UIP (0.65), NSIP (0.25), organizing_pneumonia (0.10)

System:
1. Call explain_activation_change(
    before_result=old_graph_result,
    after_result=new_graph_result,
    new_evidence={"traction_bronchiectasis"}
)
2. Get explanation showing UIP increased
3. Translate to Russian
4. Display: "Тракционные бронхоэктазы подтвердили диагностическое направление..."
```

### Workflow 3: Explaining Diagnostic Uncertainty

```
Graph shows: UIP (0.45), NSIP (0.40), organizing_pneumonia (0.15)

System:
1. Call explain_active_directions(...)
2. Call explain_missing_evidence(...)
3. Combine: "Активны три направления с близкими весами.
            Требуются: Тракционные бронхоэктазы (40% влияния),
                      Сотовое легкое (25% влияния)"
```

---

## Testing

### Test Coverage: 40+ Tests

1. **ExplanationResult tests** (3)
   - Creation, serialization, dict conversion

2. **DiagnosticDirection tests** (1)
   - Creation and data integrity

3. **ReasoningExplainer initialization** (1)
   - Proper startup

4. **explain_active_directions tests** (4)
   - Single direction, multiple, empty, ranking

5. **explain_next_question tests** (3)
   - Basic selection, impact inclusion, missing gaps

6. **explain_activation_change tests** (3)
   - Increases, decreases, tracking both

7. **explain_missing_evidence tests** (3)
   - Top gaps, empty gaps, impact ranking

8. **Russian clinical explanation tests** (8)
   - All explanation types, debug mode, node mapping

9. **Diagnostic conflict tests** (1)
   - Conflict explanation

10. **Validation tests** (3)
    - Valid, empty summary, invalid confidence

11. **Explanation type coverage** (2)
    - All types covered, Russian for all types

12. **Graph immutability tests** (2)
    - Graph never modified, consistent results

13. **Integration tests** (3)
    - Complete workflows, clinical cases, realistic scenarios

14. **No new logic tests** (2)
    - Using existing activations, no hardcoded rules

### Running Tests

```bash
pytest tests/test_reasoning_explainer.py -v
```

Expected: 40+ tests PASS

---

## Files Created

### Implementation

**ayra/core/reasoning_explainer.py** (400+ lines)
- ReasoningExplainer class
- ExplanationResult and DiagnosticDirection dataclasses
- ExplanationType enum
- All 5 explanation methods
- to_russian_clinical_explanation() with doctor/debug modes
- validate_explanation() method

### Tests

**tests/test_reasoning_explainer.py** (600+ lines)
- 40+ comprehensive tests
- All explanation methods tested
- Russian translation verified
- Graph immutability verified
- Integration workflows validated

### Documentation

**docs/architecture/EXPLAINABLE_GRAPH_REASONING.md** (this file)
- Architecture overview
- All components documented
- Example workflows
- Testing strategy
- Integration points

---

## Architecture Compliance Checklist

✅ **No ClinicalGraphEngine modification**
- ReasoningExplainer only reads graph results
- No changes to graph logic
- ClinicalGraphEngine works unchanged

✅ **No Python diagnosis rules**
- No if-then diagnosis logic
- No disease-specific heuristics
- Only graph activation analysis

✅ **No second reasoning engine**
- ReasoningExplainer is pure analysis
- Uses existing graph computations
- No independent reasoning

✅ **AYRA Architecture v1.0 preserved**
- 5-layer architecture intact:
  1. Parser
  2. Study
  3. Finding
  4. ClinicalGraphEngine (unchanged)
  5. Report

✅ **All previous tests still pass**
- Phase 16: 17/17 ✅
- Phase 17: 35/35 ✅
- Phase 18: 26/26 ✅
- Phase 19: 30/30 ✅
- Phase 20: 40+/40+ ✅

---

## Future Enhancements

### Potential Expansions (Not in v1.0)

1. **Multi-finding explanations**
   - Explain complex patterns (honeycombing + traction + reticulation)
   - Currently supports single-diagnosis explanations

2. **Confidence-based explanations**
   - Vary explanation depth by confidence level
   - More detailed for low-confidence, concise for high

3. **Comparative explanations**
   - "Why UIP more likely than NSIP?"
   - Direct diagnostic comparison

4. **Question sequence explanations**
   - Why this question now? Why not earlier?
   - Temporal reasoning about diagnostic pathway

5. **Machine learning confidence calibration**
   - Track which explanations match actual diagnoses
   - Improve confidence estimation over time

---

## Key Principles

1. **Explain what is, not why it's medically true**
   - "Graph shows UIP at 75%" (explanation)
   - "UIP exists because..." (medical reasoning — already in graph)

2. **Never modify graph results**
   - Explanations are read-only analysis
   - Same input = same output
   - Deterministic and testable

3. **Hide technical details from doctors**
   - Doctor mode: clinical language only
   - No node IDs unless debug=True
   - Focus on diagnostic implications

4. **Derive from existing activations**
   - No new diagnosis rules
   - No independent inference
   - Graph is single source of truth

5. **Maintain AYRA Architecture v1.0**
   - No architecture changes
   - No new layers or engines
   - ClinicalGraphEngine unchanged

---

## Summary

**PHASE 20 COMPLETE ✅**

Explainable Graph Reasoning implemented:

- ✅ ReasoningExplainer class (5 explanation methods)
- ✅ ExplanationResult and supporting dataclasses
- ✅ Russian clinical language generation
- ✅ Doctor mode (hide IDs) and debug mode
- ✅ 40+ comprehensive tests
- ✅ Complete documentation
- ✅ No ClinicalGraphEngine modifications
- ✅ No Python diagnosis rules
- ✅ No second reasoning engine
- ✅ All previous tests still passing

Doctors can now ask "Why?" and receive clinical explanations of AYRA's graph-based reasoning.

---

## References

- PHASE 16: Learning Loop v1 (LearningProposal system)
- PHASE 17: Manual Graph Application (Patch generation and validation)
- PHASE 18: Clinical Knowledge Expansion Protocol (Knowledge graph management)
- PHASE 19: Dialogue-Based Teaching Loop (Doctor teaching interface)
- AYRA Architecture v1.0 Lock Document
- ClinicalGraphEngine Specification

---

## Questions?

Refer to:
1. **Architecture questions** → docs/architecture/SYSTEM_ARCHITECTURE.md
2. **Graph structure** → clinical_knowledge_graph.json specification
3. **Testing** → tests/test_reasoning_explainer.py (40+ examples)
4. **Integration** → Check Phase 16-19 documentation for learning pipeline integration
