# DRAFT CORE AUDIT — Current State Assessment

**Status:** AUDIT COMPLETE  
**Date:** 2026-07-09  
**Scope:** Full Cognitive Core pipeline (Activation Mapper → Hypothesis Engine → Question Selection Engine)  
**Purpose:** Verify Draft principle implementation and identify gaps before proceeding to Hypothesis Engine enhancement

---

## Executive Summary

**Current State:** Draft-based Cognitive Core is **PARTIALLY IMPLEMENTED**.

- ✅ **Knowledge Base:** 12 diagnosis nodes defined in clinical_knowledge_graph.json
- ✅ **Activation Mapper:** Clinical finding text → Node activation (27 findings mapped)
- ✅ **Propagation Engine:** Pattern node creation for UIP + 9 non-ILD patterns (Rules 1-12)
- ✅ **Question Bank:** 46 discriminating questions defined for 11 diagnostic patterns
- ❌ **Hypothesis Engine:** Only generates hypotheses for 2/12 diagnoses (UIP, Fibrotic ILD)
- ❌ **Draft Mechanism:** No automated node/link generation system observed

---

## ANSWER TO AUDIT QUESTIONS

### Question 1: Total Count and List of Diagnosis Nodes

**Finding:** 12 diagnosis nodes defined in knowledge base.

**Location:** `knowledge/graph/clinical_knowledge_graph.json` → `nodes.diagnoses`

**List:**

| # | Diagnosis ID | Clinical Term | Category | Safety Critical |
|---|---|---|---|---|
| 1 | UIP | Идиопатический легочный фиброз | fibrotic_disease | YES |
| 2 | NSIP | Неспецифическая интерстициальная пневмония | fibrotic_disease | NO |
| 3 | organizing_pneumonia | Организующаяся пневмония | inflammatory_pneumonia | NO |
| 4 | hypersensitivity_pneumonitis | Гиперсенситивный пневмонит | inflammatory_pneumonia | NO |
| 5 | viral_pneumonia | Вирусная пневмония | infection | NO |
| 6 | bacterial_pneumonia | Бактериальная пневмония | infection | NO |
| 7 | septic_embolic_pneumonia | Сепсис-эмболическая пневмония | infection | YES |
| 8 | tuberculosis_active | Активный туберкулез | infection | YES |
| 9 | sarcoidosis | Саркоидоз | systemic_disease | NO |
| 10 | pulmonary_edema_cardiogenic | Кардиогенный отек легких | cardiac | NO |
| 11 | lung_cancer_primary | Рак легкого | malignancy | YES |
| 12 | pulmonary_metastases | Метастазы в легких | malignancy | NO |

**Node Structure:**

```json
{
  "diagnoses": {
    "UIP": {
      "type": "diagnosis",
      "category": "fibrotic_disease",
      "clinical_term": "идиопатический легочный фиброз",
      "safety_critical": true
    },
    ...
  }
}
```

**Assessment:** ✅ All 12 diagnoses present in knowledge base as leaf nodes.

---

### Question 2: Auto-Created vs Manually-Created Nodes Classification

**Finding:** Current architecture contains NO automatic node creation mechanism.

**Evidence:**

All nodes are **manually defined** in `clinical_knowledge_graph.json` with static structure:

```
nodes:
  findings: (27 nodes, static)
  diagnoses: (12 nodes, static)
```

**No auto-creation observed in:**
- `activation_mapper.py` — Only maps text to existing nodes
- `node_activator.py` — Only activates/deactivates existing nodes
- `propagation_engine.py` — Only creates pattern nodes via hardcoded rules (not from diagnoses)
- `hypothesis_engine.py` — Only generates hypotheses from propagated pattern nodes

**What's Missing:**

The Draft principle (diagnosis definition → auto-create derived nodes → auto-create links) is **NOT implemented**.

A working Draft system would:

1. Read a diagnosis definition (e.g., "UIP")
2. Automatically generate:
   - Syndrome nodes (e.g., fibrotic_ild_syndrome)
   - Question nodes (e.g., q_honeycombing, q_traction_bronchiectasis)
   - Required observation nodes (e.g., req_uip_honeycombing)
3. Automatically create edges:
   - diagnosis → syndrome edges
   - syndrome → pattern edges
   - question tests → characteristic edges

**Current Status:** All nodes hardcoded. No draft builder exists.

---

### Question 3: List of All Syndrome Nodes

**Finding:** NO syndrome nodes exist in current knowledge base.

**Evidence:**

