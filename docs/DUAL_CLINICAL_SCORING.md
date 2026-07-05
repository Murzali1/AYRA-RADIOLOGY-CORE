# AYRA Dual Clinical Scoring Architecture

**Status:** Active Architectural Specification  
**Version:** 1.0  
**Date:** 2026-07-05  
**Authority:** Chief Architect  

---

## Core Principle

AYRA has **ONE reasoning engine (ClinicalGraphEngine)** that simultaneously evaluates two independent dimensions:

1. **Diagnostic Value** — Which question best narrows the diagnostic possibilities?
2. **Safety Value** — Which observations might be accidentally overlooked, creating clinical risk?

Result: **ONE next action** that optimizes BOTH safety and diagnostic accuracy.

---

## Motivation

### The Problem

Classic diagnostic algorithms answer: "What question has the highest diagnostic value?"

But this creates a blind spot: **clinically important findings that don't discriminate**.

**Example:** Focal subpleural ground glass
- Diagnostic focus: Is it GGO or consolidation? Is there fibrosis?
- Safety blind spot: **Could this be early malignancy?**

A purely diagnostic algorithm might ask about honeycombing (classic ILD marker) but completely miss the oncologic risk.

### The Solution

Evaluate EVERY candidate action on two independent scales:
1. **Diagnostic value:** How much does this question narrow the diagnosis?
2. **Safety value:** How much does this question prevent a clinically important miss?

Then apply clinical priority rules:
- Critical safety risk? Ask the safety question.
- High safety risk that can block completion? Ask safety.
- Moderate safety risk? Ask diagnostic question + add safety reminder.
- Low safety risk? Ask diagnostic question, mention risks in reasoning.

**One action. Two decision systems.**

---

## Architecture: Dual Scoring Inside One Engine

```
ClinicalGraphEngine
  ├─ Input: known_observations
  │
  ├─ Layer 1: Build Active Directions
  │   └─ Score all diagnostic directions
  │
  ├─ Layer 2: Build Active Safety Risks
  │   └─ Identify conditions that could be missed
  │
  ├─ Layer 3: Dual Scoring
  │   ├─ For each candidate action:
  │   │   ├─ Compute diagnostic_value
  │   │   └─ Compute safety_value
  │   │
  │   └─ Rank by (diagnostic_value, safety_value)
  │
  ├─ Layer 4: Apply Priority Rules
  │   ├─ IF critical_safety: return safety_question
  │   ├─ IF high_safety + can_block: return safety_question
  │   ├─ IF moderate_safety: return diagnostic_question + reminder
  │   └─ IF low_safety: return diagnostic_question (mention in reasoning)
  │
  └─ Output: {
       next_action: "diagnostic_question" | "safety_question" | "complete",
       question_id: "q_honeycombing",
       question_ru: "Видна ли сотовая перестройка?",
       question_type: "diagnostic" | "safety" | "mixed",
       active_safety_risks: [...],
       safety_reminder: "string | null",
       blocks_completion: boolean,
       reason: "string"
     }
```

---

## New Concepts

### 1. Diagnostic Question

**Definition:** A question that maximizes diagnostic certainty given current findings.

**Example:**
- Known: ground_glass, right_lower, focal
- Diagnostic question: "Is there consolidation?" (discriminates ILD vs infection)
- Diagnostic value: High (distinguishes several directions)

**Scoring:** `diagnostic_value = Σ(edge_weight × direction_uncertainty)`

---

### 2. Safety Question

**Definition:** A question that prevents a clinically important diagnostic miss.

**Example:**
- Known: ground_glass, focal, subpleural
- Safety question: "Is there a solid component?" (rules out malignancy)
- Safety value: Critical (missing malignancy is patient safety issue)

**Risk Levels:**
- **CRITICAL** (must ask): Malignancy, acute pneumonia masquerading as ILD
- **HIGH** (should ask): Pneumothorax, massive effusion that blocks ILD evaluation
- **MODERATE** (remind): Secondary findings that refine diagnosis
- **LOW** (mention): Incidental findings

---

### 3. Safety Reminder

**Definition:** Not a question. A short clinical note.

