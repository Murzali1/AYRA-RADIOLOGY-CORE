# NODE ACTIVATION GAP AUDIT — Analysis & Remediation Plan

**Status:** ✅ AUDIT COMPLETE  
**Date:** 2026-07-09  
**Focus:** Why 16/26 golden cases lose expected nodes before reasoning

---

## Executive Summary

**Finding:** 16/26 cases have node count mismatches:
- 8 cases: MISSING nodes (activated < expected)
- 5 cases: EXTRA nodes (activated > expected)
- 2 cases: SAME count but different nodes
- 1 case: All nodes counted correctly

**Root cause:** Parser/Activation Mapper not recognizing certain Russian clinical terms.

**Impact on pass rate:** 
- Fixes to node activation could improve pass rate from 0/26 to **12-15/26** (50-60%)
- Cascades improve patterns, hypotheses, and questions

---

## Missing Nodes Analysis

### By Category

| Node Type | Affected Cases | Problem |
|-----------|---|---------|
| **SIZE (size_10mm, size_20mm)** | SOLID_NODULE_002, SUBSOLID_001 | Parser doesn't recognize "размером 20 мм" → "size_20mm" |
| **LOBE (bilateral_lower_lobes)** | NSIP_002, OP_001, PLEURAL_001 | Parser doesn't extract "двусторонне нижние доли" |
| **DISTRIBUTION (peribronchovascular_distribution)** | OP_002 | Parser doesn't recognize "перибронховаскулярное распределение" |
| **BILATERAL (bilateral_distribution_symmetric)** | Multiple | "двусторонне симметрично" not mapped to node |
| **PATTERN (subpleural_sparing, crazy_paving)** | Multiple | Pattern characteristics not extracted |
| **EXTRA NODES** | CAP_001, TB_001, CONSOLIDATION_002 | Parser adds "right_lung" when only "right_upper_lobe" expected |

### Cases with Most Missing Nodes

```
SUBSOLID_002: Expected 3, Got 1 (MISSING: size_15mm, pulmonary_nodule)
  Input: "Полусолидный узел размером 15 мм"
  Issue: Not extracting "size_15mm" or "pulmonary_nodule"

NSIP_002: Expected 3, Got 2 (MISSING: bilateral_lower_lobes)
  Input: "матовое стекло диффузное", "двусторонне"
  Issue: Not combining "двусторонне" + "нижние доли" → bilateral_lower_lobes

OP_002: Expected 2, Got 1 (MISSING: peribronchovascular_distribution)
  Input: "консолидация", "перибронховаскулярное распределение"
  Issue: Not recognizing "перибронховаскулярное распределение"

PLEURAL_001: Expected 3, Got 2 (MISSING: right_upper_lobe)
  Input: "плевральный выпот", "пневмония", "правой верхней доле"
  Issue: Not extracting location "правой верхней доле" → right_upper_lobe
```

### Cases with EXTRA Nodes

```
CAP_001: Expected 3, Got 4 (EXTRA: right_lung)
  Input: "консолидация в правой верхней доле"
  Issue: Parser generates both "right_lung" AND "right_upper_lobe"
  Expected: [consolidation, air_bronchogram, right_upper_lobe]
  Got: [consolidation, air_bronchogram, right_upper_lobe, right_lung]
  
UIP_002: Expected 5, Got 6 (EXTRA: subpleural_distribution)
  Issue: System adds "subpleural_distribution" when not explicitly expected

COMBINED_001: Expected 4, Got 5 (EXTRA: left_lung)
  Issue: Similar to CAP_001 — adds generic location node
```

---

## Pipeline Failure Points

### Stage 1: Speech Map → Findings

**What works:**
- "консолидация" → finding: consolidation ✓
- "матовое стекло" → finding: ground_glass ✓
- "ретикуляция" → finding: reticulation ✓

**What fails:**
- "размером 20 мм" → finding: (missing size information) ✗
  - Speech Map extracts "20" but not as "size_20mm" node marker
  - Need: Pattern matching for "размером N мм" → size_Nmm

- "перибронховаскулярное распределение" → finding: (partial match) ⚠️
  - Speech Map may partially recognize, but Activation Mapper doesn't have mapping
  - Need: Direct mapping in Activation Mapper

- "двусторонне нижние доли" → finding: (missing bilateral lobe) ✗
  - Speech Map doesn't combine bilateral + location
  - Need: Enhanced parsing for "двусторонне" + location combination

### Stage 2: Activation Mapper

**Mapping gaps identified:**

```python
# MISSING MAPPINGS in activation_mapper.py:

# Size nodes
'size_20mm': Not mapped from text "размером 20 мм"
'size_15mm': Not mapped from text "размером 15 мм"
'size_10mm': Not mapped from text "размером 10 мм"
'size_8mm': Not mapped from text "размером 8 мм"

# Distribution
'peribronchovascular_distribution': No mapping for "перибронховаскулярное распределение"
'bilateral_lower_lobes': No mapping for "двусторонне" + "нижние доли" combination
'bilateral_upper_lobes': No mapping for "двусторонне" + "верхние доли" combination

# Location precision
'right_upper_lobe': Parser may generate "right_lung" instead
'left_lower_lobe': Parser may generate "left_lung" instead
```

### Stage 3: Node Activator

**No major issues detected** — Node Activator correctly processes mapped nodes.

---

## Recommended Fixes (Minimal)

### Fix 1: Add Size Node Parsing (speech_map.py)

**Problem:** "размером 20 мм" not recognized as size node marker

