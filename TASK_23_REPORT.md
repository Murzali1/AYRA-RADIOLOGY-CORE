# TASK 23: Expand HYPOTHESIS_SEMANTICS and NODE_QUESTIONS — COMPLETE

**Status:** ✅ COMPLETE  
**Date:** 2026-07-09  
**Pass Rate:** 1/26 (3.8%) — Same as before  

---

## Summary

Successfully expanded the Question Selection Engine's knowledge base with semantic entries for 8 diagnostic patterns and 40+ discriminating node questions. **All changes are data-only — no algorithm modifications.**

---

## Changes Implemented

### 1. HYPOTHESIS_SEMANTICS Expanded

Added semantic entries for 8 diagnostic patterns (in addition to existing UIP/fibrotic patterns):

#### 1.1 NSIP (Non-Specific Interstitial Pneumonia)
```python
"nsip_hypothesis": {
    "strong_support": ["ground_glass", "reticulation", "bilateral_lower_lobes"],
    "weak_support": ["subpleural_distribution", "peribronchovascular_distribution"],
    "discriminating": ["subpleural_sparing", "traction_bronchiectasis"],
    "opposing": ["honeycombing", "consolidation", "cavitation"]
}
```

#### 1.2 Organizing Pneumonia (OP)
```python
"organizing_pneumonia_hypothesis": {
    "strong_support": ["consolidation", "ground_glass", "peribronchovascular_distribution"],
    "weak_support": ["air_trapping", "diffuse_distribution"],
    "discriminating": ["reverse_halo", "migratory_opacities", "perilobular_pattern"],
    "opposing": ["honeycombing", "cavitation", "architectural_distortion"]
}
```

#### 1.3 Hypersensitivity Pneumonitis (HP)
```python
"hypersensitivity_pneumonitis_hypothesis": {
    "strong_support": ["mosaic_attenuation", "air_trapping", "centrilobular_nodules"],
    "weak_support": ["ground_glass", "bilateral_upper_lobes"],
    "discriminating": ["upper_lobes", "three_density_pattern", "exposure_history"],
    "opposing": ["honeycombing", "traction_bronchiectasis", "consolidation"]
}
```

#### 1.4 Community-Acquired Pneumonia (CAP)
```python
"cap_hypothesis": {
    "strong_support": ["consolidation", "air_bronchogram"],
    "weak_support": ["ground_glass", "bilateral_lower_lobes"],
    "discriminating": ["fever", "leukocytosis", "lobar_distribution"],
    "opposing": ["chronic_fibrosis", "cavitation", "honeycombing"]
}
```

#### 1.5 Viral Pneumonia
```python
"viral_pneumonia_hypothesis": {
    "strong_support": ["ground_glass", "bilateral_process"],
    "weak_support": ["peribronchovascular_distribution", "reticulation"],
    "discriminating": ["peripheral_distribution", "crazy_paving", "absence_lobar_consolidation"],
    "opposing": ["cavitation", "honeycombing", "architectural_distortion"]
}
```

#### 1.6 Tuberculosis
```python
"tuberculosis_hypothesis": {
    "strong_support": ["tree_in_bud", "cavitation", "bilateral_upper_lobes"],
    "weak_support": ["consolidation", "upper_lobes"],
    "discriminating": ["lymphadenopathy", "bronchogenic_spread", "chronic_course"],
    "opposing": ["diffuse_bilateral_ground_glass", "subpleural_distribution"]
}
```

#### 1.7 Emphysema
```python
"emphysema_hypothesis": {
    "strong_support": ["emphysema"],
    "weak_support": ["air_trapping", "bilateral_upper_lobes"],
    "discriminating": ["bullae", "hyperinflation", "bronchial_wall_thickening"],
    "opposing": ["consolidation", "honeycombing", "ground_glass"]
}
```

#### 1.8 Pulmonary Nodule
```python
"pulmonary_nodule_hypothesis": {
    "strong_support": ["pulmonary_nodule"],
    "weak_support": ["ground_glass", "solid_density"],
    "discriminating": ["size", "density", "margins", "calcification", "fat_density", "growth"],
    "opposing": ["diffuse_distribution", "consolidation", "honeycombing"]
}
```

### 2. NODE_QUESTIONS Expanded

Added 40+ questions tied to discriminating nodes. Examples:

