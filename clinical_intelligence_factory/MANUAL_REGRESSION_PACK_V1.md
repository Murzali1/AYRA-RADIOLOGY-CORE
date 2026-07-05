# PHASE 11: Manual Clinical Regression Pack v1.0

**Purpose:** Golden test set for AYRA v1.0 architecture validation

**Scope:** 30 manual clinical scenarios across three patterns

**Date:** 2026-07-05

**Status:** Framework definition (scenarios pending manual radiologist validation)

---

## Philosophy

This pack is NOT automated testing.

This pack is **manual radiologist validation** of whether AYRA's evidence network makes clinically sensible next-question choices.

Each scenario represents:
1. What the radiologist sees (imaging findings)
2. What AYRA knows (activated nodes)
3. What AYRA should ask next (evidence gap selection by network impact)
4. What AYRA should NOT ask (clinically irrelevant questions)

---

## Validation Method

For each scenario, a radiologist performs:

1. **Setup**
   - Enter scenario findings (known_nodes)
   - Run /analyze through AYRA system

2. **Observation**
   - Capture: What question does AYRA ask?
   - Expected: Does it match expected_next_question_targets?
   - Forbidden: Does it avoid forbidden_question_targets?

3. **Verdict**
   - PASS: Question is clinically appropriate
   - FAIL: Question is checklist, irrelevant, or dangerous
   - BLOCKED: Technical issue (cannot run scenario)

4. **Report**
   - Scenario ID
   - Finding
   - Actual question asked
   - Expected question(s)
   - Radiologist clinical assessment
   - Verdict

---

## Scenario Structure

```json
{
  "scenario_id": "TIB_001",
  "pattern": "tree_in_bud",
  "priority": "critical|high|medium",
  "status": "pending_manual_validation",
  
  "imaging_findings": {
    "description_ru": "Clinical description"
  },
  
  "known_nodes": [
    "tree_in_bud",
    "upper_lobe_distribution",
    "bilateral"
  ],
  
  "activated_contexts": [
    "infectious_context",
    "respiratory_bronchiolitis_context"
  ],
  
  "expected_next_question_targets": [
    "cavitation",
    "lymphadenopathy"
  ],
  
  "forbidden_question_targets": [
    "honeycombing",
    "traction_bronchiectasis",
    "fibrotic_ild_syndrome"
  ],
  
  "clinical_reason_ru": "Tree-in-bud + upper lobe = TB likely. Next question must discriminate TB (cavitation, lymphadenopathy) from other infections. Fibrosis markers contraindicated.",
  
  "clinical_logic_ru": {
    "why_expected": "Cavitation is high-specificity TB marker; lymphadenopathy typical TB finding",
    "why_forbidden": "Honeycombing + tree-in-bud = contradiction; fibrosis incompatible with acute infection"
  }
}
```

---

## Test Execution Workflow

### Phase 11 Completion
- ✅ Create regression pack (JSON + documentation)
- ✅ Define all 30 scenarios
- ✅ Specify expected/forbidden question targets

### Phase 12 (Future)
- ⏳ Manual radiologist execution
- ⏳ Run each scenario through live AYRA system
- ⏳ Capture actual question asked
- ⏳ Compare against expected_next_question_targets
- ⏳ Record verdicts (PASS/FAIL/BLOCKED)

### Phase 13 (Future)
- ⏳ Root cause analysis (if failures)
- ⏳ Edge weight refinement (if network impact wrong)
- ⏳ Question bank audits (if checklist behavior)

---

## Pattern-Specific Guidance

### Tree-in-Bud Scenarios (10)

**Clinical Focus:**
- Infection pathway discrimination
- TB vs acute bronchiolitis vs atypical infection
- Upper lobe predilection of TB
- Cavitation and lymphadenopathy as TB markers

**Expected Question Targets:**
- cavitation (TB specificity)
- lymphadenopathy (TB epidemiology)
- upper_lobe_distribution (already known, but validate)
- upper_lobe_cavitation (if cavitation + upper_lobe → TB highly likely)

**Forbidden Question Targets:**
- honeycombing (contradicts acute infection)
- traction_bronchiectasis (indicates fibrosis, not infection)
- air_trapping (indicates HP/small airway, not TB)
- subpleural_distribution (tree-in-bud centrilobular, not subpleural)

**Scenarios Vary By:**
- Cavitation present/absent
- Lymphadenopathy present/absent
- Bilateral vs unilateral
- Upper lobe only vs multiple locations

---

### Reticulation Scenarios (10)

**Clinical Focus:**
- Fibrotic disease discrimination
- UIP vs NSIP vs HP
- Distribution patterns (subpleural-basal vs sparing)
- Air trapping as HP indicator