**Example:**
- "Также оцените признаки тракционных бронхоэктазов для подтверждения фиброза." 
  (Also evaluate traction bronchiectasis signs to confirm fibrosis.)

- "Важно исключить пневмоторакс в правом верхнем поле."
  (Important to exclude pneumothorax in right upper field.)

**Usage:** When safety risk is moderate and doesn't warrant a separate question.

---

## New Response Structure

### Current Response (V2.2)

```json
{
  "next_question": {
    "question_id": "q_honeycombing",
    "question_ru": "Видна ли сотовая перестройка?",
    "target_node": "honeycombing",
    "value_score": 10.0,
    "active_directions": ["uip", "nsip"],
    "reason": "Discriminates between UIP and NSIP"
  }
}
```

### New Response (V3.0 - Dual Scoring)

```json
{
  "next_action": "diagnostic_question",
  "question_type": "diagnostic",
  
  "question_id": "q_honeycombing",
  "question_ru": "Видна ли сотовая перестройка?",
  "target_node": "honeycombing",
  
  "diagnostic_value": 10.0,
  "diagnostic_reason": "Discriminates between UIP and NSIP",
  
  "active_safety_risks": [
    {
      "risk_id": "malignancy_spectrum",
      "description": "Early adenocarcinoma in focal GGO",
      "risk_level": "low",
      "can_block_completion": false
    }
  ],
  
  "safety_reminder": null,
  "blocks_completion": false,
  
  "active_directions": ["uip", "nsip"],
  "reason": "Diagnostic: Discriminates between UIP and NSIP"
}
```

---

## Priority Rules Algorithm

### Step 1: Compute Diagnostic Value

For each candidate question:
```python
diagnostic_value = 
  edge_weight_to_primary_direction × 
  (1 + direction_uncertainty) ×
  redundancy_penalty

example:
  honeycombing → UIP: edge_weight=6
  UIP uncertainty: 0.5 (score 50%, other direction 50%)
  redundancy: 1.0 (not asked before)
  
  diagnostic_value = 6 × 1.5 × 1.0 = 9.0
```

### Step 2: Compute Safety Value

For each candidate question and each active safety risk:
```python
safety_value =
  risk_level_weight ×
  question_impact_on_risk ×
  clinical_criticality

risk_level_weights:
  CRITICAL: 1000
  HIGH: 100
  MODERATE: 10
  LOW: 1

example:
  malignancy risk (CRITICAL)
  question about solid component resolves it completely
  clinical_criticality: 100 (patient safety)
  
  safety_value = 1000 × 1.0 × 100 = 100,000
```

### Step 3: Apply Priority Rules

```python
IF any_risk.risk_level == CRITICAL:
    # Always prioritize critical safety
    return safety_question(best_critical_risk)
    question_type = "safety"
    blocks_completion = True

ELIF any_risk.risk_level == HIGH and any_risk.can_block_completion:
    # High safety that blocks completion must be resolved
    return safety_question(best_high_risk)
    question_type = "safety"
    blocks_completion = True

ELIF any_risk.risk_level == MODERATE:
    # Moderate safety: ask diagnostic but add reminder
    return diagnostic_question()
    question_type = "mixed"
    safety_reminder = generate_reminder(best_moderate_risk)
    blocks_completion = False

ELSE:  # LOW safety or no active risks
    # Pure diagnostic question
    return diagnostic_question()
    question_type = "diagnostic"
    active_safety_risks = [LOW_RISK_ITEMS]  # Include in reasoning
    safety_reminder = null
    blocks_completion = False
```

---

## Safety Risk Definition

### Safety Risk Node (Proposed)

```json
{
  "id": "safety_malignancy_spectrum",
  "type": "safety_risk",
  "description": "Focal ground glass may represent early malignancy (adenocarcinoma spectrum)",
  
  "risk_level": "critical",
  "can_block_completion": true,
  "clinical_criticality": 100,
  
  "triggered_by": ["ground_glass", "focal", "subpleural"],
  "requires_exclusion": ["solid_component", "tumor_morphology"],
  
  "questions_to_resolve": [
    "q_solid_component",
    "q_lesion_enhancement",
    "q_cavitation"
  ],
  
  "clinical_rationale": "Solid component would suggest malignancy spectrum rather than benign ILD",
  "audit_status": "validated"
}
```

