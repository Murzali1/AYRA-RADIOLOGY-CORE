# AYRA Rules Audit — Contradictions Report

**Date:** 2026-07-05  
**Scope:** Architecture V3 vs V4, Implementation Status  
**Severity:** HIGH — Multiple contradictions between documented philosophy and code implementation

---

## Summary

| Item | V3 Says | V4 Says | Reality | Status |
|------|---------|---------|---------|--------|
| Probability claims | ✅ Supported | ❌ Forbidden | ❌ Code uses probabilities | CONFLICT |
| Hypothesis Engine role | ✅ "Single source" | 🔄 Shifted to V2 | ❌ Old engine used nowhere | CONFLICT |
| Question selection | ❌ "Not checklist" | ❌ "Not checklist" | ⚠️ QuestionPlanner IS checklist | CONFLICT |
| Engine integration | ❌ "Must integrate V1" | ⏳ "Next Phase" | ❌ Not integrated | NOT IMPLEMENTED |
| HypothesisEngineV2 | N/A | ✅ "Primary engine" | ❌ Not used anywhere | ORPHANED |

---

## CONTRADICTION #1: Probability Claims (CRITICAL)

**V3 ARCHITECTURE_V3.md:**
```
Line 66: "факты → конкурирующие гипотезы → вероятности → следующий лучший вопрос"
Line 76-77: "Новая логика: ...Probability normalization"
Line 101-102: "Hypothesis Engine: ...Probability normalization / Best discriminating question suggestion"
```

**V4 ARCHITECTURE_V4.md:**
```
Line 36-38: "AYRA V4 never says:
  ❌ 'UIP probability: 42%'
  ❌ 'Most likely diagnosis: NSIP'
  ❌ 'Confidence: low'"
```

**Code Reality (hypothesis_engine.py):**
```python
Line 22:    probability: Probability (0.0-1.0) normalized across all hypotheses
Line 169:   hypothesis.probability = hypothesis.score / total_positive_score if hypothesis.score > 0 else 0.0
Line 195:   summary = f"Наиболее вероятна {top.label_ru} ({top.probability*100:.0f}%). "
Line 198:   print(f"  {i}. {hyp.label_ru}: {hyp.probability*100:.1f}%")
```

**VERDICT:** DIRECT CONTRADICTION
- V3 recommends probabilities
- V4 explicitly forbids probabilities
- Code implements probabilities from V3
- V4 philosophy not yet in code

**ROOT CAUSE:** V4 is documented but not implemented. ConversationEngine and legacy code still use hypothesis_engine.py (V3).

---

## CONTRADICTION #2: Hypothesis Engine Authority (CRITICAL)

**V3 ARCHITECTURE_V3.md:**
```
Line 45: "Hypothesis Engine становится единым источником клинического рассуждения."
Line 123-126: "Не добавлять новую диагностическую логику в старый Differential Engine.
   Legacy engines только для backward compatibility.
   Новое развитие → Hypothesis Engine"
```

**V4 ARCHITECTURE_V4.md:**
```
Line 85-115: "HypothesisEngineV2.analyze() → Open Directions...
   Most Critical Observation → Question"
```

**Code Reality:**
```
hypothesis_engine.py (V3):
  - 564 lines
  - Uses probability scoring
  - Returns ranked hypotheses
  - Status: CREATED but NEVER IMPORTED

hypothesis_engine_v2.py (V4):
  - 364 lines
  - Uses open directions
  - Returns DiagnosticAnalysis
  - Status: CREATED but NEVER IMPORTED

conversation_engine.py:
  - Imports QuestionPlanner only
  - No imports of ANY hypothesis engine
  - Uses legacy pattern-based selection
```

**VERDICT:** ORPHANED IMPLEMENTATION
- V3 engine exists but unreferenced
- V2 engine exists but unreferenced
- Neither is integrated into ConversationEngine
- No engine is "single source" — engines are decorative

**ROOT CAUSE:** Both engines were created independently. Integration step was never executed.

---

## CONTRADICTION #3: QuestionPlanner is Checklist Behavior (HIGH)