```python
graph_nodes = {
    'findings': 27,      # Clinical characteristics
    'diagnoses': 12      # Diagnosis categories
}
```

Searched files:
- `clinical_knowledge_graph.json` — No "syndrome" or "radiologic_syndrome" category
- `clinical_graph_engine.py` — No syndrome activation code
- `propagation_engine.py` — No syndrome node creation rules

**Schema Documentation References:**

Files reference syndrome architecture (from `clinical_knowledge_graph.schema.md`):

```markdown
### Radiologic Syndrome Nodes (NEW - V2.0)
- alveolar_inflammatory_syndrome
- fibrosing_ild_syndrome
- small_airway_disease_syndrome
- organizing_pneumonia_pattern_syndrome
- infectious_bronchiolitis_syndrome
```

But these are **documented but not implemented** in actual graph.

**Current Status:** ❌ 0 syndrome nodes (planned but not built).

---

### Question 4: List of All Pattern Nodes

**Finding:** Pattern nodes are created at runtime by Propagation Engine.

**Evidence:**

Propagation Engine Rules 1-12 create pattern nodes:

| Rule # | Pattern Node ID | Trigger Condition | Activation |
|---|---|---|---|
| 1 | fibrotic_ild_pattern | reticulation + honeycombing | 0.75 |
| 2 | fibrotic_ild_pattern | reticulation + honeycombing + traction_bronchiectasis | 0.9 |
| 3 | uip_pattern | fibrotic_ild_pattern + bilateral_lower_lobes + subpleural | 0.85 |
| 4 | nsip_pattern | ground_glass + reticulation AND NOT honeycombing | 0.7 |
| 5 | organizing_pneumonia_pattern | consolidation + ground_glass OR consolidation + reverse_halo | 0.75 |
| 6 | hypersensitivity_pneumonitis_pattern | mosaic_attenuation + air_trapping OR centrilobular_nodules + air_trapping | 0.75 |
| 7 | community_acquired_pneumonia_pattern | consolidation + air_bronchogram | 0.75 |
| 8 | viral_pneumonia_pattern | ground_glass + bilateral_process | 0.7 |
| 9 | tuberculosis_pattern | tree_in_bud + upper_lobes OR cavitation + upper_lobes | 0.75 |
| 10 | emphysema_pattern | emphysema | 0.8 |
| 11 | pulmonary_nodule_pattern | pulmonary_nodule | 0.8 |
| 12 | pleural_pathology_pattern | pleural_effusion | 0.75 |

**Node Creation:** All pattern nodes are created **in-memory during propagation**, not pre-defined in knowledge graph.

**Current Status:** ✅ 12 pattern nodes (created dynamically at runtime).

---

### Question 5: List of All Question Nodes

**Finding:** Question nodes defined in `question_bank.json` and referenced in `question_selection_engine.py`.

**Evidence:**

Source: `src/core/cognitive_core/question_selection_engine.py`

**NODE_QUESTIONS Dictionary:**

| Node ID | Question Text (Russian) | Diagnostic Value | Category |
|---|---|---|---|
| reticulation | "Видна ли ретикулярная паттерн?" | High | ILD |
| honeycombing | "Видна ли сотовая перестройка?" | Critical | UIP |
| traction_bronchiectasis | "Есть ли тракционные бронхоэктазы?" | Critical | UIP/NSIP |
| subpleural_distribution | "Поражение преимущественно субплевральное?" | High | ILD |
| consolidation | "Есть ли консолидация?" | High | CAP/OP |
| ground_glass | "Есть ли матовое стекло?" | Medium | Multi-diagnosis |
| air_bronchogram | "Видны ли воздушные бронхограммы?" | High | CAP |
| tree_in_bud | "Видна ли картина 'дерево в почках'?" | High | TB/Viral |
| cavitation | "Есть ли полости/кавитации?" | Critical | TB |
| reverse_halo | "Есть ли знак обратного halo?" | High | OP |
| migratory_opacities | "Есть ли мигрирующие очаги?" | Medium | OP |
| perilobular_pattern | "Есть ли периолобулярный паттерн?" | Medium | OP |
| mosaic_attenuation | "Есть ли мозаичная вентиляция?" | High | HP |
| air_trapping | "Есть ли воздушные ловушки?" | High | HP/COPD |
| fever | "Есть ли клиническая лихорадка?" | Medium | CAP |
| leukocytosis | "Есть ли лейкоцитоз?" | Medium | CAP |
| lobar_distribution | "Поражение соответствует доле?" | Medium | CAP |
| peripheral_distribution | "Поражение периферическое?" | Medium | Viral |
| crazy_paving | "Видна ли картина 'crazy paving'?" | Medium | Viral |
| lymphadenopathy | "Есть ли увеличение лимфоузлов?" | High | TB/Sarcoid |
| bullae | "Есть ли большие буллы?" | High | Emphysema |
| hyperinflation | "Признаки гиперинфляции?" | Medium | COPD |
| bronchial_wall_thickening | "Утолщение стенок бронхов?" | Medium | Various |
| nodule_size | "Какой размер узла?" | High | Malignancy |
| nodule_density | "Какова плотность узла?" | High | Malignancy |
| nodule_margins | "Края узла четкие, нечеткие или спикулярные?" | High | Malignancy |
| calcification | "Есть ли кальцификация?" | High | Benign/TB |
| fat_density | "Есть ли жировой компонент?" | High | Benign |
| growth | "Есть ли рост узла?" | Critical | Malignancy |
| + 17 more | ... | ... | ... |

