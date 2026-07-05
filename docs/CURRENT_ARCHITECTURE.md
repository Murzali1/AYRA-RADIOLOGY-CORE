# AYRA Current Active Architecture — Single Graph Brain

**Status:** ACTIVE / PRODUCTION  
**Effective Date:** 2026-07-05  
**Version:** 5.0 (Single Graph Brain)  
**Stability:** Locked to ClinicalGraphEngine as sole reasoning engine  

---

## CORE RULES (MANDATORY)

### RULE #1: Single Active Reasoning Engine
**AYRA has exactly ONE active reasoning engine: ClinicalGraphEngine**

No multiple reasoning engines. No fallback logic. No hybrid approaches.

### RULE #2: Single Source of Diagnostic Truth
**All clinical knowledge lives in Clinical Knowledge Graph** (`knowledge/graph/clinical_knowledge_graph.json`)

No diagnostic rules in Python code.  
No hardcoded question selection.  
No pattern-based fallbacks.

### RULE #3: Extensibility via Graph Only
**New diagnostic logic added ONLY to knowledge/graph/**

- Add new pattern node
- Add new characteristic nodes (+/- pairs)
- Add new edges with weights
- Add new questions
- Update schema

Do NOT add Python reasoning code.

### RULE #4: Legacy Archived (Never Import)
**Old HypothesisEngine, HypothesisEngineV2, QuestionPlanner are archived**

Location: `archive/legacy_reasoning_engines/`

Attempting to import these will break the architecture.

---

## Active Data Flow

```
Doctor free text (Russian)
    ↓
FreeTextParser
    ↓
StructuredFinding
    ↓
ClinicalCase
    ↓
Extract known_observations (set of node IDs)
    ↓
ClinicalGraphEngine.choose_next_question()
    ↓ [ONLY REASONING ENGINE]
Clinical Knowledge Graph
    ↓ [activate_nodes → score_directions → select_question]
NextQuestion
    ↓
Doctor Answer (text or structured)
    ↓
ClinicalLanguageEngine
    ↓
Update ClinicalCase + known_observations
    ↓
ClinicalGraphEngine.choose_next_question()  [LOOP]
    ↓ [ONLY REASONING ENGINE]
Clinical Knowledge Graph
    ↓
NextQuestion (or None if complete)
```

---

## Component Roles (Single Brain Architecture)

### 1. FreeTextParser
**Role:** Extract observations from Russian text  
**Input:** Free text radiological description  
**Output:** StructuredFinding  
**Scope:** Text parsing only  
**Does NOT:** Medical reasoning, question selection  

### 2. ClinicalLanguageEngine
**Role:** Understand natural language answers  
**Input:** Doctor's answer text (Russian)  
**Output:** Extracted facts  
**Scope:** NLU only  
**Does NOT:** Medical reasoning, question selection  

### 3. ClinicalCase
**Role:** Store case data and findings  
**Input:** StructuredFinding  
**Output:** Case with global_facts  
**Scope:** Data model only  
**Does NOT:** Medical reasoning, question selection  

### 4. ClinicalGraphEngine ⭐ **ONLY REASONING ENGINE**
**Role:** Select next best question via graph reasoning  
**Input:** Set of known_observations (node IDs)  
**Output:** Dict with next_question, active_directions, reason  
**Scope:** ALL diagnostic reasoning  
**Methods:**
- `activate_nodes()` — Mark known + negated nodes
- `score_diagnostic_directions()` — Sum edge weights to diagnoses
- `get_unknown_testable_nodes()` — Find untested characteristics
- `calculate_node_value()` — Rank by diagnostic utility
- `choose_next_question()` — Return next best question

### 5. Clinical Knowledge Graph
**Role:** Repository of all clinical knowledge  
**Location:** `knowledge/graph/clinical_knowledge_graph.json`  
**Contents:**
- 51 nodes: patterns, characteristics, morphologic_patterns, radiologic_syndromes, questions, directions
- 49 edges: weighted relationships (supports, weakens, conflicts_with, tests, depends_on)
- Weights: -10 (absolute) to +6 (strong support)

**Schema:** `knowledge/graph/clinical_knowledge_graph.schema.md`  
**Relations:** `knowledge/graph/relation_types.md`  

---

## Architecture Constraints

### ✅ ALLOWED

1. ✅ Add new nodes to Clinical Knowledge Graph
2. ✅ Add new weighted edges between nodes
3. ✅ Define new question_bank entries
4. ✅ Update schema documentation
5. ✅ Extend ClinicalGraphEngine query methods (non-reasoning)
6. ✅ Improve FreeTextParser accuracy
7. ✅ Improve ClinicalLanguageEngine NLU
8. ✅ Add new node types (morphologic patterns, syndromes, etc.)

### ❌ FORBIDDEN

1. ❌ Import HypothesisEngineV2 in active code
2. ❌ Import QuestionPlanner as fallback
3. ❌ Create new reasoning engine
4. ❌ Add diagnostic rules to Python code
5. ❌ Hardcode question selection
6. ❌ Use pattern-based templates as primary source
7. ❌ Add multiple active reasoning paths
8. ❌ Disable ClinicalGraphEngine in ConversationEngine

---

## ConversationEngine (Single Brain Interface)

**Role:** Orchestrate dialogue using graph engine

```python
class ConversationEngine:
    def __init__(self):
        self.parser = FreeTextParser()
        self.graph_engine = ClinicalGraphEngine()  # ONLY reasoning engine
        self.language_engine = ClinicalLanguageEngine()
        self.case: ClinicalCase = None
        self.known_observations: set = set()  # Node IDs for graph

    def start(text: str) -> Dict:
        # 1. Parse text
        # 2. Create ClinicalCase
        # 3. Extract known_observations from case
        # 4. graph_engine.choose_next_question(known_observations)
        # 5. Return next_question from graph
        # source: 'clinical_graph_engine'

    def answer(question_id, key, value) -> Dict:
        # 1. Record answer in case
        # 2. Add answer to known_observations
        # 3. graph_engine.choose_next_question(known_observations)
        # 4. Return next_question from graph
        # source: 'clinical_graph_engine'

    def answer_text(text: str) -> Dict:
        # 1. language_engine.understand(text)
        # 2. Extract facts to known_observations
        # 3. graph_engine.choose_next_question(known_observations)
        # 4. Return next_question from graph
        # source: 'clinical_graph_engine'
```

---

## How to Add New Diagnostic Logic

### Example: Add "Reticulation" Pattern Support

1. **Add nodes to clinical_knowledge_graph.json**
   ```json
   "patterns": [
     { "id": "reticulation", "type": "pattern", ... }
   ],
   "characteristics": [
     { "id": "traction_bronchiectasis", "type": "characteristic", ... },
     { "id": "no_traction_bronchiectasis", "type": "characteristic", ... }
   ]
   ```

2. **Add morphologic pattern nodes**
   ```json
   "morphologic_patterns": [
     { "id": "interstitial_pattern", "type": "morphologic_pattern", ... }
   ]
   ```

3. **Add edges** (observation → pattern → syndrome → direction)
   ```json
   "edges": [
     { "from": "traction_bronchiectasis", "to": "interstitial_pattern", "relation": "supports", "weight": 4 },
     { "from": "interstitial_pattern", "to": "fibrosing_ild_syndrome", "relation": "supports", "weight": 3 },
     { "from": "fibrosing_ild_syndrome", "to": "uip_fibrotic_disease", "relation": "supports", "weight": 5 }
   ]
   ```

4. **Add question node**
   ```json
   "questions": [
     { "id": "q_traction_bronchiectasis", "type": "question", ... }
   ]
   ```

5. **Add test edge**
   ```json
   { "from": "q_traction_bronchiectasis", "to": "traction_bronchiectasis", "relation": "tests", "weight": 1 }
   ```

6. **Run validation**
   ```bash
   python3 ayra/core/clinical_graph_engine.py
   ```

7. **Done.** ConversationEngine will automatically use new questions via graph engine.

---

## Testing

### Unit Tests
```bash
# Test graph engine
python3 ayra/core/clinical_graph_engine.py

# Test conversation engine with single brain
python3 ayra/core/conversation_engine.py
```

### CLI Test
```bash
python3 ayra_cli.py test
```

---

## File Locations

| File | Purpose |
|------|---------|
| `ayra/core/conversation_engine.py` | Main dialogue interface (graph-based) |
| `ayra/core/clinical_graph_engine.py` | ONLY reasoning engine |
| `knowledge/graph/clinical_knowledge_graph.json` | Knowledge base (51 nodes, 49 edges) |
| `knowledge/graph/question_bank.json` | Question definitions |
| `knowledge/graph/clinical_knowledge_graph.schema.md` | Schema documentation |
| `knowledge/graph/relation_types.md` | Edge relation reference |
| `archive/legacy_reasoning_engines/` | Archived: hypothesis_engine_v2.py, question_planner.py, ARCHITECTURE_V4.md |

---

## Migration from V4 to V5

### What Changed

- ❌ Removed: HypothesisEngineV2 as active reasoning
- ❌ Removed: QuestionPlanner as fallback
- ❌ Removed: _observation_to_question() hardcoded mapping
- ✅ Added: ClinicalGraphEngine as sole reasoning engine
- ✅ Added: Multi-layer graph with syndromes and morphologic patterns
- ✅ Added: Automatic question selection via graph queries

### For Code Using ConversationEngine

**Before (V4):**
```python
engine = ConversationEngine()
result = engine.start("Матовое стекло")
# Questions came from HypothesisEngineV2 + _observation_to_question()
```

**After (V5):**
```python
engine = ConversationEngine()
result = engine.start("Матовое стекло")
# Questions come from ClinicalGraphEngine only
# Response includes: source='clinical_graph_engine'
```

### API Compatibility

✅ **ConversationEngine.start()** — Same interface, graph-based questions  
✅ **ConversationEngine.answer()** — Same interface, graph-based next question  
✅ **ConversationEngine.answer_text()** — Same interface, graph-based next question  
✅ **ConversationEngine.get_case()** — Same  
✅ **ConversationEngine.reset()** — Same  
⚠️ **ConversationEngine.diagnose()** — Preserved for report generation (not primary)  

---

## Architecture Diagram

```
┌─────────────────┐
│   Doctor Text   │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────┐
│  FreeTextParser                 │
│  (text extraction only)         │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  ClinicalCase                   │
│  (data model)                   │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  Extract known_observations     │
│  (set of node IDs)              │
└────────┬────────────────────────┘
         │
         ▼
    ┌────────────────────────────────┐
    │  ClinicalGraphEngine           │
    │  ⭐ ONLY REASONING ENGINE ⭐     │
    │  choose_next_question()        │
    │                                │
    │  Query Clinical Knowledge Graph│
    │  - activate_nodes()            │
    │  - score_directions()          │
    │  - select_best_question()      │
    └────────┬───────────────────────┘
             │
             ▼
        ┌────────────────────────────────┐
        │ Clinical Knowledge Graph       │
        │ (51 nodes, 49 edges)           │
        │                                │
        │ • Patterns                     │
        │ • Characteristics (+/-)        │
        │ • Morphologic Patterns         │
        │ • Radiologic Syndromes         │
        │ • Diagnostic Directions        │
        │ • Questions                    │
        └────────────────────────────────┘
             │
             ▼
    ┌────────────────────────────────┐
    │  NextQuestion                  │
    │  (from graph)                  │
    │  source='clinical_graph_engine'│
    └────────────────────────────────┘
         │
         ▼
┌─────────────────┐
│  Doctor Answer  │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────┐
│  ClinicalLanguageEngine         │
│  (NLU only)                     │
└────────┬────────────────────────┘
         │
         ▼
    Update ClinicalCase + known_observations
         │
         └─────────────┬──────────────────┐
                       │                  │
                 Loop (GOTO │)        Or → Report
```

---

## Quick Reference

| Component | Status | Location |
|-----------|--------|----------|
| FreeTextParser | ✅ ACTIVE | `ayra/core/free_text_parser.py` |
| ClinicalLanguageEngine | ✅ ACTIVE | `ayra/core/clinical_language_engine.py` |
| ClinicalCase | ✅ ACTIVE | `ayra/core/clinical_case.py` |
| **ClinicalGraphEngine** | ✅ **ONLY** | `ayra/core/clinical_graph_engine.py` |
| **Clinical Knowledge Graph** | ✅ **ACTIVE** | `knowledge/graph/clinical_knowledge_graph.json` |
| HypothesisEngineV2 | ❌ ARCHIVED | `archive/legacy_reasoning_engines/` |
| QuestionPlanner | ❌ ARCHIVED | `archive/legacy_reasoning_engines/` |
| ARCHITECTURE_V4.md | ❌ ARCHIVED | `archive/legacy_reasoning_engines/` |

---

## Conclusion

**AYRA V5 operates with a single, unified reasoning brain: ClinicalGraphEngine**

All diagnostic logic flows through the Clinical Knowledge Graph.  
No multiple reasoning engines.  
No legacy fallbacks.  
No Python-coded medical rules.

To add new diagnostic capability: **Extend the graph. Do not add code.**

---

Last Updated: 2026-07-05  
Author: AYRA Development Team  
Status: LOCKED (Single Brain Architecture)
