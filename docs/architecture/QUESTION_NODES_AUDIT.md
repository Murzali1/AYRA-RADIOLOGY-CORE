# Question Nodes Audit — Current Architecture Assessment

**Status:** ✅ AUDIT COMPLETE  
**Date:** 2026-07-09  
**Scope:** Clinical Knowledge Graph + Question Selection Engine  
**Question:** Do physical question_type nodes exist in the Knowledge Graph, or are questions only text in code?

---

## Executive Summary

**FINDINGS:**

🔴 **NO question nodes exist in the Knowledge Graph.**

✅ **Questions ARE currently managed as a text dictionary (NODE_QUESTIONS) in Python code.**

**Current Architecture:**
```
Knowledge Graph (clinical_knowledge_graph.json)
├── findings (27 nodes: ground_glass, consolidation, etc.)
├── diagnoses (12 nodes: UIP, NSIP, bacterial_pneumonia, etc.)
└── [EMPTY] No question nodes

Question Management (src/core/cognitive_core/question_selection_engine.py)
└── NODE_QUESTIONS = {
    "ground_glass": {"question_id": "q_ggo", "text": "Есть ли матовое стекло?"},
    "consolidation": {"question_id": "q_consolidation", "text": "Есть ли консолидация?"},
    ... (27 questions total)
}
```

---

## Detailed Findings

### 1. Physical Question Nodes in Graph

**Question:** Are there question_type nodes defined in clinical_knowledge_graph.json?

**Answer:** ❌ NO

**Proof:**

```
Graph structure:
  nodes:
    findings: 27 nodes (type: "finding")
      - Examples: ground_glass, consolidation, honeycombing, ...
    diagnoses: 12 nodes (type: "diagnosis")
      - Examples: UIP, NSIP, organizing_pneumonia, ...
    [MISSING] questions: 0 nodes

Total node types in graph: 2 (finding, diagnosis)
Node types that would indicate questions: 0
```

**Code Location:** `knowledge/graph/clinical_knowledge_graph.json`

**Searched for question keywords:**
- ❌ `type: "question"`
- ❌ `type: "q_*"`
- ❌ `category: "question"`
- ❌ Nodes with "question" in ID
- ❌ Nodes with "q_" prefix

**Result:** ZERO matches. No question nodes exist in the graph.

---

### 2. Current Question Storage: NODE_QUESTIONS Dictionary

**Question:** How are questions currently represented?

**Answer:** ✅ As Python dictionary mapping (text strings only, no graph nodes)

**Details:**

**File:** `src/core/cognitive_core/question_selection_engine.py` lines 33-82

**Structure:**

```python
NODE_QUESTIONS = {
    # key = node_id (from graph findings)
    # value = question metadata
    
    "ground_glass": {
        "question_id": "q_ggo",
        "text": "Есть ли матовое стекло?"
    },
    "consolidation": {
        "question_id": "q_consolidation", 
        "text": "Есть ли консолидация?"
    },
    # ... 27 total entries
}
```

**Key Characteristics:**

| Property | Value |
|----------|-------|
| **Storage location** | In-memory Python dictionary |
| **Keys** | Node IDs from graph findings (27 total) |
| **Values** | Dict with question_id + text |
| **Persistence** | Hard-coded in .py file (no persistence) |
| **Update mechanism** | Manual code edits |
| **Graph integration** | None (dictionary exists independently) |

**Total Questions:** 27

```
air_bronchogram
air_trapping
architectural_distortion
bilateral_distribution
bilateral_distribution_symmetric
bronchial_wall_thickening
cavitation
centrilobular_nodules
consolidation
emphysema
ground_glass
hilar_lymphadenopathy
honeycombing
lower_lobe_predominance
mediastinal_lymphadenopathy
mosaic_attenuation
nodule_multiple
nodule_solitary
peribronchovascular_distribution
pleural_effusion
pulmonary_nodule
reticulation
reverse_halo
subpleural_distribution
traction_bronchiectasis
tree_in_bud
upper_lobe_predominance
```

---

### 3. How Questions Are Used (Current Flow)

**Question Selection Engine Pipeline:**

```
select_next_question()
│
├─ Find top 2 hypotheses (diagnosis_id: UIP, NSIP, etc.)
│
├─ Find discriminating nodes (set difference on graph edges)
│  └─ discriminators = nodes supporting one diagnosis but not other
│
├─ Calculate information_gain for each discriminator
│  └─ Uses graph edge weights and hypothesis scores
│
├─ Sort by information_gain (highest first)
│
└─ SELECT node with highest gain
   │
   └─ Lookup in NODE_QUESTIONS
      │
      ├─ IF node_id in NODE_QUESTIONS:
      │  └─ Return question template + text ✅
      │
      └─ IF node_id NOT in NODE_QUESTIONS:
         └─ Return None (can't ask question) ❌
```

