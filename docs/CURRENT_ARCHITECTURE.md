# AYRA Current Active Architecture — V4 Stable

**Status:** ACTIVE / STABLE  
**Effective Date:** 2026-07-05  
**Version:** 4.0  
**Stability:** Core pathway locked, diagnostics extensible

---

## Active Architecture

```
Doctor Text (Russian)
    ↓
FreeTextParser → StructuredFinding
    ↓
ClinicalLanguageEngine (understand Russian medical language)
    ↓
ClinicalCase (multi-finding model) + ClinicalKnowledgeState (legacy)
    ↓
HypothesisEngineV2.analyze()
    ↓
DiagnosticAnalysis:
  - open_directions: List[DiagnosticDirection]
  - most_critical_observation: str
  - observation_rationale: str
  - reasoning_summary: str
    ↓
_observation_to_question() (ConversationEngine)
    ↓
NextQuestion (natural language question)
    ↓
Doctor Answer (text or structured)
    ↓
Update ClinicalCase
    ↓
RE-ANALYZE with HypothesisEngineV2 (loop)
```

---

## Core Components (ACTIVE)

### 1. FreeTextParser (`free_text_parser.py`)
**Status:** ACTIVE  
**Purpose:** Parse Russian medical free text into StructuredFinding

**Inputs:** Russian text description  
**Outputs:** StructuredFinding with:
- `pattern`: Radiological pattern (ground_glass, reticulation, etc.)
- `side`: Laterality (right, left, bilateral)
- `lobe`: Anatomical location
- `extent`: Extent (focal, multifocal, diffuse)
- `distribution`: Distribution type
- `associated_findings`: List of secondary findings

---

### 2. ClinicalLanguageEngine (`clinical_language_engine.py`)
**Status:** ACTIVE  
**Purpose:** Understand natural language answers in Russian

**Modes:**
- `INITIAL_DESCRIPTION`: Parse initial radiologist description (uses FreeTextParser)
- `QUESTION_ANSWER`: Understand yes/no/uncertain answers

**Supports:**
- YES patterns (10 variants): да, вижу, есть, обнаруживается, etc.
- NO patterns (11 variants): нет, не вижу, отсутствует, etc.
- UNCERTAIN patterns (8 variants): может быть, сложно сказать, etc.
- SEVERITY levels (3): mild, moderate, severe

---

### 3. ClinicalCase (`clinical_case.py`)
**Status:** ACTIVE (Primary Model for V4)  
**Purpose:** Multi-finding case representation

**Data:**
```python
@dataclass
class ClinicalCase:
    case_id: str
    findings: List[Finding]           # Multiple findings with audit trail
    global_facts: Dict[str, Any]      # Shared facts across findings
    history: List[Dict]               # State change history
    timestamps: Dict[str, datetime]   # When facts were added
```

**Methods:**
- `add_finding()`: Add new finding
- `merge_finding()`: Merge similar findings
- `from_structured_finding()`: Create from parser output
- `to_known_facts()`: Convert to backward-compatible format
- `to_dict()`: Serialize for API

---

### 4. HypothesisEngineV2 (`hypothesis_engine_v2.py`)
**Status:** ACTIVE (Primary Diagnostic Engine for V4)  
**Purpose:** Identify open diagnostic directions and critical observations

**Philosophy:**
- ❌ Does NOT assign probabilities
- ❌ Does NOT rank diagnoses
- ✅ Identifies which diagnostic paths remain OPEN
- ✅ Finds most valuable MISSING observation
- ✅ Explains why that observation matters

**Workflow:**
1. `analyze(case_or_facts)` → DiagnosticAnalysis
2. Identify open directions (not excluded by conflicting facts)
3. Find critical unresolved observations
4. Return analysis with rationale

**Output:** DiagnosticAnalysis
```python
@dataclass
class DiagnosticAnalysis:
    open_directions: List[DiagnosticDirection]
    most_critical_observation: str     # Single most valuable observation needed now
    observation_rationale: str         # Why this observation is critical
    reasoning_summary: str
```

