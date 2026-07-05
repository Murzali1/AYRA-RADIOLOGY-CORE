# AYRA Architecture V4 — Open Diagnostic Reasoning

**Status:** Architectural shift from hypothesis ranking to diagnostic direction discrimination  
**Commit:** `62124ae`  
**Date:** 2026-07-05

---

## The Paradigm Shift

### ❌ OLD (V3) — Hypothesis Ranking
```
Facts → Hypotheses → Probabilities → "UIP is 68%, NSIP is 30%..."
```

**Problem:** Assigns confidence when data is insufficient
- Can't support probability claims without complete dataset
- Pressures to make diagnostic commitments too early
- Not how radiologists actually think

### ✅ NEW (V4) — Open Diagnostic Directions
```
Facts → Open Directions → Critical Observation → Question
```

**Principle:** Don't guess. Identify what NEEDS to be seen next.

---

## New Philosophy

### Before: "What diagnosis?"
### After: "What needs to be seen?"

**AYRA V4 never says:**
- ❌ "UIP probability: 42%"
- ❌ "Most likely diagnosis: NSIP"
- ❌ "Confidence: low"

**AYRA V4 says:**
- ✅ "For discrimination between UIP and NSIP: need to see honeycombing"
- ✅ "For ruling out OP: need to see consolidation or air_bronchogram"
- ✅ "3 open directions remain: UIP, NSIP, HP"

---

## Core Data Structures

### DiagnosticDirection
```python
@dataclass
class DiagnosticDirection:
    direction_id: str              # e.g., 'uip_vs_nsip'
    clinical_entities: List[str]   # ['uip', 'ipf']
    supporting_facts: List[str]    # Facts that favor this direction
    conflicting_facts: List[str]   # Facts that exclude this direction
    unresolved_observations: List[str]  # Critical missing facts
    discrimination_value: float    # How ambiguous (0-1)
    
    def is_open() → bool          # Can still be true?
    def best_discriminator() → str # Most valuable observation
```

### DiagnosticAnalysis
```python
@dataclass
class DiagnosticAnalysis:
    open_directions: List[DiagnosticDirection]
    most_critical_observation: str     # Single most valuable missing fact
    observation_rationale: str         # Why this observation matters
    reasoning_summary: str
```

---

## Workflow

```
Doctor: "Вижу локальный очаг матового стекла..."
                    ↓
        Clinical Language Engine
                    ↓
        Clinical Case (structured facts)
                    ↓
        HypothesisEngineV2.analyze()
                    ↓
        Identify Open Directions:
        - UIP (supporting: reticulation, bilateral, lower)
        - NSIP (supporting: ground_glass, bilateral)
        - HP (supporting: ground_glass, upper)
        - OP (supporting: ground_glass, focal)
        - Infection (supporting: consolidation)
                    ↓
        Find Critical Observation:
        "What would most discriminate between these?"
        → Answer: consolidation
                    ↓
        QuestionPlanner converts:
        "consolidation" → "Есть ли консолидация?"
                    ↓
        Doctor: "Нет"
                    ↓
        Clinical Case Updates
                    ↓
        Re-analyze (loop)
```

---

## Separation of Concerns

### HypothesisEngineV2: WHAT to ask
```python
result = engine.analyze(case)
# Returns:
# - Open directions (which paths still possible)
# - Critical observation (what most discriminates)
# - Rationale (why this observation matters)
```

### QuestionPlanner: HOW to ask
```python
observation = result.most_critical_observation  # "honeycombing"
question = planner.observation_to_question(observation)
# Returns: "Обнаруживается ли сотовая перестройка?"
```

---

## Rules of Engagement

### ✅ ALLOWED
1. Identify open diagnostic directions
2. Rank them by discrimination need
3. Find most common unresolved observation
4. Suggest next question that would most discriminate
5. Build rationale explaining clinical value

### ❌ FORBIDDEN
1. Assign probability without complete dataset
2. Declare "most likely diagnosis" before all critical facts known
3. Make diagnostic commitment based on partial evidence
4. Use checklist question selection

---

## Diagnostic Directions (V4 Initial Set)

### 1. UIP vs Fibrotic Disease
- **Clinical entities:** UIP, IPF
- **Discrimination markers:** honeycombing, traction_bronchiectasis, subpleural_basal
- **Supporting patterns:** reticulation, bilateral, lower
- **Conflicting patterns:** consolidation, ground_glass_dominant

### 2. NSIP (Inflammatory)
- **Clinical entities:** NSIP, NSIP-ILD
- **Discrimination markers:** reticulation, ground_glass, subpleural_sparing
- **Supporting patterns:** ground_glass, bilateral
- **Conflicting patterns:** honeycombing, consolidation

