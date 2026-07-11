# Golden Clinical Validation Framework

This directory contains the Golden Clinical Validation Framework for AYRA-RADIOLOGY-CORE's Cognitive Core.

## Purpose

**NOT** to verify that all tests pass yet.

**BUT** to establish clinical quality standards and measure Cognitive Core performance against them.

From this point forward, every enhancement to the Cognitive Core must be validated through this framework.

## Structure

### `clinical_cases.json`

Repository of 26+ reference cases organized into 15 diagnostic categories:

1. **UIP** (Usual Interstitial Pneumonia) — 3 cases
2. **NSIP** (Non-Specific Interstitial Pneumonia) — 2 cases
3. **OP** (Organizing Pneumonia) — 2 cases
4. **HP** (Hypersensitivity Pneumonitis) — 1 case
5. **CAP** (Community-Acquired Pneumonia) — 1 case
6. **Viral Pneumonia** — 1 case
7. **TB** (Tuberculosis) — 1 case
8. **Solid Nodules** — 2 cases
9. **Subsolid Nodules** — 2 cases
10. **Emphysema** — 2 cases
11. **Air Trapping** — 1 case
12. **Tree in Bud** — 1 case
13. **Consolidation** — 2 cases
14. **Cavitation** — 2 cases
15. **Pleural Pathology** — 2 cases

Each case defines:
- Input findings (raw clinical text)
- Expected activated nodes
- Expected propagated patterns
- Expected hypothesis
- Expected next question target
- Clinical confidence score

### `validation_runner.py`

Automated test harness that:

1. Loads all cases from `clinical_cases.json`
2. Runs each case through the full Cognitive Core pipeline
3. Validates each module's output:
   - Module 1: Activation Mapper
   - Module 2: Node Activator
   - Module 3: Propagation Engine
   - Module 4: Hypothesis Engine
   - Module 5: Question Selection Engine
4. Compares actual output to expected output
5. Generates JSON report with PASS/FAIL for each case
6. Summarizes results by category

### `validation_report.json`

Generated output containing:
- Overall status (PRODUCTION_READY / REVIEW_REQUIRED / BLOCKED)
- Pass/fail statistics
- Results by category
- Detailed error analysis for each failed case

## Running Validation

```bash
python3 tests/golden_cases/validation_runner.py
```

Output:
- Console report with case-by-case results
- `validation_report.json` with full details

## Current Status

**Baseline Assessment (Initial Run):**
- Total cases: 26
- Passed: 1 (3%)
- Failed: 25 (97%)
- Status: BLOCKED

**Key Gaps Identified:**

1. **Activation Mapper Coverage**
   - Missing mappings for many clinical terms:
     - emphysema (эмфизема)
     - cavitation (кавитация) 
     - pleural_effusion (плевральный выпот)
     - tree_in_bud (дерево на почке)
     - architectural_distortion (архитектурная деформация)
     - air_bronchogram (воздушная бронхограмма)
     - atelectasis (ателектаз)
     - and more

2. **Question Selection Engine Scope**
   - Currently only handles UIP pattern hypotheses
   - Needs to handle non-ILD patterns (CAP, viral, TB, nodules, etc.)
   - Needs to provide next questions for cases without fibrosis

3. **Test Case Data Structure**
   - Some expected nodes may need refinement based on actual linguistic variance

## Mandatory Quality Gate

**From this session forward**, all Cognitive Core enhancements must:

1. Not decrease pass rate on existing cases
2. Increase pass rate by fixing identified gaps
3. Include new test cases for new features
4. Run validation suite before considering work complete

## How to Use This Framework

### For Bug Fixes

```bash
# Run baseline
python3 validation_runner.py > baseline.txt

# Apply fix
# (modify src/core/cognitive_core/*.py)

# Verify fix improves results
python3 validation_runner.py > after_fix.txt

# Compare
diff baseline.txt after_fix.txt
```

### For New Features

1. Add test cases to `clinical_cases.json` for the new feature
2. Implement feature in Cognitive Core
3. Run validation suite
4. Iterate until those cases pass

### For Regression Testing

Before merging changes:

```bash
python3 validation_runner.py

# Verify:
# - Pass rate >= previous baseline
# - No new failures
# - Report status != BLOCKED
```

## Medical Context

Each case is clinically authentic:

- **UIP cases** test fibrosis pattern recognition with varying evidence
- **NSIP cases** test distinction from UIP with minimal fibrosis markers  
- **OP cases** test organizing pneumonia with consolidation + airway distribution
- **Infectious cases** test focal consolidation without chronic patterns
- **Nodule cases** test finding type distinction (solid vs subsolid)
- **Emphysema cases** test obstructive disease patterns
- **Pleural cases** test secondary findings with primary pathology

Clinical confidence scores (0.50–0.95) reflect diagnostic certainty.

## Next Steps

1. **Expand Activation Mapper** to recognize all missing node types
2. **Extend Question Selection Engine** beyond UIP pattern questions
3. **Validate each module independently** (not just end-to-end)
4. **Increase pass rate systematically** category by category
5. **Document clinical rationale** for each expected output in validation framework

---

**Framework Status:** ✅ Operational  
**Quality Gate:** ✅ In Effect  
**Mandatory Validation:** ✅ Required for all future enhancements