**Total:** 46 question nodes mapped to discriminating node IDs.

**Current Status:** ✅ 46 question nodes defined (data-driven, ready for use).

---

### Question 6: Auto-Built Connections by Draft Builder

**Finding:** NO Draft Builder exists.

**Evidence:**

Searched all source files:
- `graph_patch_generator.py` — Generates patches from learning proposals (not from diagnosis definitions)
- `clinical_graph_engine.py` — Queries graph, doesn't build it
- No `draft_builder.py` or `diagnosis_builder.py` found
- No startup script that creates nodes from diagnosis definitions

**Current Link Creation:**

All edges are **manually defined** in `clinical_knowledge_graph.json` as static array:

```json
{
  "edges": [
    {
      "from": "honeycombing",
      "to": "UIP",
      "relation": "supports",
      "weight": 0.95,
      "clinical_note": "Honeycombing is pathognomonic for UIP"
    },
    ...
  ]
}
```

**What Would Be Needed (Draft System):**

```python
# Pseudo-code for Draft Builder
for diagnosis in diagnoses:
    # Auto-create syndrome nodes
    syndrome = create_syndrome_node(diagnosis)
    
    # Auto-create question nodes
    for discriminator in diagnosis.discriminators:
        question = create_question_node(discriminator)
    
    # Auto-create edges
    link(diagnosis, syndrome)  # diagnosis→syndrome
    link(question, discriminator)  # question tests characteristic
```

**Current Status:** ❌ No draft builder (manual edge definition only).

---

### Question 7: Verification — Draft Mechanism Works Correctly?

**Answer:** DRAFT MECHANISM IS NOT IMPLEMENTED.

**Evidence:**

The Draft principle states:
> New diagnosis definition → auto-create nodes → auto-create links

**Current System:**
1. **Diagnosis defined** in clinical_knowledge_graph.json (manual)
2. ❌ No auto-creation of syndrome nodes
3. ❌ No auto-creation of question nodes
4. ❌ No auto-creation of edges
5. ❌ No auto-creation of required observation nodes

**What Works:**
- ✅ Static graph loaded and queried
- ✅ Pattern nodes created dynamically by Propagation Engine (Rules 1-12)
- ✅ Hypotheses generated from propagated patterns (2/12 diagnoses only)

**What Doesn't Work:**
- ❌ Adding a new diagnosis doesn't automatically generate derived nodes/links
- ❌ Changes to diagnosis hierarchy don't propagate to question selection
- ❌ No bidirectional link between diagnosis and its characteristics

**Critical Gap:**

To add a new diagnosis (e.g., "mycoplasma_pneumonia"), current system requires:

1. Manually add node to `clinical_knowledge_graph.json`
2. Manually define supporting findings
3. Manually define pattern node creation rules in Propagation Engine
4. Manually define hypothesis generation rule in Hypothesis Engine
5. Manually define questions in Question Selection Engine

This violates the scalability principle: **"New diagnoses should require only data entry, not code modification."**

---

### Question 8: Verification — 12 Base Diagnoses Added with Proper Nodes and Links?

**Answer:** 12 diagnoses added, but **NO proper derived nodes/links**.

**Evidence:**

**Direct Diagnosis Nodes:**
```
✅ UIP
✅ NSIP
✅ organizing_pneumonia
✅ hypersensitivity_pneumonitis
✅ viral_pneumonia
✅ bacterial_pneumonia
✅ septic_embolic_pneumonia
✅ tuberculosis_active
✅ sarcoidosis
✅ pulmonary_edema_cardiogenic
✅ lung_cancer_primary
✅ pulmonary_metastases
```