**Code Location:** `src/core/cognitive_core/question_selection_engine.py` lines 239-250

```python
# Line 239-240: Gate check
if selected_node_id not in NODE_QUESTIONS:
    return {
        "finding_id": finding_id,
        "next_question": None,
        "reason": f"Node {selected_node_id} not in question database"
    }

# Line 249: Template lookup
question_template = NODE_QUESTIONS[selected_node_id]
```

**Implication:** Any node that would be a good discriminator but lacks a question mapping → returns None (no question asked)

---

### 4. Why NO Physical Question Nodes (Design Rationale)

### Current Design Decision (Text Dictionary)

**Advantages:**
1. ✅ Simple and direct: node_id → question text
2. ✅ No schema overhead: no need for edges from finding to question
3. ✅ Easy to maintain: edit dictionary, no graph validation needed
4. ✅ Fast lookup: O(1) in Python dict
5. ✅ Self-contained: questions don't pollute clinical graph

**Disadvantages:**
1. ❌ Questions divorced from graph semantics
2. ❌ No way to query "which findings can be asked about?"
3. ❌ No versioning or evolution tracking
4. ❌ No safety properties (clinical context loss)
5. ❌ Breaks if discriminator node has no mapping

---

## Architectural Comparison: Current vs. Proposed

### Current Architecture (TEXT DICTIONARY)

```
Knowledge Graph
├── findings: 27 nodes
├── diagnoses: 12 nodes
└── edges: finding→diagnosis support/safety relations

Question Bank (Separate)
└── NODE_QUESTIONS dictionary
    └── Maps: node_id → {question_id, text}
    
Question Selection
└── Workflow: Find node → Look up in NODE_QUESTIONS
```

### Proposed Architecture (GRAPH-NATIVE, if implemented)

```
Knowledge Graph (Enhanced)
├── findings: 27 nodes
├── diagnoses: 12 nodes
├── QUESTIONS: N nodes (new)
│   ├── q_honeycombing
│   ├── q_consolidation
│   ├── q_ground_glass
│   └── ... (one per finding that can be asked)
│
├── EDGES (Enhanced):
│   ├── finding→diagnosis (support/safety) — existing
│   ├── finding→question (tests/verifies) — NEW
│   ├── question→characteristic (relates_to) — NEW
│   └── question→discriminator (discriminates) — NEW

Question Selection
└── Workflow: Find node → Lookup edges in graph
```

**Why Proposed Would Be Better:**
1. All relationships in one consistent model
2. Can query graph: "which questions test this finding?"
3. Safety properties encoded in graph (inheritance)
4. Formal schema validation (all questions described)
5. Future: Automatic question generation from schema

---

## How to Add Question Nodes to Graph (Future Implementation)

If graph-native questions are desired, here's the implementation path:

### Step 1: Extend Graph Schema

**File:** `knowledge/graph/clinical_knowledge_graph.json`

```json
{
  "nodes": {
    "findings": { ... },          // 27 existing
    "diagnoses": { ... },         // 12 existing
    "questions": {                // NEW SECTION
      "q_honeycombing": {
        "type": "question",
        "category": "diagnostic_inquiry",
        "clinical_term": "Выявление сотовой перестройки",
        "text": "Видна ли сотовая перестройка?",
        "related_finding": "honeycombing",
        "languages": {
          "en": "Is there honeycombing?",
          "ru": "Видна ли сотовая перестройка?"
        }
      },
      "q_consolidation": { ... },
      // ... one per finding
    }
  }
}
```

### Step 2: Add Edges

```json
{
  "edges": [
    // Existing edges (unchanged)
    { "from": "honeycombing", "to": "UIP", "relation": "supports", "weight": 0.95 },
    
    // NEW: Question nodes
    { "from": "honeycombing", "to": "q_honeycombing", "relation": "verifies", "weight": 1.0 },
    { "from": "q_honeycombing", "to": "UIP", "relation": "discriminates", "priority": 1 }
  ]
}
```

### Step 3: Update Question Selection Engine