**V3 ARCHITECTURE_V3.md:**
```
Line 128-131: "❌ Не строить QuestionPlanner как чек-лист.
   Questions должны исходить от Hypothesis Engine
   Каждый вопрос должен иметь высокую диагностическую ценность
   Не задавать questions из pattern template"
```

**Code Reality (question_planner.py):**
```python
Line 40-92: "PATTERN_QUESTIONS = {
    'ground_glass': [
        {'question_id': '...', 'text': '...', 'options': [...]},
    ],
    'reticulation': [
        {'question_id': '...', 'text': '...', 'options': [...]},
    ],
    ...
}"

Line 98-149: "def choose_next_question(state):
    # Get template questions for this pattern
    template_questions = self.PATTERN_QUESTIONS.get(pattern, [])
    # Iterate through template questions in priority order
    sorted_templates = sorted(template_questions, key=lambda q: -q['priority'])
    for template in sorted_templates:
        # This question should be asked
        return NextQuestion(...)"
```

**VERDICT:** CHECKLIST IMPLEMENTATION
- V3 explicitly forbids pattern templates
- V3 says questions should come from HypothesisEngine
- Code implements pattern templates exactly as V3 forbids
- QuestionPlanner is "ask every question for this pattern in order"

**ROOT CAUSE:** QuestionPlanner was built as temporary solution before HypothesisEngine integration. Integration never happened.

---

## CONTRADICTION #4: ConversationEngine Integration Status (HIGH)

**V3 ARCHITECTURE_V3.md:**
```
Line 145-150: "Phase 1: Integration
1. Интегрировать Hypothesis Engine в ConversationEngine
2. Сделать вопрос не от QuestionPlanner, а от `HypothesisEngine.suggest_best_question()`
3. Обновить answer_text() для feed back в Hypothesis Engine"
```

**V4 ARCHITECTURE_V4.md:**
```
Line 240-244: "Phase 2: Integration
- [ ] Update QuestionPlanner to use V2.analyze()
- [ ] Update ConversationEngine.answer_text() to feed back into V2
- [ ] Remove hypothesis probability claims from response
- [ ] Add reasoning transparency (show open directions, rationale)"
```

**Code Reality (conversation_engine.py):**
```python
Line 1-6: "Integrates FreeTextParser, ClinicalKnowledgeState, and QuestionPlanner
   into simple conversational interface without triggering diagnostics.
   This is V1 conversational layer"

Line 12: "from .question_planner import QuestionPlanner, NextQuestion"
Line 31: "self.planner = QuestionPlanner()"
Line 65: "next_question = self.planner.choose_next_question(self.state)"

# No imports of HypothesisEngine or HypothesisEngineV2
# No DiagnosticAnalysis usage
# No open directions logic
# No critical observation selection
```

**VERDICT:** INTEGRATION NOT IMPLEMENTED
- V3 Phase 1 promised integration — NOT DONE
- V4 Phase 2 promised integration — NOT DONE
- ConversationEngine still uses QuestionPlanner (pattern templates)
- No path from ConversationEngine to either HypothesisEngine

**ROOT CAUSE:** Integration was planned but never prioritized. Both engines exist in isolation.

---

## CONTRADICTION #5: HypothesisEngineV2 Orphaned Status (MEDIUM)

**V4 ARCHITECTURE_V4.md:**
```
Line 85-106: "Clinical Case (structured facts) → HypothesisEngineV2.analyze()
   → Identify Open Directions → Find Critical Observation →
   QuestionPlanner converts: 'consolidation' → 'Есть ли консолидация?'"

Line 220-229: "Implementation Status
| hypothesis_engine_v2.py | ✅ V4 New | Open direction analyzer (NOT probability ranker)"
```

**Code Reality:**
```
hypothesis_engine_v2.py:
  - Location: /Users/dr.murzalin/Projects/AYRA-RADIOLOGY-CORE/ayra/core/
  - Size: 364 lines
  - Status: EXISTS
  - Usage: ZERO imports from other files
  - Tests: self_test() at bottom only

Imports of HypothesisEngineV2:
  - grep -r "HypothesisEngineV2" → Only self-references in its own file
  - grep -r "from.*hypothesis_engine_v2" → No results
  - grep -r "import.*HypothesisEngineV2" → No results
```