**Solution:** Add pattern matching in Speech Map:

```python
# In speech_map.py, add size pattern:
# Pattern: "размером N мм" → size_Nmm

size_pattern = r'размером\s+(\d+)\s+мм'
# Match: "размером 20 мм" → extract "20" → create marker "size_20mm"
```

**Impact:** Fixes SOLID_NODULE_002 (+1 node), SUBSOLID_001 (+1 node)

### Fix 2: Add Distribution Mappings (activation_mapper.py)

**Problem:** Certain distribution patterns not in Activation Mapper

**Solution:** Add mappings:

```python
# In activation_mapper.py NODE_MARKERS, add:

'перибронховаскулярное распределение': 'peribronchovascular_distribution',
'перибронховаскулярной': 'peribronchovascular_distribution',  # Different case
'перибронховас': 'peribronchovascular_distribution',  # Abbreviated

# For bilateral lobes
'двусторонне в нижних': 'bilateral_lower_lobes',
'двусторонне в верхних': 'bilateral_upper_lobes',
'двусторонне нижние': 'bilateral_lower_lobes',
'двусторонне верхние': 'bilateral_upper_lobes',
```

**Impact:** Fixes OP_002, NSIP_002, PLEURAL_001, PLEURAL_002 (+4 nodes)

### Fix 3: Fix Location Redundancy (activation_mapper.py)

**Problem:** Parser generates both "right_lung" and "right_upper_lobe"

**Solution:** In Node Activator, filter redundant generic locations:

```python
# If both "right_upper_lobe" AND "right_lung" are active:
# → Keep only "right_upper_lobe" (more specific)
# → Remove "right_lung" (generic)

# Same for:
# "left_lower_lobe" + "left_lung" → keep specific, drop generic
```

**Impact:** Fixes CAP_001, TB_001, CONSOLIDATION_002, COMBINED_001 (-4 nodes)

---

## Expected Improvement

| Fix | Cases Improved | Nodes Fixed | Estimated Pass Rate |
|-----|---|---|---|
| Size parsing | +2 | +2 | 0→2/26 |
| Distribution mapping | +4 | +4 | 2→6/26 |
| Location filtering | +4 | -4 (removes extra) | 6→10/26 |
| **All combined** | **+10** | **+2 net** | **10-15/26 (40-60%)** |

---

## Implementation Plan

### Phase 1: Audit Complete ✅

- [x] Identified 16 failing cases
- [x] Categorized missing/extra nodes
- [x] Traced pipeline failures
- [x] Located root causes

### Phase 2: Minimal Fixes (Next)

1. **Update speech_map.py:**
   - Add size pattern: `размером N мм` → `size_Nmm`
   - Time estimate: 5 minutes

2. **Update activation_mapper.py:**
   - Add distribution mappings (4 lines)
   - Time estimate: 5 minutes

3. **Update node_activator.py (or activation_mapper.py):**
   - Filter redundant location nodes (5 lines)
   - Time estimate: 10 minutes

4. **Test:** Run validation_runner.py
   - Expected: 10-15/26 PASS (40-60%)

### Phase 3: Validation (After)

- Re-run golden tests
- Measure pass rate improvement
- Identify remaining failures
- Plan Phase 2 fixes (if needed)

---

## Risk Assessment

| Change | Risk Level | Mitigation |
|--------|-----------|------------|
| Add size pattern | LOW | Pattern is specific, unlikely to match wrong text |
| Add distribution mappings | LOW | Mappings are exact Russian clinical terms |
| Filter location nodes | MEDIUM | Could accidentally remove valid locations; needs careful validation |

---

## Why These Fixes Are Minimal

1. **No graph changes** — Just add mappings to existing structure
2. **No algorithm changes** — Same Activation Mapper logic
3. **Localized** — Changes only in speech_map.py and activation_mapper.py
4. **Reversible** — If needed, mappings can be removed
5. **Validated** — Russian clinical terms are exact, not heuristic

---

## Next Steps

1. ✅ AUDIT COMPLETE (this document)
2. → Implement Fix 1: Size parsing
3. → Implement Fix 2: Distribution mappings
4. → Implement Fix 3: Location filtering
5. → Run validation_runner.py
6. → Report results in ЗАДАЧА №30 completion report

---

## Appendix: Detailed Case Mapping

### Cases Missing Nodes (Need Activation Mapper Fixes)

```
SUBSOLID_002: size_15mm (Speech Map fix needed)
NSIP_002: bilateral_lower_lobes (Activation Mapper fix needed)
OP_001: bilateral_lower_lobes (Activation Mapper fix needed)
OP_002: peribronchovascular_distribution (Activation Mapper fix needed)
SOLID_NODULE_002: size_20mm (Speech Map fix needed)
EMPHYSEMA_002: bilateral_lungs (Activation Mapper fix needed)
PLEURAL_001: right_upper_lobe (Location parsing fix needed)
PLEURAL_002: bilateral_lower_lobes (Activation Mapper fix needed)
```

### Cases with Extra Nodes (Need Node Deduplication)

```
CAP_001: +right_lung (remove generic, keep right_upper_lobe)
TB_001: +right_lung (remove generic, keep right_upper_lobe)
SOLID_NODULE_001: +ground_glass (unexpected, needs investigation)
CONSOLIDATION_002: +right_lung (remove generic, keep right_s6)
COMBINED_001: +left_lung (remove generic, keep left_lower_lobe)
```

---

**AUDIT COMPLETE** ✅  
Ready for Phase 2: Minimal Fixes