**Edges from each diagnosis to findings:**

Sample edges from clinical_knowledge_graph.json:

```
honeycombing → UIP (weight: 0.95)
reticulation → UIP (weight: 0.85)
traction_bronchiectasis → UIP (weight: 0.90)
...
nodule_multiple → pulmonary_metastases (weight: 0.90)
bilateral_distribution → pulmonary_metastases (weight: 0.85)
```

**Missing Intermediate Layers:**

For each diagnosis, NO auto-created:
- Syndrome node (e.g., fibrotic_ild_syndrome for UIP)
- Required Observation nodes (e.g., req_uip_honeycombing)
- Question nodes specific to this diagnosis

**Assessment:**

✅ 12 diagnoses exist as leaf nodes  
❌ No syndrome layer  
❌ No required observation layer  
❌ No question routing layer  
❌ All edges manually defined (static)

---

### Question 9: Diagnosis → Syndrome → Pattern → Question Tree

**Answer:** Tree is INCOMPLETE (missing intermediate layers).

**Current Architecture:**

```
findings (27 nodes)
  ↓ [activates via static edges]
diagnoses (12 nodes)
  ↓ [no intermediate layer]
  ❌ Missing: syndromes, required observations
  ↓
[Question Selection Engine finds next question]
```

**What Should Exist (per schema documentation):**

```
findings (characteristics)
  ↓ [activates]
morphologic_patterns (5 nodes planned)
  ↓ [activates]
radiologic_syndromes (5 nodes planned)
  ↓ [activates]
diagnostic_directions (diagnoses)
  ↓ [scored by]
questions (46 nodes)
```

**Example (UIP Case):**

**Current state:**

```
Input: {reticulation, honeycombing, traction_bronchiectasis, bilateral_lower_lobes, subpleural}
  ↓
Active nodes: {reticulation: 1.0, honeycombing: 1.0, ...}
  ↓
Propagation Engine Rule 2: fibrotic_ild_pattern (0.9) + Rule 3: uip_pattern (0.85)
  ↓
Hypothesis Engine: uip_pattern_hypothesis (score: 0.85)
  ↓
Question Selection: architectural_distortion (missing discriminators)
```

**What Draft System Would Generate:**

```
Input: Diagnosis = "UIP"
  ↓
Auto-create syndrome node: fibrotic_ild_syndrome
Auto-create req_uip_honeycombing, req_uip_traction_bronchiectasis
Auto-create questions: q_architectural_distortion, q_volume_loss
Auto-create edges:
  - UIP → fibrotic_ild_syndrome
  - fibrotic_ild_syndrome → uip_pattern
  - req_uip_honeycombing "tests" honeycombing
  ↓
THEN question selection uses complete tree
```

**Assessment:**

✅ 2-layer tree exists (findings → diagnoses)  
❌ Intermediate layers missing (should be 5-6 layers)  
❌ Static edges only (no dynamic generation)  
❌ Incomplete information routing

---

### Question 10: Summary — Draft Core Functionality Assessment

**VERDICT: DRAFT CORE PARTIALLY IMPLEMENTED**

| Component | Status | Evidence |
|---|---|---|
| **Knowledge Base** | ✅ Present | 12 diagnoses in clinical_knowledge_graph.json |
| **Finding Activation** | ✅ Working | Activation Mapper maps 27 findings |
| **Pattern Creation** | ✅ Working | Propagation Engine creates 12 patterns dynamically |
| **Hypothesis Generation** | ⚠️ Limited | Only 2/12 diagnoses (UIP, Fibrotic ILD) |
| **Question Selection** | ✅ Ready | 46 questions with semantic mappings |
| **Draft Builder** | ❌ Missing | No mechanism to auto-create nodes/links from diagnosis |
| **Syndrome Layer** | ❌ Missing | Documented but not implemented |
| **Required Observation Layer** | ❌ Missing | Documented but not implemented |
| **Scaling Capability** | ❌ Limited | Adding diagnosis requires code + data changes |

---

## CRITICAL FINDINGS

### Finding 1: Draft Principle Not Implemented

**Impact:** HIGH

Current system violates scalability principle. Adding new diagnosis requires:
- Modifying `clinical_knowledge_graph.json`
- Adding Propagation Engine rule
- Adding Hypothesis Engine rule
- Adding Question Selection Engine logic

**Scalable systems require:** Diagnosis definition → automatic everything else