**VERDICT:** ORPHANED CODE
- HypothesisEngineV2 created as V4 solution
- Never integrated into ConversationEngine
- Never called from anywhere in codebase
- Only alive in self-tests

**ROOT CAUSE:** V4 architecture documented but implementation stopped at dataclass definition. Integration layer never built.

---

## CONTRADICTION #6: Workflow Mismatch (HIGH)

**V4 Architecture Workflow (docs/ARCHITECTURE_V4.md line 79-106):**
```
Doctor input
    ↓
Clinical Language Engine
    ↓
Clinical Case (structured facts)
    ↓
HypothesisEngineV2.analyze()
    ↓
Identify Open Directions
    ↓
Find Critical Observation
    ↓
QuestionPlanner converts observation → Question
    ↓
Doctor answer
    ↓
Clinical Case Updates
    ↓
Re-analyze
```

**Actual Workflow (conversation_engine.py):**
```
Doctor input
    ↓
FreeTextParser.parse()
    ↓
ClinicalKnowledgeState.from_finding()
    ↓
ClinicalCase.from_structured_finding()
    ↓
QuestionPlanner.choose_next_question() ← SKIPS all engines
    ↓
Pattern template selection
    ↓
Doctor answer
    ↓
ClinicalKnowledgeState.add_answer()
    ↓
QuestionPlanner.choose_next_question() ← SKIPS all engines
```

**VERDICT:** DOCUMENTED WORKFLOW NOT IMPLEMENTED
- V4 design specifies HypothesisEngineV2 at center
- Actual code skips both engines entirely
- Pattern-based question selection (V3-style) still in use

**ROOT CAUSE:** Architecture designed but implementation pathway never followed.

---

## CONTRADICTION #7: "Single Source of Truth" Violation (MEDIUM)

**V3 ARCHITECTURE_V3.md:**
```
Line 45: "Hypothesis Engine становится единым источником клинического рассуждения."
Line 120-126: "❌ Не развивать два независимых diagnostic brain.
   Hypothesis Engine — единый источник
   Все диагностические правила через него"
```

**Reality:**
```
Diagnostic brains in codebase:
  1. hypothesis_engine.py (V3) — Probability-based ranking
  2. hypothesis_engine_v2.py (V4) — Open directions
  3. question_planner.py — Pattern templates
  4. diagnostic_directions.py — Direction definitions
  5. diagnostic_discriminators.py — Discriminator rules
  6. diagnostic_bridge.py — Fact mapping
  7. diagnostic_evidence_engine.py — Evidence scoring
  8. diagnostic_evidence_map.py — Evidence rules
  9. diagnostic_lock_engine.py — Diagnostic closure
  10. diagnostic_feature_map.py — Feature mapping
```

Count: 10 independent diagnostic components  
Rule: "Single source"  
Reality: Multiple competing sources

**VERDICT:** MASSIVE VIOLATION
- V3 forbids multiple diagnostic brains
- 10 diagnostic modules exist
- None is integrated as "single source"
- Each operates independently

**ROOT CAUSE:** Modules created incrementally without consolidation. No integration phase completed.

---

## CONTRADICTION #8: Report Generation Authority (MEDIUM)

**V3 ARCHITECTURE_V3.md:**
```
Line 111-114: "Report Builder (future)
- Использует ranked hypotheses
- Генерирует clinical narrative
- Обоснование на основе reasoning"
```

**V4 ARCHITECTURE_V4.md:**
```
Line 70: "observation_rationale: str         # Why this observation matters"
```

**Reality:**
```
grep -r "Report" /ayra/core/*.py → No ReportBuilder found
grep -r "report" /ayra/core/*.py → No report generation found
diagnostic_directions.py: Has DiagnosticAnalysis with rationale
hypothesis_engine.py: Has reasoning_summary but uses probabilities
No output formatting layer exists
```

**VERDICT:** NOT IMPLEMENTED
- V3 plans Report Builder
- V4 plans rationale in DiagnosticAnalysis
- No code implements report generation
- No CLI converts to physician-readable format

**ROOT CAUSE:** Report generation was planned but never built.

---

## Summary of Contradictions