### Safety Risk Properties

- **triggered_by:** Which observations activate this risk
- **requires_exclusion:** Which observations would rule it out
- **questions_to_resolve:** Which questions help evaluate this risk
- **risk_level:** CRITICAL | HIGH | MODERATE | LOW
- **can_block_completion:** If true, blocks completion until resolved
- **clinical_criticality:** 1-100 scale for relative importance

---

## Examples

### Example 1: Critical Safety Overrides Diagnosis

**Context:**
- Known findings: ground_glass, right_lower, focal, subpleural
- Pattern: Ground glass only

**Diagnostic Analysis:**
- Best diagnostic question: "Is there honeycombing?" (value: 8)
- Discriminates between: UIP vs NSIP vs OP

**Safety Analysis:**
- Active risk: Malignancy spectrum (solid component)
- Risk level: CRITICAL
- Can block completion: YES
- Safety question: "Is there a solid component?" (value: 100,000)
- Would resolve malignancy risk: YES

**Priority Decision:**
```
CRITICAL safety > diagnostic value
→ Return SAFETY QUESTION
```

**Response:**

```json
{
  "next_action": "safety_question",
  "question_type": "safety",
  
  "question_id": "q_solid_component",
  "question_ru": "Есть ли солидный компонент?",
  
  "diagnostic_value": null,
  "safety_value": 100000,
  
  "active_safety_risks": [
    {
      "risk_id": "malignancy_spectrum",
      "description": "Early adenocarcinoma in focal GGO",
      "risk_level": "critical",
      "can_block_completion": true
    }
  ],
  
  "reason": "PATIENT SAFETY: Focal ground glass requires exclusion of solid component (malignancy risk)"
}
```

---

### Example 2: Moderate Safety Creates Reminder

**Context:**
- Known: ground_glass, reticulation, traction_bronchiectasis
- Pattern: Consistent with UIP fibrosis

**Diagnostic Analysis:**
- Best diagnostic question: "Is there honeycombing?" (value: 10)
- Discriminates between: UIP vs NSIP

**Safety Analysis:**
- Active risk: Architectural distortion severity
- Risk level: MODERATE
- Can block completion: NO
- Safety question: Would be "Does consolidation persist?" but moderate risk
- Reminder: "Evaluate volume loss in lower lobes (sign of fibrosis progression)"

**Priority Decision:**
```
MODERATE safety + diagnostic_value available
→ Return DIAGNOSTIC QUESTION + REMINDER
```

**Response:**

```json
{
  "next_action": "diagnostic_question",
  "question_type": "mixed",
  
  "question_id": "q_honeycombing",
  "question_ru": "Видна ли сотовая перестройка?",
  
  "diagnostic_value": 10.0,
  "diagnostic_reason": "Discriminates between UIP and NSIP",
  
  "active_safety_risks": [
    {
      "risk_id": "volume_loss",
      "description": "Evaluate for volume loss suggesting fibrosis progression",
      "risk_level": "moderate",
      "can_block_completion": false
    }
  ],
  
  "safety_reminder": "Также оцените признаки уменьшения объема нижних долей.",
  
  "reason": "Diagnostic: honeycombing discriminates UIP vs NSIP. Safety: evaluate volume loss"
}
```

---

### Example 3: Low Safety Mentioned in Reasoning

**Context:**
- Known: ground_glass, consolidation, air_bronchogram, lower_lobe
- Pattern: Consistent with OP (Organizing Pneumonia)

**Diagnostic Analysis:**
- Best diagnostic question: "Is there migration?" (value: 6)
- Discriminates between: OP vs ILD

**Safety Analysis:**
- Active risk: Pleural effusion (could complicate disease)
- Risk level: LOW
- No separate question needed
- Just mention in reasoning

**Priority Decision:**
```
LOW safety + diagnostic_value available
→ Return DIAGNOSTIC QUESTION (mention safety in reasoning)
```

**Response:**

