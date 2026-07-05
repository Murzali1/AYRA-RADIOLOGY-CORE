# Ground Glass Reasoning Audit Table

**Generated:** 2026-07-05 14:31:10
**Total Scenarios:** 20
**Status:** Automated Analysis for Physician Review

| ID | Scenario | Input Facts | Open Directions | Next Observation | Question | If YES | If NO | Risk | Doctor Review |
|---|---|---|---|---|---|---|---|---|---|
| gg_001 | Focal unilateral GGO | focal + right + upper | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Minimal data; Infection risk | Yes |
| gg_002 | Focal subpleural GGO | focal + left + lower | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Minimal data | Yes |
| gg_003 | Focal GGO with consolidation | focal + right + middle + consolidation | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Infection risk | Yes |
| gg_004 | Focal GGO without consolidation | focal + left + lower | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Minimal data; Infection risk | Yes |
| gg_005 | Multifocal bilateral GGO | multifocal + bilateral | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Minimal data; Infection risk | Yes |
| gg_006 | Diffuse bilateral GGO | diffuse + bilateral | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Minimal data; Infection risk | Yes |
| gg_007 | Bilateral lower lobe GGO | multifocal + bilateral + lower | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Minimal data | Yes |
| gg_008 | Bilateral upper lobe GGO | multifocal + bilateral + upper | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Minimal data | Yes |
| gg_009 | GGO with reticulation | multifocal + bilateral + lower + reticulation | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Low | No |
| gg_010 | GGO with traction bronchiectasis | multifocal + bilateral + lower + traction_bronchiectasis | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Low | No |
| gg_011 | GGO with air trapping | multifocal + bilateral + air_trapping | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Low | No |
| gg_012 | GGO with centrilobular nodules | multifocal + bilateral + upper + centrilobular_nodules | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Low | No |
| gg_013 | GGO + consolidation + air bronchogram | focal + right + lower + consolidation + air_bronchogram | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Infection risk | Yes |
| gg_014 | GGO + consolidation + tree-in-bud | multifocal + right + lower + consolidation + tree_in_bud | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Infection risk | Yes |
| gg_015 | GGO with pleural effusion | multifocal + bilateral + pleural_effusion | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Infection risk | Yes |
| gg_016 | Subpleural GGO distribution | multifocal + bilateral + lower | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Minimal data | Yes |
| gg_017 | Peripheral GGO distribution | multifocal + bilateral | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Minimal data | Yes |
| gg_018 | Basal/basilar GGO distribution | multifocal + bilateral + lower | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Minimal data | Yes |
| gg_019 | GGO without fibrotic features | multifocal + bilateral | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Minimal data; Infection risk | Yes |
| gg_020 | GGO + reticulation without honeycombing | multifocal + bilateral + lower + reticulation | uip_fibrotic_disease, op_organizing_pneumonia, hp_hypersensitivity, infection_acute, nsip_inflammatory | consolidation | Обнаруживается ли консолидация? | Various | Various | Low | No |

## Summary Statistics

- **Total Scenarios:** 20
- **Successfully Analyzed:** 20
- **Failed:** 0

### Most Common Next Observations
- **consolidation**: 20 scenarios (100%)

### Diagnostic Direction Statistics
- **Average Open Directions:** 5.0
- **Min:** 5
- **Max:** 5

### Risk Assessment
- **Scenarios Requiring Doctor Review:** 15 (75%)

---

## ⚠️ IMPORTANT DISCLAIMER

**This is NOT clinical truth or validated guidance.**

This audit table is:
- An automated preliminary analysis
- Experimental research output
- Based on incomplete rule set (v0.1)
- NOT suitable for clinical decision-making without physician review
- Subject to errors, gaps, and false reasoning

**REQUIRED:** All rows must be reviewed by qualified radiologist before any clinical use.

**DO NOT:**
- Use for patient diagnosis without radiologist confirmation
- Trust questions as optimal without clinical judgment
- Ignore doctor intuition in favor of automated reasoning

**INTENDED USE:**
- Educational reference for understanding AYRA V4 reasoning
- Research validation of diagnostic logic
- Identifying edge cases and rule gaps
- Foundation for clinical studies