| # | Contradiction | V3 Says | V4 Says | Code Does | Severity |
|---|---|---|---|---|---|
| 1 | Probabilities | ✅ Use | ❌ Forbid | ✅ Uses (V3) | CRITICAL |
| 2 | Hypothesis Engine | ✅ "Single source" | ✅ "V2 is single" | ❌ Neither used | CRITICAL |
| 3 | QuestionPlanner | ❌ "Not checklist" | ❌ "Not checklist" | ✅ IS checklist | HIGH |
| 4 | ConvEngine Integration | ✅ "Do Phase 1" | ✅ "Do Phase 2" | ❌ Not done | HIGH |
| 5 | HypothesisEngineV2 | N/A | ✅ "Primary" | ❌ Orphaned | HIGH |
| 6 | Workflow | N/A | ✅ V2-centered | ❌ Planner-centered | HIGH |
| 7 | Single source | ✅ Rule | N/A | ❌ 10 sources | MEDIUM |
| 8 | Report Builder | ✅ "Uses V1 engines" | ✅ "Uses V2 output" | ❌ Doesn't exist | MEDIUM |

---

## Root Cause Analysis

**Why these contradictions exist:**

1. **Incremental design without integration** — Architecture docs (V3, V4) specify ideal state, but integration layer never built
2. **Multiple design iterations** — V3 (probability-based) → V4 (direction-based), but both exist in code with neither in use
3. **Module creation without orchestration** — 10 diagnostic modules created, but no "single source" to coordinate them
4. **Documentation-code gap** — V4 documents V2-centric architecture, but ConversationEngine still uses QuestionPlanner

---

## Recommended Fix Priority

### IMMEDIATE (Before any features added)

1. **Choose canonical architecture** — V3 or V4?
   - V3: Probability-based with QuestionPlanner
   - V4: Direction-based with HypothesisEngineV2
   - DECISION: Use V4 (clinically superior)

2. **Deprecate old code**
   - Mark hypothesis_engine.py as DEPRECATED
   - Remove all 10 diagnostic modules except diagnostic_directions.py + hypothesis_engine_v2.py
   - Keep diagnostic_bridge.py for compatibility

3. **Implement integration**
   - ConversationEngine.answer_text() calls HypothesisEngineV2.analyze()
   - Extract most_critical_observation
   - Update QuestionPlanner to use observations instead of patterns

### NEXT (Phase 1)

4. Update V3 doc to mark as LEGACY
5. Update V4 doc to mark as ACTIVE
6. Update FORBIDDEN section in V4 to forbid old modules

### PHASE 2+

7. Build Report Builder using DiagnosticAnalysis output
8. Add physician-readable formatting
9. Add transparency (show open directions, rationale)

---

## Files Affected

**Architecture:**
- ❌ docs/ARCHITECTURE_V3.md (Mark LEGACY)
- ✅ docs/ARCHITECTURE_V4.md (Mark ACTIVE)

**To Keep (V4):**
- ✅ hypothesis_engine_v2.py
- ✅ diagnostic_directions.py
- ✅ conversation_engine.py (needs update)
- ✅ clinical_language_engine.py
- ✅ clinical_case.py

**To Remove:**
- ❌ hypothesis_engine.py (DEPRECATED)
- ❌ diagnostic_discriminators.py (orphaned)
- ❌ diagnostic_evidence_engine.py (orphaned)
- ❌ diagnostic_evidence_map.py (orphaned)
- ❌ diagnostic_lock_engine.py (orphaned)
- ❌ diagnostic_feature_map.py (orphaned)

**To Update:**
- ⚠️ question_planner.py (convert from pattern → observation-based)
- ⚠️ conversation_engine.py (integrate V2)

---

## Conclusion

AYRA has **8 major contradictions** between documented philosophy and implementation:
- **2 CRITICAL** — Probabilities (V3 vs V4), Engine authority (V3 vs V2)
- **3 HIGH** — Checklist behavior, ConversationEngine integration, HypothesisEngineV2 orphaned
- **2 MEDIUM** — Multiple diagnostic sources, Report generation

**Root cause:** Design evolved from V3 (probability-based) to V4 (direction-based), but code still reflects V3 while documentation prescribes V4. No integration layer built.

**Recommended action:** Commit to V4 architecture, remove V3 code, implement HypothesisEngineV2 integration into ConversationEngine.