```python
# Instead of NODE_QUESTIONS dictionary lookup:
class QuestionSelectionEngine:
    def _lookup_question(self, node_id):
        # Query graph for q_* node
        question_node = self.graph.nodes['questions'].get(f'q_{node_id}')
        if question_node:
            return {
                "question_id": question_node["id"],
                "text": question_node["text"],
                "related_finding": question_node["related_finding"]
            }
        return None
```

### Step 4: Benefits Gained

1. **Validation:** Schema validates that all questions have related findings
2. **Extensibility:** Add translations, metadata, historical tracking
3. **Querying:** `graph.find_nodes(type="question", finding="consolidation")`
4. **Audit:** Generate report of coverage — "which findings lack questions?"
5. **Safety:** Questions inherit security properties from graph

---

## Risk Assessment: Current vs. Future

### Current (TEXT DICTIONARY) Risks

| Risk | Severity | Mitigation |
|------|----------|-----------|
| Missing question → returns None | MEDIUM | Manual verification during development |
| No automatic coverage validation | MEDIUM | Manual testing of all findings |
| Questions hard to versioning | LOW | Questions rarely change |
| No discovery of graph properties | LOW | Not needed for MVP |

### Future (GRAPH-NATIVE) Risks

| Risk | Severity | Mitigation |
|------|----------|-----------|
| Schema explosion (39→100+ nodes) | MEDIUM | Design careful edge types |
| Query performance (finding ↔ question) | LOW | Index on finding_id, question_id |
| Migration burden (move questions to graph) | MEDIUM | One-time scripted migration |

---

## Validation Checklist: Current State

| Property | Status | Evidence |
|----------|--------|----------|
| Question nodes in graph | ❌ NO | Searched `nodes.*`, found zero matches |
| NODE_QUESTIONS in code | ✅ YES | 27 entries in question_selection_engine.py line 33 |
| Questions linked to findings | ✅ PARTIAL | Dictionary keys = finding IDs (27/27 findings covered) |
| Questions linked to diagnoses | ❌ NO | No edges from questions to diagnoses |
| All findings have questions | ✅ YES | 27 findings, 27 questions (100% coverage) |
| Question storage is persistent | ❌ NO | Hard-coded in .py file |
| Question schema documented | ⚠️ PARTIAL | Only in DRAFT_CORE_AUDIT.md comments |

---

## Conclusion

### Current State

**Questions are TEXTUAL, not graph-native:**
- Stored in `NODE_QUESTIONS` Python dictionary
- Mapped manually by node_id (finding)
- Provides 27 diagnostic questions covering all findings
- Divorce from graph means no semantic relationships

### Feasibility of Adding Question Nodes

**Low Complexity – Straightforward Addition:**

1. ✅ Schema extension: Add `questions` section to graph (10 min)
2. ✅ Edge creation: Link findings→questions→diagnoses (20 min)
3. ✅ Engine update: Migrate from dict lookup to graph query (30 min)
4. ✅ Validation: Automated question coverage check (15 min)

**Not Critical for MVP** – Current dictionary works fine, but graph-native would provide:
- Better discoverability
- Formal schema validation
- Automatic question generation framework
- Cleaner separation of concerns

---

## Recommendations

### Short Term (No Action Needed)

Current NODE_QUESTIONS dictionary is adequate and works well. Continue using as-is until:
- Questions become a major change point, OR
- Need to add question metadata (translations, priority, etc.), OR
- Need to query "which findings can be asked?"

### Medium Term (When Valuable)

If/when question expansion needed:
1. Migrate questions to graph as formal nodes
2. Add edges to encode discriminative relationships
3. Update Question Selection Engine to query graph instead of dict
4. Gain ability to auto-generate questions from schema

### Long Term (Future Enhancement)

Implement automated question generation:
```python
# Generate questions from discriminator relationships
for (finding1, finding2) in discriminator_pairs:
    auto_generate_question(finding1, "distinguishes", finding2)
```

---

## Files Analyzed

- ✅ `knowledge/graph/clinical_knowledge_graph.json` (39 nodes, 75 edges, zero question nodes)
- ✅ `src/core/cognitive_core/question_selection_engine.py` (NODE_QUESTIONS dict + usage)
- ✅ `docs/architecture/DRAFT_CORE_AUDIT.md` (schema documentation)
- ✅ `src/core/cognitive_core/hypothesis_engine.py` (no question handling)
- ✅ `src/core/cognitive_core/propagation_engine.py` (no question handling)

---

**AUDIT COMPLETE** ✅

**KEY TAKEAWAY:** Questions currently exist as a text dictionary, not as graph nodes. This is by design and is not a deficiency — it's a pragmatic choice for MVP that can evolve to graph-native if the need arises.