### 3. Organizing Pneumonia
- **Clinical entities:** OP
- **Discrimination markers:** consolidation, air_bronchogram, migration
- **Supporting patterns:** consolidation, focal_multifocal
- **Conflicting patterns:** honeycombing, traction_bronchiectasis

### 4. Hypersensitivity Pneumonitis
- **Clinical entities:** HP, HSP
- **Discrimination markers:** air_trapping, centrilobular_nodules, mosaic_attenuation
- **Supporting patterns:** ground_glass, upper_lobe
- **Conflicting patterns:** honeycombing

### 5. Acute Infection
- **Clinical entities:** Bacterial pneumonia, Viral pneumonia, Fungal infection
- **Discrimination markers:** tree_in_bud, consolidation, pleural_effusion
- **Supporting patterns:** consolidation, unilateral
- **Conflicting patterns:** honeycombing, bilateral_subpleural

---

## Example: Ground Glass + Bilateral + Lower

```
Clinical Facts:
- pattern: ground_glass
- side: bilateral
- lobe: lower

HypothesisEngineV2 Analysis:

Open Directions (5):
1. UIP (discrimination_value: 0.67)
   - Supporting: reticulation, bilateral, lower
   - Unresolved: honeycombing, traction_bronchiectasis, subpleural_basal

2. NSIP (discrimination_value: 0.67)
   - Supporting: ground_glass, bilateral
   - Unresolved: reticulation, subpleural_sparing

3. HP (discrimination_value: 0.67)
   - Supporting: ground_glass
   - Unresolved: air_trapping, centrilobular_nodules, mosaic_attenuation

4. OP (discrimination_value: 0.67)
   - Supporting: ground_glass, focal
   - Unresolved: consolidation, air_bronchogram, migration

5. Infection (discrimination_value: 0.67)
   - Supporting: none yet
   - Unresolved: tree_in_bud, consolidation, pleural_effusion

Most Critical Observation: consolidation
Rationale: "Для разделения OP и инфекции от NSIP/HP/UIP нужно определить наличие consolidation."

Question: "Есть ли консолидация?"
```

---

## Implementation Status

| File | Status | Purpose |
|------|--------|---------|
| `diagnostic_directions.py` | ✅ V4 New | DiagnosticDirection + DiagnosticAnalysis models |
| `hypothesis_engine_v2.py` | ✅ V4 New | Open direction analyzer (NOT probability ranker) |
| `hypothesis_engine.py` | ✓ Preserved | V3 (for history/reference) |
| `question_planner.py` | ⏳ Update needed | Use V2 results instead of pattern templates |
| `conversation_engine.py` | ⏳ Update needed | Integrate V2 analysis into answer_text() |

---

## Next Steps

### Phase 1: Validation
- [ ] Fix discrimination_value calculation
- [ ] Improve critical observation selection
- [ ] Add more diagnostic directions
- [ ] Test on real case samples

### Phase 2: Integration
- [ ] Update QuestionPlanner to use V2.analyze()
- [ ] Update ConversationEngine.answer_text() to feed back into V2
- [ ] Remove hypothesis probability claims from response
- [ ] Add reasoning transparency (show open directions, rationale)

### Phase 3: Enhancement
- [ ] Adaptive direction weighting based on physician feedback
- [ ] Temporal patterns (evolution over time)
- [ ] Severity stratification
- [ ] Cost-benefit analysis for observations

---

## Why This Matters

### Old System (V3)
```
Doctor: Вижу матовое стекло
System: "UIP probability 42%, NSIP 30%, HP 20%..."
Doctor: (confused) "But I haven't shown you ALL the evidence yet..."
```

### New System (V4)
```
Doctor: Вижу матовое стекло
System: "5 directions open. For UIP vs NSIP: need honeycombing. For OP: need consolidation..."
Doctor: "Good. Let me check for honeycombing."
(More evidence added)
System: (re-analyzes) "Now 2 directions remain..."
```

---

## Philosophy Summary

**V4 reflects how radiologists actually think:**

1. **Start with facts, not diagnosis**
   - Collect observations
   - Build structured understanding
   - Defer commitment

2. **Identify what discriminates**
   - Which observation would split ambiguous paths?
   - What would rule out competing directions?
   - What's the minimal discriminator?

3. **Ask strategically**
   - Never ask what's already known
   - Always ask what most discriminates
   - Build toward clarity, not checklist

4. **Remain open to evidence**
   - No probability claims until complete
   - Revision as facts emerge
   - Transparent reasoning at each step

---

## Conclusion

AYRA V4 is not a diagnostician. It's a **clinical reasoning co-pilot** that helps radiologists:
- Organize complex facts
- Identify open possibilities
- Focus on discriminating observations
- Build evidence-based conclusions

The shift from "What's the diagnosis?" to "What needs to be seen?" represents a fundamental alignment with clinical reality.
