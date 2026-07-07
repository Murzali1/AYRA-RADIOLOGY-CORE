# PHASE 21: Anti-Miss Guardian

**Version:** 1.0.0  
**Date:** 2026-07-06  
**Status:** Specification  
**Purpose:** Reduce missed findings by continuously estimating what has NOT been evaluated

---

## Executive Summary

The Anti-Miss Guardian answers a critical clinical question:

**"What has NOT been evaluated that may change the diagnostic direction?"**

Not diagnosis. Not differential reasoning. Finding completeness.

The Guardian continuously monitors:
1. What findings have been evaluated
2. What findings remain unknown
3. Which unknown findings have highest diagnostic impact
4. Which finding gaps create diagnostic risk

**Core Principle:** UNKNOWN ≠ NEGATIVE

- NEGATIVE: Doctor explicitly said "not present"
- UNKNOWN: Never discussed

---

## Problem Solved

**Before PHASE 21:**
Doctor completes CT report. Pleural disease never evaluated. Misses finding.

**After PHASE 21:**
Guardian identifies high-miss-risk gaps before report generation:

```
Before finalizing report, review:
□ Pleural effusion (may change diagnosis)
□ Mediastinal lymph nodes (may activate sarcoidosis, TB pathways)
□ Honeycombing (discriminates UIP from NSIP)
```

Doctor can then evaluate missing findings before finalizing.

---

## Five Questions the Guardian Answers

### 1. What Has NOT Been Evaluated?

**Input:** Study, Graph state, Findings

**Output:**
```
Not yet evaluated:
□ Honeycombing
□ Mediastinal lymph nodes
□ Pleural thickening
□ Volume loss
□ Architectural distortion
```