---

### 5. DiagnosticDirections (`diagnostic_directions.py`)
**Status:** ACTIVE (Rule Base for V4)  
**Purpose:** Define open diagnostic directions and discrimination markers

**Current Directions (5):**
1. `uip_fibrotic_disease` — UIP vs IPF
2. `nsip_inflammatory` — NSIP vs NSIP-ILD
3. `op_organizing_pneumonia` — Organizing Pneumonia
4. `hp_hypersensitivity` — Hypersensitivity Pneumonitis
5. `infection_acute` — Bacterial/Viral/Fungal Infection

**Direction Definition:**
```python
@dataclass
class DiagnosticDirection:
    direction_id: str
    clinical_entities: List[str]           # Possible diagnoses
    supporting_patterns: List[str]         # Facts that favor this direction
    conflicting_patterns: List[str]        # Facts that exclude this direction
    discrimination_markers: List[str]      # Critical observations needed
    discrimination_value: float            # How ambiguous (0-1)
```

---

### 6. ConversationEngine (`conversation_engine.py`)
**Status:** ACTIVE (Primary Orchestrator for V4)  
**Purpose:** Manage conversational flow using HypothesisEngineV2

**Primary Methods:**
- `start(text: str)` → Call HypothesisEngineV2.analyze() on initial case
- `answer(question_id, key, value)` → Update case, re-analyze, get next question
- `answer_text(text: str)` → NLU answer, update case, re-analyze

**Question Selection:**
```python
_observation_to_question(observation: str) → NextQuestion
```

**Source of Truth:**
- 🟢 PRIMARY: HypothesisEngineV2.analyze()
- 🟡 FALLBACK (unused now): QuestionPlanner (legacy pattern templates)

---

### 7. DiagnosticBridge (`diagnostic_bridge.py`)
**Status:** ACTIVE (Compatibility Layer)  
**Purpose:** Convert V4 ClinicalCase to V3 diagnose() payload

**Used only when:**
- `ConversationEngine.diagnose()` explicitly called
- Final diagnostic report needed
- Legacy OGK diagnostic engine called

**Bridges to:**
- `ayra_core.diagnose()` (legacy diagnostic function)
- Returns DiagnosticResponse with diagnosis, description, impression

---

### 8. Clinical Knowledge Graph (`clinical_graph_engine.py`)
**Status:** ACTIVE (Optional Enhanced Reasoning)  
**Purpose:** Multi-layer clinical reasoning with intermediate abstractions (V2.0)

**Architecture (V2.0):**
```
Observation (characteristic node)
    ↓ [activates via weight > 0 edges]
Morphologic Pattern (alveolar, interstitial, fibrotic, bronchiolar, small_airway)
    ↓ [activates]
Radiologic Syndrome (inflammatory, fibrosing, small_airway_disease, OP, infection)
    ↓ [scores]
Diagnostic Direction (organizing_pneumonia, uip, nsip, hp, infection_acute)
```

**Knowledge Base:**
- `knowledge/graph/clinical_knowledge_graph.json` — Graph definition (51 nodes, 49 edges)
- `knowledge/graph/question_bank.json` — Question definitions
- `knowledge/graph/relation_types.md` — Edge relation reference

**Key Methods:**
- `activate_nodes()` — Mark known observations + negations + intermediate patterns/syndromes
- `score_diagnostic_directions()` — Sum edge weights through all active layers
- `choose_next_question()` — Select highest-value discriminative question

**Philosophy:**
- ✅ Explicit clinical reasoning encoded as graph edges
- ✅ Transparent: Every decision explainable via edge weights and relations
- ✅ Scalable: New patterns add only ~10-20 edges via shared intermediate layers
- ✅ Backward compatible: Works alongside HypothesisEngineV2 (not replacement)

**Current Scope:**
- Ground glass (GGO) pattern fully implemented
- 5 diagnostic directions: UIP, NSIP, OP, HP, Infection
- 9 questions for discriminative observation selection

