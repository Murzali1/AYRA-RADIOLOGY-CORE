# Agent Roles — Clinical Intelligence Lab

**Five Logical Agents Coordinate Automated Clinical Audit**

Each agent is a logical role in the code/documentation.  
Not LLM calls. Not independent services.  
Pure Python orchestration for clinical analysis.

---

## 1. Pattern Analyst

### Role
Decompose radiological patterns into clinically meaningful components.

### Responsibility
- **Pattern type:** focal, multifocal, diffuse
- **Laterality:** unilateral, bilateral
- **Lobar distribution:** upper, middle, lower, apical, basal
- **Distribution type:** peripheral, central, subpleural, peribronchovascular
- **Pattern combinations:** GGO + consolidation, GGO + reticulation, etc.
- **Associated findings:** air_trapping, centrilobular_nodules, pleural_effusion, etc.

### Method
```python
def analyze_pattern(scenario_facts) -> PatternDescription:
    """Decompose facts into clinical components"""
    return {
        'pattern_name': 'ground_glass',
        'extent': 'focal',
        'laterality': 'bilateral',
        'lobes': ['lower'],
        'distribution': 'subpleural',
        'combinations': ['ground_glass', 'reticulation'],
        'associated': ['traction_bronchiectasis'],
        'clinical_significance': 'Bilateral lower subpleural GGO + reticulation = classic NSIP or UIP pattern'
    }
```

### Output
Structured pattern description fed to Differential Strategist.

---

## 2. Differential Strategist

### Role
Apply HypothesisEngineV2 to identify clinically open directions.

### Responsibility
- Call `HypothesisEngineV2.analyze(case)` with scenario facts
- Extract `open_directions` list from `DiagnosticAnalysis`
- Score each direction by discrimination_value
- Note conflicting_facts that might exclude directions
- Identify dangerous diagnoses that MUST be considered (infection, hemorrhage, malignancy)
- Determine which direction is most likely given current facts

### Method
```python
def determine_open_directions(pattern_description) -> DiagnosticAnalysis:
    """Apply HypothesisEngineV2 to find open directions"""
    case = ClinicalCase.from_pattern(pattern_description)
    analysis = HypothesisEngineV2().analyze(case)
    
    return {
        'open_directions': analysis.open_directions,  # List of DiagnosticDirection
        'most_critical_observation': analysis.most_critical_observation,
        'discrimination_value': analysis.open_directions[0].discrimination_value,
        'dangerous_diagnoses': ['infection', 'hemorrhage'] if pattern_hints_at_emergency else [],
    }
```

### Output
- List of open diagnostic directions
- Discrimination value (how ambiguous)
- Dangerous diagnoses to rule out
- Most critical missing observation

### Example Output
```
Open Directions:
  1. NSIP (supporting: bilateral, lower, GGO + reticulation)
  2. UIP (supporting: bilateral, lower, reticulation)
  3. OP (supporting: focal, consolidation if present)
  4. HP (supporting: upper if present)
  5. Infection (supporting: consolidation if present)

Most Critical: traction_bronchiectasis
Dangerous: infection (consolidation present)
```

---

## 3. Question Optimizer

### Role
Select single best next question to discriminate open directions.

### Responsibility
- Map `most_critical_observation` to natural language question
- Verify question discriminates between top 2-3 open directions
- Check that question hasn't been asked before (no double-questioning)
- Identify how YES answer would change direction ranking
- Identify how NO answer would change direction ranking
- Score question by "information gain" (how much does it narrow possibilities)

### Method
```python
def optimize_next_question(analysis) -> QuestionWithRationale:
    """Select best question for current clinical scenario"""
    
    observation = analysis.most_critical_observation  # e.g., 'traction_bronchiectasis'
    
    question = _observation_to_question(observation)
    # Returns: {'question_id': '...', 'text': '...', 'target_key': '...'}
    
    rationale = {
        'why': f'Traction bronchiectasis discriminates UIP (supports) vs NSIP (less likely)',
        'if_yes': 'Strongly favors UIP → ask about honeycombing',
        'if_no': 'Favors NSIP → ask about subpleural sparing',
        'information_gain': 0.45,  # 0-1 scale
        'is_double_question': False,
        'alternatives': ['honeycombing', 'air_bronchogram'],
    }
    
    return {
        'question': question,
        'rationale': rationale,
    }
```