```json
{
  "next_action": "diagnostic_question",
  "question_type": "diagnostic",
  
  "question_id": "q_migration",
  "question_ru": "Есть ли миграция консолидации со временем?",
  
  "diagnostic_value": 6.0,
  "diagnostic_reason": "Migration would confirm OP pattern and distinguish from ILD",
  
  "active_safety_risks": [
    {
      "risk_id": "pleural_effusion",
      "description": "Observe for pleural effusion",
      "risk_level": "low",
      "can_block_completion": false
    }
  ],
  
  "safety_reminder": null,
  
  "reason": "Diagnostic: Migration pattern confirms OP. Low-risk observation: pleural effusion noted in reasoning"
}
```

---

## Implementation Rules

### Rule 1: One Response, Not Two

❌ **WRONG:**
```python
return {
  "diagnostic_question": {...},
  "safety_question": {...},
  "warning": "Choose one"
}
```

✅ **CORRECT:**
```python
return {
  "next_action": "safety_question" | "diagnostic_question" | "mixed",
  "question_id": "...",
  "question_type": "safety" | "diagnostic" | "mixed",
  "active_safety_risks": [...],
  "safety_reminder": "..." | null
}
```

### Rule 2: No Second Reasoning Engine

❌ **WRONG:**
```python
diagnostic_engine = DiagnosticEngine()
safety_engine = SafetyEngine()

d_result = diagnostic_engine.score()
s_result = safety_engine.score()
```

✅ **CORRECT:**
```python
engine = ClinicalGraphEngine()

diagnostic_value = engine.compute_diagnostic_value()
safety_value = engine.compute_safety_value()

next_action = engine.apply_priority_rules()
```

### Rule 3: Safety Risks Are Not Nodes (Yet)

Safety risks are **computed at runtime** by analyzing active directions and known observations. They are not stored as graph nodes (proposed for future).

Current implementation: Hard-coded safety risk rules in ClinicalGraphEngine.

---

## Self-Tests

### Test Categories

**Group A: Critical Safety Overrides (10 scenarios)**
- Focal GGO + malignancy risk
- Infection masquerading as ILD
- Pneumothorax in fibrotic baseline
- Acute decompensation of chronic disease
- etc.

**Group B: Moderate Safety Creates Reminder (10 scenarios)**
- Volume loss with fibrosis
- Pleural involvement
- Secondary findings
- Progression markers
- etc.

**Group C: Low Safety Mentioned in Reasoning (10 scenarios)**
- Incidental findings
- Minor secondary characteristics
- Non-blocking observations
- etc.

---

## Testing Strategy

Each self-test verifies:

1. ✅ Known observations correctly activate safety risks
2. ✅ Diagnostic value computed correctly
3. ✅ Safety value computed correctly
4. ✅ Priority rules applied correctly
5. ✅ Correct action returned (diagnostic/safety/mixed/complete)
6. ✅ Response structure matches specification
7. ✅ No duplicate questions asked
8. ✅ No second reasoning engine consulted

---

## Backward Compatibility

### V2.2 → V3.0

**No Breaking Changes:**
- ConversationEngine: Same interface (accepts known_observations, returns next_question)
- CLI: Same interface (input/output unchanged)
- Graph: No changes to nodes/edges (safety logic is algorithmic, not graph-based)

**Transparent to User:**
- Question selection gets smarter (incorporates safety)
- Safety reminders appear inline
- But workflow is the same

---

## Files Modified (Proposed)

| File | Changes |
|------|---------|
| `ayra/core/clinical_graph_engine.py` | +add_safety_scoring() methods, +priority_rules() |
| `docs/DUAL_CLINICAL_SCORING.md` | NEW (this file) |
| `tests/unit/test_dual_scoring.py` | NEW (30+ scenarios) |
| `docs/CURRENT_ARCHITECTURE.md` | Update to V3.0 |

---

## Conclusion

Dual Clinical Scoring enables AYRA to be simultaneously:
- **Diagnostically precise:** Questions narrow possibilities most effectively
- **Clinically safe:** Important findings aren't accidentally overlooked

Achieved with **ONE reasoning engine**, not two. Single architecture, two decision systems.

---

**Next Steps:**
1. Implement dual scoring in ClinicalGraphEngine
2. Add 30+ self-test scenarios
3. Validate priority rules with clinical advisors
4. Deploy V3.0

---

**Document Author:** Chief Architect  
**Status:** Ready for Implementation  
**Authority:** Architectural Specification