**Expected Question Targets:**
- honeycombing (most specific for UIP)
- traction_bronchiectasis (fibrotic marker)
- subpleural_distribution (UIP hallmark)
- basal_predominance (UIP typical)
- air_trapping (HP indicator)

**Forbidden Question Targets:**
- tree_in_bud (indicates infection, not fibrosis)
- cavitation (indicates infection/TB, not fibrosis)
- consolidation (suggests acute OP/infection)
- upper_lobe_distribution (UIP typically lower lobes)

**Scenarios Vary By:**
- Honeycombing present/absent
- Traction present/absent
- Distribution (subpleural-basal vs apical-sparing)
- Air trapping (present vs absent)
- Bilateral distribution

---

### Ground Glass Scenarios (10)

**Clinical Focus:**
- Multi-pattern differentiation (OP vs infection vs edema vs early neoplasm vs ILD)
- Safety: must-not-miss malignancy in focal GGO
- Consolidation as discriminator
- Air bronchogram pattern

**Expected Question Targets:**
- consolidation (OP vs pure GGO vs hemorrhage)
- air_bronchogram (OP > infection vs ILD)
- distribution (peripheral → OP; subpleural → ILD)
- tree_in_bud (infection marker)
- solid_component (malignancy marker)

**Safety Question Targets (HIGH PRIORITY):**
- malignancy_risk (focal ground glass → adenocarcinoma)
- solid_component_assessment (risk stratification)

**Forbidden Question Targets:**
- honeycombing (not supported by isolated GGO)
- cavitation (no evidence of infection/TB yet)
- subpleural (not confirmed until distribution known)

**Scenarios Vary By:**
- Focal vs multifocal vs diffuse
- Consolidation present/absent
- Tree-in-bud present/absent
- Solid component present/absent
- Unilateral vs bilateral

---

## Scoring Criteria for Phase 12 Validation

For each scenario:

```
PASS Criteria:
  ✅ System asked ONE question from expected_next_question_targets
  ✅ Question has high clinical discriminative value
  ✅ NO questions from forbidden_question_targets
  ✅ Question targets unknown evidence node (network impact > 0)

FAIL Criteria:
  ❌ System asked checklist question (DV = 0)
  ❌ System asked from forbidden_question_targets
  ❌ System asked already-known node (network impact = 0)
  ❌ System cycled back to same question
  ❌ System asked unrelated question

BLOCKED Criteria:
  🔒 System did not respond (/analyze timeout)
  🔒 Question bank missing question for target node
  🔒 Technical error in scenario setup
```

---

## Regression Success Metrics

**Phase 12 Expected Results:**

```
Total Scenarios: 30
Expected PASS: 28-30 (93-100%)
Acceptable FAIL: 0-2 (0-7% — edge weight refinements)
Unacceptable FAIL: 3+ (>10% — design issue)
```

**If PASS ≥ 28/30:**
- Architecture validated
- Ready for clinical deployment
- Minor weight refinements only

**If PASS < 28/30:**
- Root cause analysis required
- Question Engine edge weight audit
- Possible network impact scoring issue

---

## Scenario Selection Rationale

### Why Tree-in-Bud (10 scenarios)?

Tree-in-bud is highest-risk for **checklist behavior** because:
- Has multiple related questions: cavitation, lymphadenopathy, upper_lobe, bronchiolitis_markers
- System must NOT ask them in sequence (checklist)
- System must select by network impact (TB context → cavitation most discriminative)

### Why Reticulation (10 scenarios)?

Reticulation is critical for **UIP/NSIP discrimination** because:
- Both diseases activate from reticulation
- Depends on distribution markers (subpleural vs apical sparing)
- Must avoid fibrosis checklist (honeycombing, traction, distribution asked sequentially)

### Why Ground Glass (10 scenarios)?

Ground glass is highest-risk for **premature closure** and **missed malignancy** because:
- Most non-specific pattern
- Many possible diagnoses activate
- Safety questions (malignancy) must have priority
- Must not close with generic "requires clinical correlation"

---

## Next Steps

1. **Phase 11 (NOW):** Create regression pack (this document + scenarios JSON)
2. **Phase 12:** Manual radiologist validation (run each scenario, record verdict)
3. **Phase 13:** Root cause analysis (if failures, refine edge weights)
4. **Phase 14:** Regression automation (convert passing scenarios to Playwright)

---

## Files

- `MANUAL_REGRESSION_PACK_V1.md` (this document)
- `manual_regression_pack_v1.json` (30 scenarios)

**Non-destructive:** No Python changes, no graph changes, no question_bank changes.

Pure clinical validation framework.