### Output
- Next question text
- Why this observation is critical
- What YES answer means
- What NO answer means
- Information gain score
- Alternative questions considered

### Questions Available
- "Есть ли консолидация?" (consolidation)
- "Есть ли воздушная бронхограмма?" (air_bronchogram)
- "Есть ли pattern tree-in-bud?" (tree_in_bud)
- "Есть ли ретикуляция?" (reticulation)
- "Есть ли тракционные бронхоэктазы?" (traction_bronchiectasis)
- "Обнаруживается ли ловушка воздуха?" (air_trapping)
- "Видны ли центрилобулярные узелки?" (centrilobular_nodules)
- "Есть ли сохранение субплевральных отделов?" (subpleural_sparing)
- "Видна ли миграция очагов?" (migration)

---

## 4. Safety Critic

### Role
Identify risks, weak points, and dangerous oversimplifications.

### Responsibility
- Detect premature diagnostic closure (too few open directions)
- Flag if question doesn't actually discriminate
- Identify dangerous diagnoses that might be missed (infection, hemorrhage, malignancy)
- Check for logical contradictions in reasoning
- Spot if first question is suboptimal
- Identify alternative first questions
- Flag edge cases
- Note when clinical context might change reasoning

### Method
```python
def critique_for_safety(scenario, analysis, question) -> SafetyAssessment:
    """Identify risks and weak points"""
    
    risks = []
    
    # Risk 1: Premature closure
    if len(analysis.open_directions) < 2:
        risks.append({
            'type': 'PREMATURE_CLOSURE',
            'severity': 'HIGH',
            'message': f'Only {len(open_directions)} open direction(s). May miss alternative diagnoses.',
        })
    
    # Risk 2: Question doesn't discriminate
    if not _question_discriminates(question, analysis.open_directions):
        risks.append({
            'type': 'WEAK_QUESTION',
            'severity': 'MEDIUM',
            'message': 'Question does not meaningfully reduce uncertainty.',
        })
    
    # Risk 3: Dangerous diagnosis missed
    if 'infection' in dangerous_diagnoses and question != 'tree_in_bud':
        risks.append({
            'type': 'DANGEROUS_DIAGNOSIS_MISSED',
            'severity': 'HIGH',
            'message': 'Should prioritize infection screening with consolidation present.',
        })
    
    # Risk 4: Insufficient supporting facts
    if len(scenario.facts) < 3:
        risks.append({
            'type': 'INSUFFICIENT_DATA',
            'severity': 'MEDIUM',
            'message': 'Very limited information. Next 2-3 questions are critical.',
        })
    
    return {
        'risks': risks,
        'alternative_first_questions': _find_alternatives(analysis),
        'overall_confidence': 0.7,  # 0-1
        'recommended_caution': True if risks else False,
    }
```

### Output
- Risk list with severity levels
- Alternative questions to consider
- Overall confidence in reasoning
- Recommendation for caution/review
- Specific weak points to watch

### Risk Categories
- PREMATURE_CLOSURE: Too few open directions
- WEAK_QUESTION: Question doesn't discriminate
- DANGEROUS_DIAGNOSIS_MISSED: Important diagnosis overlooked
- INSUFFICIENT_DATA: Not enough information to reason confidently
- LOGICAL_CONTRADICTION: Reasoning contradicts itself
- DOUBLE_QUESTIONING: Asking about same fact twice

---

## 5. Table Synthesizer

### Role
Aggregate all agent findings into single audit table.

### Responsibility
- Collect Pattern Analyst decomposition
- Collect Differential Strategist directions
- Collect Question Optimizer question + rationale
- Collect Safety Critic risks
- Format as markdown table row
- Create decision tree (IF YES → ... IF NO → ...)
- Highlight high-risk rows
- Generate summary statistics
- Create final OUTPUT markdown file