**Future:** Can replace HypothesisEngineV2 logic with pure graph-based reasoning as patterns scale

---

## Archived Components (LEGACY)

### ❌ hypothesis_engine.py (V3 - Probability-based)
**Status:** ARCHIVED in `archive/legacy_v3/`  
**Reason:** Replaced by HypothesisEngineV2 (V4 - Direction-based)

**What it did:**
- Scored hypotheses with probabilities
- Ranked diagnoses by probability
- Said "UIP is 68%, NSIP 30%..."

**Why archived:**
- V4 philosophy rejects probability claims without complete data
- HypothesisEngineV2 is superior (open directions instead)
- Never integrated into ConversationEngine

---

### ❌ ARCHITECTURE_V3.md (Legacy Design Doc)
**Status:** ARCHIVED in `archive/legacy_v3/`  
**Reason:** Superseded by ARCHITECTURE_V4.md and this document

---

## Fallback Components (Unused but Preserved)

### QuestionPlanner (`question_planner.py`)
**Status:** PRESERVED but UNUSED  
**Reason:** Available as fallback if _observation_to_question() fails

**Current use:**
- None (all questions come from _observation_to_question())

**Pattern-based templates:**
- ground_glass → "Есть ли консолидация?"
- reticulation → "Есть ли тракционные бронхоэктазы?"
- (and others)

**Why not used:**
- V4 philosophy uses observations, not pattern templates
- ConversationEngine._observation_to_question() takes priority

---

## One-Time Compatibility Components

### ayra_core.py + Old Engines
**Status:** PRESERVED for diagnose() compatibility  
**Components:**
- `differential_engine.py`
- `syndrome_engine.py`
- `question_engine.py`
- Other diagnostic modules

**Used only when:**
- `ConversationEngine.diagnose()` called explicitly
- Final report generation needed
- Legacy OGK system interaction required

**NOT used for:**
- Primary question selection
- Open direction analysis
- Conversation flow

---

## Rules & Constraints (Architecture V4)

### ✅ ALLOWED
1. ✅ Add new DiagnosticDirection to diagnostic_directions.py
2. ✅ Extend HypothesisEngineV2._identify_open_directions() logic
3. ✅ Update observation mapping in _observation_to_question()
4. ✅ Improve Russian language understanding in ClinicalLanguageEngine
5. ✅ Add new Finding types to ClinicalCase
6. ✅ Call diagnose() explicitly for final reports

