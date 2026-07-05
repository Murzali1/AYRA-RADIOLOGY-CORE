# Clinical Intelligence Lab — AYRA V4 Research Framework

**Status:** Experimental Research Layer  
**Scope:** Automated clinical audit of diagnostic patterns  
**Isolation:** Does NOT modify core AYRA architecture  
**Date:** 2026-07-05

---

## Mission

Generate comprehensive clinical audit tables for common radiological patterns by:
1. Defining clinical scenarios (combinations of radiological findings)
2. Running AYRA V4 analysis on each scenario
3. Extracting diagnostic directions and next observations
4. Creating markdown tables for physician review
5. Highlighting risks and weak points

**This is NOT clinical truth.** It is an automated preliminary analysis for physician audit.

---

## Architecture Integration

```
CORE AYRA V4 (Protected)
├── FreeTextParser
├── ClinicalLanguageEngine
├── ClinicalCase
├── HypothesisEngineV2 ← Read-only access
└── DiagnosticDirections ← Read-only access

CLINICAL INTELLIGENCE LAB (Research Layer)
├── scenario_generator.py → Creates test cases
├── scenario_runner.py → Calls HypothesisEngineV2
├── analysis_synthesizer.py → Builds audit tables
└── OUTPUT_*.md → Physician review documents

Data Flow:
Scenario JSON → ConversationEngine.start() → HypothesisEngineV2.analyze() → 
DiagnosticAnalysis → Table Row → Markdown Output
```

---

## Agents (Logical Roles)

Five logical agents coordinate the audit process (not LLM calls):

### 1. Pattern Analyst
**Role:** Decompose radiological pattern into components  
**Responsibility:**
- Parse focal vs multifocal vs diffuse
- Parse unilateral vs bilateral
- Parse anatomical distribution
- Parse pattern combinations
- Define scenario variations

**Output:** Structured scenario definitions

---

### 2. Differential Strategist
**Role:** Determine open diagnostic directions  
**Responsibility:**
- Apply HypothesisEngineV2.analyze() to scenario
- Identify which diagnoses remain open
- Score discrimination value
- Note conflicting patterns
- Flag dangerous diagnoses

**Output:** List of open directions with confidence

---

### 3. Question Optimizer
**Role:** Select best next question  
**Responsibility:**
- Extract most_critical_observation from analysis
- Map observation to natural language question
- Verify question discriminates between open directions
- Check for double-questioning
- Identify observation that would be most valuable

**Output:** NextQuestion + rationale

---

### 4. Safety Critic
**Role:** Identify risks and weak points  
**Responsibility:**
- Detect premature diagnosis closure
- Flag missing dangerous diagnoses
- Identify insufficient information
- Spot contradictions
- Note when question doesn't change direction
- Find alternative first questions

**Output:** Risk assessment + recommendations

---

### 5. Table Synthesizer
**Role:** Aggregate findings into audit table  
**Responsibility:**
- Collect results from all agents
- Format for physician review
- Add decision trees (IF YES → ... IF NO → ...)
- Flag high-risk rows
- Generate summary statistics

**Output:** Markdown audit table

---

## Files in This Lab

| File | Purpose | Status |
|------|---------|--------|
| README.md | This file | ✓ |
| agent_roles.md | Detailed agent responsibilities | ✓ |
| ground_glass_reasoning_matrix.md | Clinical reasoning framework | ✓ |
| ground_glass_scenarios.json | 20+ test scenarios | ✓ |
| run_ground_glass_audit.py | Main orchestration script | ✓ |
| OUTPUT_ground_glass_audit_table.md | Generated physician audit table | (after run) |

---

## How to Run

### Single Scenario Analysis
```python
from clinical_intelligence_lab.scenario_runner import run_scenario

scenario = {
    'scenario_id': 'gg_001',
    'description': 'focal ground glass right upper lobe',
    'facts': {
        'pattern': 'ground_glass',
        'side': 'right',
        'lobe': 'upper',
        'extent': 'focal',
    }
}

result = run_scenario(scenario)
print(f"Open directions: {result['open_directions']}")
print(f"Next observation: {result['next_observation']}")
```

### Full Audit
```bash
python3 run_ground_glass_audit.py
```

This generates `OUTPUT_ground_glass_audit_table.md`.

---

## Scenario Format

```json
{
  "scenario_id": "gg_001",
  "description": "Focal ground glass in right upper lobe",
  "facts": {
    "pattern": "ground_glass",
    "side": "right",
    "lobe": "upper",
    "extent": "focal",
    "distribution": "peripheral",
    "associated_findings": []
  },
  "expected_observations": ["consolidation", "reticulation", "air_trapping"],
  "dangerous_diagnoses": ["infection", "hemorrhage"]
}
```

---

## Output Table Format

```markdown
| Scenario ID | Input Facts | Open Directions | Best Next Observation | Question | Why | If YES | If NO | Risk | Review |
|---|---|---|---|---|---|---|---|---|---|
| gg_001 | focal GGO right upper | UIP, OP, HP, NSIP | consolidation | Есть ли консолидация? | Discriminates OP from others | Consider OP | Rule out OP | May miss infection | ⚠️ |
```

---

## Important Disclaimers

⚠️ **This is NOT clinical validation**
- Results are preliminary and require physician review
- No guarantee of diagnostic accuracy
- Rules are v0.1 (subject to change)
- Failures do not reflect clinical reality

⚠️ **Not a substitute for radiologist judgment**
- Use only as analysis aid
- Always defer to physician interpretation
- System may have blind spots
- Rare diagnoses may be missed

✓ **What this IS useful for:**
- Understanding AYRA V4 reasoning
- Identifying edge cases
- Testing diagnostic logic
- Educational reference
- Foundation for clinical studies

---

## Next Steps

### Phase 2A: Ground Glass Audit (NOW)
- ✓ Generate 20 scenarios
- ✓ Run through HypothesisEngineV2
- ✓ Create audit table
- → Physician review

### Phase 2B: Extended Patterns (Week 2)
- [ ] Reticulation reasoning matrix
- [ ] Consolidation reasoning matrix
- [ ] Honeycombing reasoning matrix
- [ ] Compound pattern matrices

### Phase 2C: Multi-Agent Reasoning (Month 1)
- [ ] Add confidence scoring
- [ ] Track diagnostic closure risk
- [ ] Generate decision trees
- [ ] Identify rule conflicts

### Phase 3: Clinical Validation Study (Q3 2026)
- [ ] Prospective case collection
- [ ] Compare AYRA vs radiologist choices
- [ ] Measure diagnostic efficiency
- [ ] Refine rules based on data

---

## Running This Lab

```bash
cd clinical_intelligence_lab/

# View agent roles
cat agent_roles.md

# View clinical framework
cat ground_glass_reasoning_matrix.md

# Run full audit
python3 run_ground_glass_audit.py

# View output
cat OUTPUT_ground_glass_audit_table.md
```

---

## Questions?

See `agent_roles.md` for detailed agent responsibilities.  
See `ground_glass_reasoning_matrix.md` for clinical reasoning framework.  
See `ground_glass_scenarios.json` for scenario definitions.

---

**Status: Research Layer — For Physician Audit Only**

Do NOT use for clinical decisions without physician review.