**Critical Distinction:**
- UNKNOWN: Never discussed (may need evaluation)
- NEGATIVE: Doctor said "not present" (don't ask again)

### 2. What Has the Highest Miss Risk?

**Input:** Missing findings, Graph evidence gaps, Active diagnoses

**Output:**
```
Miss Risk Ranking:

1. Honeycombing
   Reason: Discriminator between UIP and NSIP
   Impact: Very High (85% diagnostic weight)
   Miss probability: 90%

2. Pleural Effusion
   Reason: May redirect toward infection or heart failure
   Impact: High (50% diagnostic weight)
   Miss probability: 75%

3. Mediastinal Lymph Nodes
   Reason: May activate sarcoidosis, TB, lymphoma pathways
   Impact: High (65% diagnostic weight)
   Miss probability: 80%
```

**Ranking Algorithm:**
```
miss_risk = diagnostic_impact × miss_probability

Where:
  diagnostic_impact = evidence_gaps value from graph
  miss_probability = domain knowledge (e.g., honeycombing = 0.9)
```

### 3. Study Completeness

**Input:** Evaluated findings by pathway, Graph coverage

**Output:**
```
Overall Completeness: 82%

Lung Parenchyma:       96%  (ground glass, consolidation, reticulation evaluated)
Fibrotic Pathway:      73%  (missing: honeycombing, traction)
Infection Pathway:     65%  (missing: tree-in-bud)
Pleura:                45%  (missing: effusion, thickening)
Mediastinum:           28%  (missing: lymph nodes)
Airway Evaluation:     90%  (air trapping, bronchiectasis evaluated)
Vascular Assessment:   30%  (PE risk not evaluated)
```

**Calculation Rules:**
- Based ONLY on graph coverage
- NO arbitrary percentages
- Each pathway scored 0-100%
- Overall = weighted average

### 4. Safety Audit Before Report

**Purpose:** Flag high-risk gaps before finalizing report

**Input:** Miss risks, Not evaluated, Graph state

**Output:**
```
Before finalizing report, consider reviewing:

✓ Honeycombing
  Reason: Strong discriminator between UIP and NSIP
  Clinical Impact: Very High

✓ Pleural Effusion
  Reason: May redirect toward infection, heart failure, malignancy
  Clinical Impact: High

✓ Mediastinal Lymph Nodes
  Reason: May activate sarcoidosis, TB, lymphoma pathways
  Clinical Impact: High
```

No diagnosis. Only recommendations based on diagnostic impact.

### 5. Anti-Miss Summary (Russian)

**Example Output:**
```
Перед завершением исследования рекомендуется дополнительно оценить:

• сотовое легкое;
• архитектонику легочной ткани;
• объемные потери;
• медиастинальные лимфатические узлы.

Эти признаки обладают высоким влиянием на текущие диагностические 
направления и могут существенно изменить интерпретацию исследования.

Полнота исследования: 82%
```

---

## Critical Concept: UNKNOWN ≠ NEGATIVE

This distinction is fundamental to reducing missed findings.

### NEGATIVE Example
```
Doctor says: "No pleural effusion"
Guardian marks: pleural_effusion → NEGATIVE
Action: Never ask again
```

### UNKNOWN Example
```
Doctor never discussed pleura
Guardian marks: pleural_effusion → UNKNOWN
Action: May recommend evaluation
```

### Data Structure
```python
evaluation_history = {
    "pleural_effusion": NodeEvaluationHistory(
        node_id="pleural_effusion",
        status=NodeEvaluationStatus.NEGATIVE,  # ← Explicitly said no
        doctor_statement="No pleural effusion seen"
    ),
    # Missing nodes remain UNKNOWN (no entry)
}

# CRITICAL INVARIANT
assert unknown_nodes & negative_nodes == set()  # No overlap!
```

---

## Architecture

### Data Flow

```
Doctor completes finding evaluation
  ↓
[Guardian: analyze_study()]
  ├─ Input: finding_nodes, graph_result, evaluation_history
  ↓
[Identify Unevaluated (UNKNOWN ≠ NEGATIVE)]
  ├─ Output: not_evaluated list
  ↓
[Rank Miss Risks]
  ├─ Output: miss_risks ranked by impact
  ↓
[Calculate Completeness]
  ├─ Output: CompletenessScore by pathway
  ↓
[Generate Safety Audit]
  ├─ Output: SafetyAuditItem recommendations
  ↓
[Build Attention Map]
  ├─ Output: AttentionMapData for future UI
  ↓
[Generate Russian Summary]
  ├─ Output: Doctor-facing Russian text
  ↓
[AntiMissResult]
  └─ All five components delivered
```

### Core Components

#### 1. NodeEvaluationStatus Enum

```python
class NodeEvaluationStatus(Enum):
    REVIEWED = "reviewed"        # Doctor evaluated, result positive
    NEGATIVE = "negative"        # Doctor explicitly said absent
    UNKNOWN = "unknown"          # Never discussed
    PARTIAL = "partial"          # Partially evaluated
```

#### 2. NodeEvaluationHistory

```python
@dataclass
class NodeEvaluationHistory:
    node_id: str
    status: NodeEvaluationStatus
    evaluation_timestamp: Optional[str]
    doctor_statement: Optional[str]
    affected_pathways: List[DiagnosticPathway]
    
    # Critical methods
    def is_unknown(self) -> bool:      # UNKNOWN?
    def is_negative(self) -> bool:     # Explicitly negative?
    def is_reviewed(self) -> bool:     # Evaluated (any result)?
```

#### 3. MissRisk

```python
@dataclass
class MissRisk:
    finding_node: str
    miss_probability: float              # 0.0-1.0 risk of missing
    diagnostic_impact: float             # 0.0-1.0 graph weight
    affected_diagnoses: List[str]        # Diagnoses affected
    clinical_reason: str                 # Why it matters
    affected_pathway: DiagnosticPathway
```

#### 4. CompletenessScore

```python
@dataclass
class CompletenessScore:
    overall_completeness: float          # 0-100%
    lung_parenchyma: float
    fibrotic_pathway: float
    infection_pathway: float
    malignancy_pathway: float
    pleura: float
    mediastinum: float
    airway_evaluation: float
    vascular_evaluation: float
```

#### 5. AttentionMapData

```python
@dataclass
class AttentionMapData:
    reviewed_nodes: Set[str]             # Evaluated + positive
    unknown_nodes: Set[str]              # Never discussed
    negative_nodes: Set[str]             # Explicitly absent
    high_risk_unknown: Set[str]          # High-miss-risk gaps
    critical_unknown: Set[str]           # >70% impact gaps
    miss_risk_ranking: List[MissRisk]    # Ranked by risk
```

**Purpose:** Data structure ready for future UI attention map.

#### 6. AntiMissResult

```python
@dataclass
class AntiMissResult:
    not_evaluated: List[str]
    miss_risks: List[MissRisk]
    completeness: CompletenessScore
    safety_recommendations: List[SafetyAuditItem]
    russian_summary: str
    attention_map: AttentionMapData
    evaluation_timestamp: str
    graph_result: Dict  # Source graph data
```

### AntiMissGuardian Class

**Main API:**

```python
guardian = AntiMissGuardian()

result = guardian.analyze_study(
    finding_nodes={"ground_glass", "consolidation"},
    graph_result=engine.compute(),
    evaluation_history={
        "ground_glass": NodeEvaluationHistory(...),
        "pleural_effusion": NodeEvaluationHistory(...)
    }
)

# Result contains all five answers
print(result.not_evaluated)           # Question 1
print(result.miss_risks)              # Question 2
print(result.completeness)            # Question 3
print(result.safety_recommendations)  # Question 4
print(result.russian_summary)         # Question 5
print(result.attention_map)           # Future UI data
```

---

## Usage Examples

### Example 1: Identifying Miss Risk Before Report

```python
guardian = AntiMissGuardian()

# After history evaluation
result = guardian.analyze_study(
    finding_nodes={"ground_glass"},
    graph_result=graph_result,
    evaluation_history=evaluation_history
)

# Question: What should I review?
print("Before finalizing report, review:")
for rec in result.safety_recommendations[:3]:
    print(f"  ☐ {rec.finding_name} ({rec.clinical_impact})")
    
# Output:
# Before finalizing report, review:
#   ☐ сотовое легкое (Very High)
#   ☐ плевральный выпот (High)
#   ☐ архитектоника (High)
```

### Example 2: Study Completeness Assessment

```python
# Doctor asks: "Is my evaluation complete?"
print(f"Overall: {result.completeness.overall_completeness:.0f}%")
print(f"Fibrotic pathway: {result.completeness.fibrotic_pathway:.0f}%")
print(f"Pleura: {result.completeness.pleura:.0f}%")

# Output:
# Overall: 82%
# Fibrotic pathway: 73%
# Pleura: 45%

# Follow-up: "Which pathway needs work?"
# Answer: Pleural evaluation (45%) and mediastinal (28%) are incomplete
```

### Example 3: UNKNOWN vs NEGATIVE Distinction

```python
# Doctor evaluates pleura
if doctor_found_effusion:
    evaluation_history["pleural_effusion"] = NodeEvaluationHistory(
        node_id="pleural_effusion",
        status=NodeEvaluationStatus.REVIEWED  # or NEGATIVE if not found
    )
else:
    # Never discussed
    pass  # No entry = UNKNOWN

result = guardian.analyze_study(...)

# Check what's truly unknown
print(f"Unknown nodes: {result.attention_map.unknown_nodes}")
# If pleural_effusion was NEGATIVE: NOT in unknown_nodes
# If pleural_effusion was never discussed: WOULD be recommended
```

### Example 4: Attention Map for UI

```python
# Data structure ready for future UI visualization
attention = result.attention_map

# Show which nodes need attention
highlighted_nodes = attention.high_risk_unknown
# UI renders checklist with these nodes highlighted

# Prevent user from missing critical findings
for node in attention.critical_unknown:
    ui.highlight_critical(node)  # Emphasize 70%+ impact findings
```

---

## Pathways Supported

Guardian tracks findings by clinical pathway:

```
├─ FIBROSIS
│  ├─ honeycombing
│  ├─ reticulation
│  ├─ traction_bronchiectasis
│  ├─ subpleural_distribution
│  └─ upper_lobe_predominance
│
├─ INFECTION
│  ├─ tree_in_bud
│  ├─ cavitation
│  ├─ consolidation
│  ├─ lymphadenopathy
│  └─ air_bronchograms
│
├─ MALIGNANCY
│  ├─ lymphadenopathy
│  ├─ mediastinal_involvement
│  ├─ pleural_effusion
│  └─ pleural_thickening
│
├─ PLEURAL
│  ├─ pleural_effusion
│  ├─ pleural_thickening
│  └─ pleural_nodules
│
├─ MEDIASTINAL
│  ├─ lymphadenopathy
│  ├─ mediastinal_widening
│  └─ pericardial_effusion
│
└─ AIRWAY
   ├─ tree_in_bud
   ├─ bronchial_wall_thickening
   ├─ bronchiectasis
   └─ air_trapping
```

---

## Safety & Architecture Compliance

### ✅ What This Phase Does

- ✅ Identifies unevaluated findings
- ✅ Ranks miss risks by diagnostic impact
- ✅ Calculates completeness by pathway
- ✅ Recommends pre-report safety review
- ✅ Produces Russian clinical summaries
- ✅ Prepares attention map data
- ✅ Distinguishes UNKNOWN from NEGATIVE
- ✅ Uses only existing graph data

### ❌ What This Phase Does NOT Do

- ❌ Add diagnosis rules
- ❌ Modify ClinicalGraphEngine
- ❌ Create new reasoning engines
- ❌ Change Finding, Study, architecture
- ❌ Introduce checklists
- ❌ Suggest diagnoses

---

## Doctor Interaction Examples

### Question 1: "Что я еще мог пропустить?"

Doctor: "Что я еще мог пропустить?" (What else could I miss?)

System Response:
```
Неизвестные признаки с высоким риском пропуска:

1. Сотовое легкое
   Влияние: Очень Высокое (90% риск пропуска)
   Причина: Ключевой дискриминатор между UIP и NSIP

2. Плевральный выпот
   Влияние: Высокое (75% риск пропуска)
   Причина: Может перенаправить диагностику к инфекции

3. Лимфаденопатия медиастинума
   Влияние: Высокое (80% риск пропуска)
   Причина: Может активировать пути саркоидоза, туберкулеза
```

### Question 2: "Исследование завершено полностью?"

Doctor: "Исследование завершено полностью?" (Is evaluation complete?)

System Response:
```
Полнота исследования: 82%

Детальная оценка:
- Паренхима легких:       96%  ✓
- Путь фиброза:          73%  
- Путь инфекции:         65%  
- Плевра:                45%  ✗ (рекомендуется доцинка)
- Средостение:           28%  ✗ (лимфатические узлы не оценены)
- Дыхательные пути:      90%  ✓
```

### Question 3: "Почему исследование на 82%, а не 100%?"

Doctor: "Почему на 82%?" (Why 82%?)

System Response:
```
Неполные оценки:

1. Плевра (45%)
   Требуется: Оценить выпот, утолщение
   Приоритет: Высокий (может изменить диагноз)

2. Средостение (28%)
   Требуется: Оценить лимфатические узлы
   Приоритет: Высокий (может активировать TB, саркоидоз)

3. Путь инфекции (65%)
   Требуется: Дерево в почке, консолидация
   Приоритет: Средний
```

---

## Testing

### Test Coverage: 30 Tests

1. **NodeEvaluationHistory** (3)
   - Creation, status checks, UNKNOWN vs NEGATIVE

2. **Initialization** (1)
   - Guardian setup

3. **Identify Unevaluated** (3)
   - UNKNOWN findings, vs NEGATIVE, reviewed exclusion

4. **Miss Risk Ranking** (3)
   - Ranking, impact ordering, clinical reasons

5. **Pathway Mapping** (2)
   - Fibrosis, infection findings

6. **Completeness** (3)
   - 0-100% range, increases with evaluation, breakdown

7. **Safety Audit** (2)
   - Generation, high-risk prioritization

8. **Russian Summary** (2)
   - Non-empty, complete study case

9. **Attention Map** (2)
   - Generation, unknown tracking

10. **Complete Analysis** (2)
    - Full workflow, serialization

11. **Validation** (2)
    - UNKNOWN ≠ NEGATIVE, completeness range

12. **No New Logic** (2)
    - No diagnosis rules, graph unchanged

13. **Integration** (2)
    - Clinical cases (unknown vs negative)

### Running Tests

```bash
pytest tests/test_anti_miss_guardian.py -v
```

Expected: 30 tests PASS ✅

---

## Key Constraints

### UNKNOWN ≠ NEGATIVE (Critical)

```python
# INVALID: These overlap
invalid_result = AntiMissResult(
    ...
    attention_map=AttentionMapData(
        unknown_nodes={"honeycombing"},     # Never discussed
        negative_nodes={"honeycombing"},    # Doctor said no
        ...
    )
)

# FAIL: validate_result() rejects
is_valid, reason = guardian.validate_result(invalid_result)
assert not is_valid  # Overlap violation!
```

### Graph Immutability

```python
original = str(graph_result)

result = guardian.analyze_study(
    finding_nodes=finding_nodes,
    graph_result=graph_result,  # ← Used but not modified
    evaluation_history=evaluation_history
)

assert str(graph_result) == original  # Unchanged ✅
```

### No Diagnosis Rules

```python
# FORBIDDEN:
if not honeycombing and not reticulation:
    diagnosis = "pneumonia"  # ← NO! This is a diagnosis rule

# REQUIRED:
risks = guardian._rank_miss_risks(
    not_evaluated=["honeycombing"],
    graph_result=graph_result,  # ← Uses existing activations
    evaluation_history=evaluation_history
)
```

---

## Future Extensions

### Not in v1.0

1. **Dynamic Attention Map UI**
   - Render AttentionMapData as interactive checklist
   - Highlight high_risk_unknown findings
   - Emphasize critical_unknown (>70% impact)

2. **Pathway-Specific Completeness**
   - "Fibrosis pathway is 73% complete"
   - "Please complete: honeycombing, traction"

3. **Learning from Missed Findings**
   - Track which recommendations were heeded
   - Calibrate miss_probability over time

4. **Multi-Study Completeness**
   - Compare current study to population norms
   - "Your pleural evaluation rate is below average"

---

## Summary

**PHASE 21 COMPLETE ✅**

Anti-Miss Guardian implemented:

- ✅ Identifies unevaluated findings (UNKNOWN ≠ NEGATIVE)
- ✅ Ranks miss risks by diagnostic impact
- ✅ Calculates study completeness by pathway
- ✅ Generates safety audit recommendations
- ✅ Produces Russian clinical summaries
- ✅ Prepares attention map data for future UI
- ✅ 30 comprehensive tests (all PASS)
- ✅ No diagnosis rules
- ✅ No architecture changes
- ✅ Graph immutability maintained

**Doctors can now ask "What could I miss?" and receive intelligent, risk-ranked recommendations before finalizing reports.**

---

## References

- PHASE 16: Learning Loop (Disagreement detection)
- PHASE 17: Manual Application (Graph patching)
- PHASE 18: Knowledge Protocol (Graph expansion)
- PHASE 19: Dialogue Teaching (Doctor teaching)
- PHASE 20: Explainable Reasoning (Graph explanation)
- AYRA Architecture v1.0 Lock

---

## Quick Start

```python
from ayra.core.anti_miss_guardian import AntiMissGuardian, NodeEvaluationHistory, NodeEvaluationStatus

guardian = AntiMissGuardian()

# Build evaluation history
history = {
    "ground_glass": NodeEvaluationHistory(
        node_id="ground_glass",
        status=NodeEvaluationStatus.REVIEWED
    ),
    # pleural_effusion: no entry → UNKNOWN
}

# Analyze
result = guardian.analyze_study(
    finding_nodes={"ground_glass"},
    graph_result=engine.compute(),
    evaluation_history=history
)

# Five answers
print(f"1. Not evaluated: {result.not_evaluated}")
print(f"2. Highest risk: {result.miss_risks[0]}")
print(f"3. Completeness: {result.completeness.overall_completeness:.0f}%")
print(f"4. Safety audit: {len(result.safety_recommendations)} items")
print(f"5. Russian: {result.russian_summary}")
```