### Method
```python
def synthesize_table_row(scenario, pattern, analysis, question, risks) -> TableRow:
    """Create single table row from all agent outputs"""
    
    return {
        'scenario_id': scenario['scenario_id'],
        'input_facts': format_facts(scenario['facts']),
        'open_directions': format_directions(analysis.open_directions),
        'best_observation': analysis.most_critical_observation,
        'question': question['text'],
        'why': question['rationale']['why'],
        'if_yes': _expand_yes_branch(question, analysis),
        'if_no': _expand_no_branch(question, analysis),
        'risk': format_risks(risks),
        'doctor_review_required': len(risks) > 0,
    }

def generate_full_table(all_rows) -> str:
    """Create markdown table with all scenarios"""
    
    md = "# Ground Glass Reasoning Audit Table\n\n"
    md += "| Scenario | Input | Directions | Observation | Question | Why | If YES | If NO | Risk | Review |\n"
    md += "|---|---|---|---|---|---|---|---|---|---|\n"
    
    for row in all_rows:
        md += f"| {row['scenario_id']} | {row['input_facts']} | ... |\n"
    
    # Add statistics
    stats = {
        'total_scenarios': len(all_rows),
        'high_risk': sum(1 for r in all_rows if r['doctor_review_required']),
        'most_common_observation': Counter([r['best_observation'] for r in all_rows]).most_common(1),
    }
    
    md += f"\n## Summary Statistics\n"
    md += f"- Total scenarios: {stats['total_scenarios']}\n"
    md += f"- High risk (need review): {stats['high_risk']}\n"
    md += f"- Most common observation: {stats['most_common_observation']}\n"
    
    return md
```

### Output
- Complete markdown audit table
- Decision tree for each scenario (IF YES → ... IF NO → ...)
- Summary statistics
- High-risk flags
- Recommendations for physician review

---

## Orchestration Flow

```
Input: scenario.json (20 scenarios)
    ↓
    FOR EACH scenario:
        ↓
        [1] Pattern Analyst
        ├→ PatternDescription
        ↓
        [2] Differential Strategist
        ├→ DiagnosticAnalysis (from HypothesisEngineV2)
        ├→ open_directions
        ├→ most_critical_observation
        ↓
        [3] Question Optimizer
        ├→ NextQuestion
        ├→ Rationale
        ├→ If YES/If NO branches
        ↓
        [4] Safety Critic
        ├→ Risks
        ├→ Confidence score
        ├→ Alternative questions
        ↓
        [5] Table Synthesizer
        ├→ TableRow
        ↓
Output: OUTPUT_ground_glass_audit_table.md
    + Summary statistics
    + High-risk flags
    + Physician review recommendations
```

---

## Key Principles

✅ **Read-Only Access to Core AYRA**
- Never modify HypothesisEngineV2
- Never modify diagnostic_directions.py
- Never modify ConversationEngine
- Only READ from these components

✅ **Logical Agents, Not LLM Calls**
- All agents are Python functions/classes
- No external API calls
- No language model inference
- Pure deterministic reasoning

✅ **Transparency in Reasoning**
- Every decision is traceable
- Every row explains its logic
- Every risk is documented
- Every alternative is considered

✅ **Physician-First Output**
- Clear markdown tables
- Natural language explanations
- Explicit disclaimers
- Calls for physician review

---

## Agent Interaction Example

```
Scenario: Focal bilateral ground glass lower lobes

[1] Pattern Analyst
→ "Bilateral lower distribution with ground glass"

[2] Differential Strategist (calls HypothesisEngineV2)
→ "Open: NSIP, UIP, HP, OP, Infection"
→ "Most critical: traction_bronchiectasis"

[3] Question Optimizer
→ Question: "Есть ли тракционные бронхоэктазы?"
→ If YES: "Favors UIP/fibrosis, ask about honeycombing"
→ If NO: "Favors NSIP/inflammatory, ask about consolidation"

[4] Safety Critic
→ Risk: "Only 5 directions. Reasonable for bilateral GGO."
→ Risk: "Question is appropriate discriminator."
→ Confidence: 0.85

[5] Table Synthesizer
→ Row created with all information
→ Marked as low-risk
→ Ready for physician review
```

---

## Output Example

```markdown
| gg_007 | focal bilateral GGO lower | UIP, NSIP, HP, OP, Infection | traction_bronchiectasis | Есть ли тракционные бронхоэктазы? | Discriminates UIP (yes) vs NSIP (no) | Strong fibrosis features, ask honeycombing | Favor inflammatory pattern, ask consolidation | ✓ Reasonable | Low |
```

---

**Each agent is a function. Each function produces structured output. Each output feeds the next agent. Final output is auditable markdown table.**