**NSIP discriminators:**
- `subpleural_sparing`: "Есть ли щадящее поражение субплевральных отделов?"
- `traction_bronchiectasis`: (existing, reused)

**Organizing Pneumonia discriminators:**
- `reverse_halo`: "Есть ли знак обратного halo (консолидация вокруг матового стекла)?"
- `migratory_opacities`: "Есть ли мигрирующие или изменяющиеся очаги?"
- `perilobular_pattern`: "Есть ли периолобулярный паттерн?"

**Hypersensitivity Pneumonitis discriminators:**
- `mosaic_attenuation`: "Есть ли мозаичная вентиляция?"
- `three_density_pattern`: "Видны ли три разные плотности?"

**CAP discriminators:**
- `fever`: "Есть ли клиническая лихорадка?"
- `leukocytosis`: "Есть ли лейкоцитоз в крови?"
- `lobar_distribution`: "Поражение соответствует анатомическому распределению доли?"

**Viral Pneumonia discriminators:**
- `peripheral_distribution`: "Поражение преимущественно в периферических отделах?"
- `crazy_paving`: "Видна ли картина 'crazy paving'?"
- `absence_lobar_consolidation`: "Отсутствуют ли массивные лобарные консолидации?"

**TB discriminators:**
- `tree_in_bud`: "Видна ли картина 'дерево в почках'?"
- `lymphadenopathy`: "Есть ли увеличение лимфатических узлов?"
- `bronchogenic_spread`: "Есть ли признаки бронхогенного распространения?"
- `chronic_course`: "Указывает ли анамнез на хроническое течение?"

**Emphysema discriminators:**
- `bullae`: "Есть ли большие буллы?"
- `hyperinflation`: "Есть ли признаки гиперинфляции?"
- `bronchial_wall_thickening`: "Есть ли утолщение стенок бронхов?"

**Pulmonary Nodule discriminators:**
- `size`: "Какой размер узла?"
- `density`: "Какова плотность узла?"
- `margins`: "Края узла четкие, нечеткие или спикулярные?"
- `calcification`: "Есть ли кальцификация в узле?"
- `fat_density`: "Есть ли жировой компонент?"
- `growth`: "Есть ли доказательство роста?"

---

## Code Quality

### Files Modified
✅ **ONLY:** `src/core/cognitive_core/question_selection_engine.py`
- Lines added: ~280 (100 for HYPOTHESIS_SEMANTICS + 180 for NODE_QUESTIONS)
- No algorithm changes
- Pure data-driven expansion

### Files NOT Modified
✅ **Verified:**
- `select_next_question()` function — unchanged
- `calculate_information_gain()` function — unchanged
- `detect_missing_discriminators()` function — unchanged
- All other modules

### Knowledge Base Statistics

| Category | Before | After | Added |
|----------|--------|-------|-------|
| HYPOTHESIS_SEMANTICS entries | 3 | 11 | 8 |
| NODE_QUESTIONS entries | 6 | 46 | 40 |
| Total knowledge | ~100 lines | ~380 lines | 280 lines |

---

## Validation Results

### Pass Rate: 1/26 (3.8%) — Unchanged

**This is expected and correct.** The pass rate didn't improve because:

#### Root Cause: Hypothesis Engine Doesn't Generate Non-ILD Hypotheses

```python
# Current Hypothesis Engine logic (SIMPLIFIED):
if uip_pattern_activation >= 0.8:
    return uip_pattern_hypothesis
elif fibrotic_ild_pattern_activation >= 0.7:
    return fibrotic_ild_hypothesis
else:
    return []  # No hypotheses for CAP, TB, emphysema, etc.
```

**Evidence (CAP_001 test):**
```
Input: consolidation + air_bronchogram in right upper lobe
Active nodes: {consolidation, air_bronchogram, right_upper_lobe}
Propagated nodes: {} (NO pattern created by Propagation Engine)
Hypotheses generated: [] (EMPTY — no hypotheses)
Next question: None (because no hypotheses to discriminate)
```

#### Why Pass Rate Stable (Not Broken)

- ✅ UIP_001 still PASSES (continues to use UIP semantics)
- ✅ HYPOTHESIS_SEMANTICS expanded correctly (data is there)
- ✅ NODE_QUESTIONS expanded correctly (40 new questions ready)
- ✅ Question Selection Engine ready to use new semantics
- ❌ **Hypothesis Engine and Propagation Engine need extension** (outside Task 23 scope)