### ❌ FORBIDDEN
1. ❌ Assign probabilities to diagnoses (violates V4 philosophy)
2. ❌ Add new logic to archived hypothesis_engine.py
3. ❌ Use QuestionPlanner as primary question source (it's fallback only)
4. ❌ Build question selection from pattern templates
5. ❌ Modify active_finding_id, location_context outside ClinicalCase
6. ❌ Run diagnostic engines automatically during start()/answer()

---

## Backward Compatibility

### Legacy API Still Works
```python
# Old code still works
engine.state.known_facts          # ✅ Still populated
engine.state.add_answer()         # ✅ Still works
```

### New V4 API Available
```python
# New V4 code preferred
engine.case.to_dict()             # ✅ Primary model
engine.last_analysis              # ✅ DiagnosticAnalysis
engine.last_analysis.open_directions
engine.last_analysis.most_critical_observation
```

---

## Migration Path from V3 to V4

### For New Code
1. Use `ConversationEngine` directly (V4-integrated)
2. Access `engine.last_analysis` for reasoning
3. Access `engine.case` for findings
4. Call `engine.diagnose()` only when needed

### For Legacy Code
1. `engine.state` still works (backward compat)
2. `engine.answer()` returns both V3 and V4 data
3. `engine.diagnose()` still works
4. Gradual migration possible

---

## Testing

### Unit Tests (all passing)
- `hypothesis_engine_v2.py` — self_test()
- `clinical_case.py` — self_test()
- `conversation_engine.py` — self_test()

### Integration Tests
- Use `ConversationEngine.start()` → `answer()` → `diagnose()` flow
- Verify open_directions make clinical sense
- Verify critical observations are appropriate

---

## Adding New Diagnostic Directions

### Step 1: Define in diagnostic_directions.py
```python
DIAGNOSTIC_DIRECTIONS_MAP = {
    'my_new_direction': {
        'clinical_entities': ['diagnosis1', 'diagnosis2'],
        'discrimination_markers': ['observation1', 'observation2'],
        'supporting_patterns': ['pattern1', 'pattern2'],
        'conflicting_patterns': ['pattern3'],
    },
    # ... existing directions
}
```

### Step 2: Add mapping in ConversationEngine._observation_to_question()
```python
observation_to_question_map = {
    'observation1': {
        'question_id': 'v4_observation1',
        'text': 'Вопрос на русском?',
        'target_key': 'associated_findings',
        'options': ['observation1', 'no_observation1'],
        'reason': 'Критическое наблюдение для дифференциации',
        'priority': 100,
    },
    # ... existing mappings
}
```

### Step 3: Test
```python
engine = ConversationEngine()
result = engine.start("Ваше описание на русском")
print(result['open_directions'])
print(result['next_observation'])
```

---

## Quick Reference

| Component | Purpose | Status | Location |
|---|---|---|---|
| FreeTextParser | Parse text → StructuredFinding | ✅ ACTIVE | `free_text_parser.py` |
| ClinicalLanguageEngine | NLU for answers | ✅ ACTIVE | `clinical_language_engine.py` |
| ClinicalCase | Multi-finding model | ✅ ACTIVE | `clinical_case.py` |
| HypothesisEngineV2 | Open directions analyzer | ✅ ACTIVE | `hypothesis_engine_v2.py` |
| DiagnosticDirections | Rule base | ✅ ACTIVE | `diagnostic_directions.py` |
| ConversationEngine | Orchestrator | ✅ ACTIVE | `conversation_engine.py` |
| _observation_to_question | Question mapper | ✅ ACTIVE | `conversation_engine.py` |
| ClinicalGraphEngine | Multi-layer reasoning (V2.0) | ✅ ACTIVE | `ayra/core/clinical_graph_engine.py` |
| DiagnosticBridge | V3 compat layer | ✅ COMPAT | `diagnostic_bridge.py` |
| QuestionPlanner | Pattern templates | 🟡 FALLBACK | `question_planner.py` |
| hypothesis_engine.py | V3 probability engine | ❌ ARCHIVED | `archive/legacy_v3/` |

---

## Future Roadmap

### Phase 1 (NOW): Core Stabilization ✅
- ✅ Lock HypothesisEngineV2 as primary
- ✅ Integrate into ConversationEngine
- ✅ Remove all probability claims
- ✅ Archive V3 code

### Phase 2 (NEXT): Clinical Validation
- [ ] Validate diagnostic directions against clinical expertise
- [ ] Extend DiagnosticDirections to 20+ conditions
- [ ] Refine observation criticality ranking

### Phase 3: Report Generation
- [ ] Build ReportBuilder using DiagnosticAnalysis
- [ ] Generate Russian medical narratives
- [ ] Include reasoning & open directions in report

### Phase 4: Multi-Modality
- [ ] CLI interface (done in basic form)
- [ ] Web UI (planned)
- [ ] Voice interface (future)

---

## Conclusion

**AYRA Architecture V4 is now stable and locked.**

Active reasoning engine: **HypothesisEngineV2** (open directions)  
Legacy engine: Archived  
Question source: **_observation_to_question()** (V4 mapping)  
Compatibility: Maintained via DiagnosticBridge & ConversationEngine.diagnose()  

New diagnostic logic: Add to diagnostic_directions.py + _observation_to_question()  
New features: Build on top of ConversationEngine  
Development path: V4 philosophy only (no probability claims)