### Finding 2: Hypothesis Engine Only Serves 2/12 Diagnoses

**Impact:** HIGH

```python
# hypothesis_engine.py (simplified)
if "uip_pattern" in propagated_nodes:
    return uip_hypothesis
elif "fibrotic_ild_pattern" in propagated_nodes:
    return fibrotic_hypothesis
else:
    return []  # No hypotheses for NSIP, CAP, TB, emphysema, etc.
```

Golden Clinical Test Results: **1/26 PASS (3.8%)**

### Finding 3: Intermediate Layers Missing

**Impact:** MEDIUM

Schema documents 5 syndromes + 10 required observations, but none are implemented:

- ❌ alveolar_inflammatory_syndrome
- ❌ fibrosing_ild_syndrome
- ❌ small_airway_disease_syndrome
- ❌ organizing_pneumonia_pattern_syndrome
- ❌ infectious_bronchiolitis_syndrome
- ❌ 10 required observation nodes

These layers enable goal-directed question selection (essential for avoiding checklist behavior).

### Finding 4: Static Edge Definition

**Impact:** MEDIUM

All 75 edges manually defined as JSON array. No dynamic creation from diagnosis hierarchy.

When edges change (e.g., weight adjustment), requires manual JSON edit + graph reload.

---

## RECOMMENDATION FOR NEXT PHASE

**Before implementing Hypothesis Engine enhancement (ЗАДАЧА №25/26 onwards):**

1. **Implement Draft Builder system** that:
   - Reads diagnosis definitions from data (not hardcoded)
   - Automatically creates syndrome nodes
   - Automatically creates required observation nodes
   - Automatically creates question routing nodes
   - Automatically creates all edges

2. **Implement Hypothesis Engine network-scoring** (per HYPOTHESIS_ENGINE_NETWORK_SCORING.md)
   - Currently: Hypothesis = lookup table (broken for 10/12 diagnoses)
   - Target: Hypothesis = computed from support graphs + active nodes

3. **Implement intermediate layer activation**
   - findings → morphologic_patterns → syndromes → diagnoses
   - Enables multi-hop reasoning (not binary matching)

---

## TECHNICAL DEBT SUMMARY

| Item | Severity | Effort to Fix | Impact |
|---|---|---|---|
| Draft Builder missing | CRITICAL | High | Can't scale beyond manual coding |
| Hypothesis Engine limited | CRITICAL | Medium | 90% of cases return empty |
| Syndrome layer missing | HIGH | Medium | Limits reasoning depth |
| Required observations missing | MEDIUM | Medium | Enables checklist prevention |
| Static edges | MEDIUM | Medium | Limits dynamic learning |

---

## FILES ANALYZED

### Core Modules
- ✅ `src/core/cognitive_core/activation_mapper.py` — Finding text → nodes
- ✅ `src/core/cognitive_core/node_activator.py` — Node state management
- ✅ `src/core/cognitive_core/propagation_engine.py` — Pattern node creation
- ✅ `src/core/cognitive_core/hypothesis_engine.py` — Hypothesis generation
- ✅ `src/core/cognitive_core/question_selection_engine.py` — Question selection

### Knowledge Bases
- ✅ `knowledge/graph/clinical_knowledge_graph.json` — Graph definition (39 nodes, 75 edges)
- ✅ `knowledge/graph/question_bank.json` — Question definitions
- ✅ `knowledge/graph/clinical_knowledge_graph.schema.md` — Documentation

### Tests
- ✅ `tests/golden_cases/clinical_cases.json` — 26 reference cases
- ✅ `tests/golden_cases/validation_runner.py` — Test harness

---

## CONCLUSION

The Draft-based Cognitive Core is a **working but incomplete system**.

**What works:**
- ✅ Clinical findings map to nodes
- ✅ Pattern nodes created dynamically
- ✅ UIP diagnosis correctly identified and questioned
- ✅ Semantic knowledge base ready (46 questions)

**What doesn't work:**
- ❌ No scalable Draft mechanism
- ❌ Only 2/12 diagnoses supported
- ❌ Missing intermediate reasoning layers
- ❌ Requires code changes to add new diagnoses

**Next step:** Implement Draft Builder + Network-Scoring Hypothesis Engine to enable all 12 diagnoses and automated scaling.

---

**Audit completed:** 2026-07-09  
**Auditor:** Claude Code  
**Next phase:** ЗАДАЧА №25 (Implement Network-Scoring Hypothesis Engine using HYPOTHESIS_ENGINE_NETWORK_SCORING.md specification)