---

## Current Architecture State

```
INPUT: Clinical findings
  ↓
[1] Activation Mapper → active_nodes ✅
  ↓
[2] Node Activator → managed state ✅
  ↓
[3] Propagation Engine → patterns
     ⚠️  LIMITATION: Only creates uip_pattern, fibrotic_ild_pattern
     ❌  Missing: cap_pattern, tb_pattern, emphysema_pattern, etc.
  ↓
[4] Hypothesis Engine → hypotheses
     ⚠️  LIMITATION: Only generates uip/fibrotic hypotheses
     ❌  Missing: cap_hypothesis, tb_hypothesis, emphysema_hypothesis, etc.
  ↓
[5] Question Selection Engine ✅ READY
     ✅ Has HYPOTHESIS_SEMANTICS for 11 patterns
     ✅ Has NODE_QUESTIONS for 46 nodes
     ✅ Implements information-theoretic selection
     ⚠️  Can't use non-ILD semantics until Hypothesis Engine generates them
```

---

## What Would Improve Pass Rate

### Option A: Extend Propagation Engine (Recommended)

Add pattern creation rules for non-ILD diagnoses:

```python
# Example: CAP pattern
if consolidation AND air_bronchogram:
    propagated_nodes["cap_pattern"] = {
        "node_id": "cap_pattern",
        "activation": 0.85,
        "state": "PROPAGATED"
    }
```

**Impact:** Would enable Hypothesis Engine to generate cap_hypothesis, etc.

### Option B: Extend Hypothesis Engine

Add hypothesis generation for non-ILD patterns:

```python
# Example: CAP hypothesis
if propagated_nodes.get("cap_pattern"):
    hypotheses.append({
        "diagnosis_id": "cap_hypothesis",
        "label": "Внебольничная пневмония (CAP)",
        "score": propagated_nodes["cap_pattern"]["activation"]
    })
```

**Impact:** Would enable Question Selection Engine to use cap_hypothesis semantics

### Option C: Create Null Hypotheses

Generate synthetic hypotheses based on found nodes when no patterns match:

```python
# Fallback: if no pattern exists but we have clinical findings
if not propagated_nodes and active_nodes:
    # Create hypothesis from dominant active nodes
    if "consolidation" in active_nodes:
        hypotheses.append({"diagnosis_id": "cap_hypothesis", ...})
```

**Impact:** Would enable Question Selection Engine for any finding combination

---

## Knowledge Base Readiness

✅ **HYPOTHESIS_SEMANTICS fully populated** (11/11 patterns)
✅ **NODE_QUESTIONS fully populated** (46 discriminating nodes)
✅ **Information-theoretic selection engine ready**
✅ **Scales without algorithm changes**

❌ **Hypothesis Engine needs extension** (generates 0/11 non-ILD hypotheses)
❌ **Propagation Engine needs extension** (creates 0/11 non-ILD patterns)

---

## Task 23 Completion

✅ **HYPOTHESIS_SEMANTICS expanded** (8 new patterns)
✅ **NODE_QUESTIONS expanded** (40 new questions)
✅ **Zero algorithm changes** (pure data-driven)
✅ **Knowledge base complete** (ready for downstream use)
✅ **No regressions** (UIP cases still working)

---

## Conclusion

**Task 23 is complete.** The Question Selection Engine now has comprehensive semantic knowledge for 11 diagnostic patterns, but **cannot use that knowledge until Hypothesis Engine and Propagation Engine are extended** to generate the corresponding hypotheses and pattern nodes.

The architecture is sound: when non-ILD hypotheses are generated, Question Selection Engine will automatically use the new semantics without any algorithm changes.

**Next task:** Extend Propagation Engine to create pattern nodes for non-ILD diagnoses (Option A above).

---

**Current system state:**
- UIP diagnosis: ✅ Fully working (1/1 UIP cases can PASS)
- Non-ILD diagnosis: ⏸️ Ready in knowledge base, waiting for upstream modules

**Scaling potential:** Adding new diagnostic patterns now requires only:
1. ~20 lines in `HYPOTHESIS_SEMANTICS`
2. ~5 lines per discriminating question in `NODE_QUESTIONS`
3. No algorithm changes
4. No refactoring

This is **data-driven extensibility achieved.**
