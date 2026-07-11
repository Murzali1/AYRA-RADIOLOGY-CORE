# Question Selection Engine — Architectural Redesign

**Status:** SPECIFICATION (No Code Yet)  
**Scope:** Complete redesign of Question Selection Engine logic  
**Principle:** Information-theoretic question selection, not hypothesis lookup tables  

---

## Problem with Current Approach

**Current (Wrong):**
```
IF hypothesis == "UIP-паттерн"
  THEN question = ask_architectural_distortion
ELSE IF hypothesis == "NSIP"
  THEN question = ask_consolidation
ELSE
  THEN next_question = None
```

**Issues:**
- Hardcoded for each hypothesis type
- Doesn't scale (need new rule for each new pattern)
- Doesn't explain WHY this question (just lookup)
- Ignores actual network state and competing hypotheses
- Violates Cognitive Core philosophy (should emerge from node activation, not tables)

---

## Correct Approach: Missing Discriminating Nodes

**Principle:** Ask the question that most reduces uncertainty among competing hypotheses.

**Process:**
1. Identify all active hypotheses (from Hypothesis Engine)
2. For each hypothesis, identify its supporting nodes (from Propagation Engine)
3. Identify MISSING nodes that would strengthen/weaken each hypothesis
4. Calculate information gain for each missing node
5. Select the node with maximum discriminating power
6. Formulate question about that node

---

## Architectural Components

### 1. Hypothesis Support Graph

Each hypothesis carries information about which nodes support/oppose it.

**Data Structure:**
```python
hypothesis = {
    "diagnosis_id": "uip_pattern_hypothesis",
    "label": "UIP-паттерн",
    "score": 0.85,
    "supporting_nodes": ["uip_pattern"],  # Pattern nodes that created this
    "source_rule": 1,  # Which rule in Hypothesis Engine created it
    "reason": "..."
}
```

**Extended (with support/oppose info):**
```python
# Need to track: which active nodes support each hypothesis
hypothesis_support = {
    "uip_pattern_hypothesis": {
        "strong_support": [
            "reticulation",      # Always in UIP
            "honeycombing",      # Always in UIP
            "bilateral_lower_lobes",  # Strong UIP indicator
        ],
        "weak_support": [
            "subpleural_distribution",  # Common but not required
        ],
        "opposing": [
            # Nodes that would weaken UIP hypothesis
        ],
        "discriminating": [
            "architectural_distortion",  # If present → UIP stronger
            "traction_bronchiectasis",   # If present → UIP stronger
            "cavitation",  # If present → argues AGAINST UIP
        ]
    }
}
```

### 2. Missing Node Detection

**Input:**
- `active_nodes`: Set of activated node IDs
- `known_nodes`: Set of already-answered node IDs (from previous questions)
- `hypothesis_support_graph`: For each hypothesis, which nodes matter

**Process:**
```
FOR EACH hypothesis IN hypotheses:
    FOR EACH node IN hypothesis_support_graph[hypothesis]["discriminating"]:
        IF node NOT IN active_nodes AND node NOT IN known_nodes:
            missing_nodes.append({
                "node_id": node,
                "hypothesis": hypothesis,
                "role": "discriminating",
                "current_status": "unknown"
            })
```

**Output:** Sorted list of missing nodes with metadata

### 3. Information Gain Calculation

**For each missing node, estimate information gain:**

```
information_gain(node) = SUM over competing hypotheses [
    | P(hypothesis | node=present) - P(hypothesis | node=absent) |
]
```

**Simpler proxy (computational tractability):**

```
importance_score(node, hypothesis) = 
    IF node in strong_support:
        confidence_change = +0.30  # Confirming this node strongly supports hypothesis
    ELSE IF node in weak_support:
        confidence_change = +0.10
    ELSE IF node in discriminating:
        confidence_change = +0.25  # Could shift to competing hypothesis if present
    ELSE
        confidence_change = 0
    
    RETURN confidence_change * hypothesis.score
```

**Example (UIP case):**
```
Active hypotheses:
  - uip_pattern_hypothesis (score=0.85)
  - fibrotic_ild_hypothesis (score=0.60)

Known nodes: [reticulation, honeycombing, bilateral_lower_lobes]

Missing discriminating nodes:
  - architectural_distortion:
      importance = +0.25 * 0.85 = +0.2125  (UIP)
      importance = -0.15 * 0.60 = -0.09   (ILD without UIP)
      NET: +0.31 (high discriminating power)
  
  - traction_bronchiectasis:
      importance = +0.30 * 0.85 = +0.255  (UIP)
      importance = -0.05 * 0.60 = -0.03   (ILD)
      NET: +0.285
  
  - cavitation:
      importance = -0.40 * 0.85 = -0.34   (argues AGAINST UIP)
      importance = +0.10 * 0.60 = +0.06   (might support infection/TB)
      NET: -0.28 (low, and negative = opposing)

SELECT: architectural_distortion (highest absolute importance)
```

### 4. Question Formulation

**From selected node ID → Natural language question**

**Mapping approach (NOT hardcoded per hypothesis, but per node type):**

```python
NODE_QUESTIONS = {
    "architectural_distortion": {
        "text": "Есть ли выраженная архитектурная деформация или уменьшение объёма нижних долей?",
        "description": "Architectural deformation with volume loss strongly indicates UIP.",
        "target_node": "architectural_distortion",
        "confidence_impact": "high"
    },
    "traction_bronchiectasis": {
        "text": "Есть ли тракционные бронхоэктазы или бронхиолоэктазы в зоне ретикуляции?",
        "description": "Traction bronchiectasia with traction indicates fibrotic ILD, stronger indicator of UIP.",
        "target_node": "traction_bronchiectasis",
        "confidence_impact": "high"
    },
    "cavitation": {
        "text": "Есть ли кавитация или полости в поражённых зонах?",
        "description": "Cavitation suggests infectious etiology (TB) rather than fibrotic disease.",
        "target_node": "cavitation",
        "confidence_impact": "medium"
    },
    "consolidation": {
        "text": "Есть ли консолидация паренхимы наряду с матовым стеклом?",
        "description": "Consolidation mixed with GGO suggests organizing pneumonia or acute inflammation.",
        "target_node": "consolidation",
        "confidence_impact": "medium"
    },
    # ... one entry per node type
}
```

**Key:** Questions are tied to NODE IDs, not to specific hypotheses.
This makes the system extensible without code changes.

### 5. Avoid Re-asking Known Questions

**Already-known nodes tracking:**

```python
already_known_nodes = [
    "reticulation",
    "honeycombing", 
    "bilateral_lower_lobes",
    "subpleural_distribution",
    "traction_bronchiectasis"  # Known from previous question
]

# If we were about to ask about architectural_distortion,
# but it's in already_known_nodes, skip it and pick next highest.
```

**Guard against asking same question twice:**
```python
# In validation_runner or real use:
for node_id in sorted_missing_nodes:
    IF node_id NOT IN already_known_nodes:
        RETURN formulate_question(node_id)

# If all top candidates are known, return None
# (workflow is complete for this pattern)
```

---

## Question Selection Algorithm (Pseudocode)

```python
def select_next_question(
    hypothesis_result,      # Output of Hypothesis Engine
    propagation_result,     # Output of Propagation Engine
    active_state,           # Output of Node Activator
    already_known_nodes     # Nodes from previous questions
):
    """
    Select next question based on information gain from missing nodes.
    
    Args:
        hypothesis_result: {"hypotheses": [...], ...}
        propagation_result: {"propagated_nodes": {...}, ...}
        active_state: {"active_nodes": {...}, ...}
        already_known_nodes: Set of node IDs already answered
    
    Returns:
        {
            "next_question": {
                "question_id": "ask_architectural_distortion",
                "text": "Есть ли выраженная архитектурная деформация?",
                "target_node": "architectural_distortion",
                "reason": "This node would most reduce uncertainty between UIP vs NSIP hypotheses",
                "priority": 1
            } or None if no discriminating questions remain
        }
    """
    
    hypotheses = hypothesis_result.get("hypotheses", [])
    active_nodes = active_state.get("active_nodes", {})
    propagated_nodes = propagation_result.get("propagated_nodes", {})
    
    # === STEP 1: Identify competing hypotheses ===
    if len(hypotheses) == 0:
        # No hypotheses active = no question needed yet
        return {"next_question": None}
    
    if len(hypotheses) == 1:
        # Single hypothesis active = ask about its discriminators
        primary_hypothesis = hypotheses[0]
    else:
        # Multiple hypotheses = ask discriminators
        primary_hypothesis = sorted(hypotheses, key=lambda h: h.get("score", 0), reverse=True)[0]
    
    # === STEP 2: Build hypothesis support graph ===
    hypothesis_support_graph = build_hypothesis_support_graph(
        hypotheses,
        propagated_nodes,
        active_nodes
    )
    
    # === STEP 3: Find missing discriminating nodes ===
    missing_discriminators = []
    
    for node_id in hypothesis_support_graph.get(primary_hypothesis["diagnosis_id"], {}).get("discriminating", []):
        if node_id not in active_nodes and node_id not in already_known_nodes:
            missing_discriminators.append(node_id)
    
    # === STEP 4: Score each missing node by information gain ===
    node_scores = []
    
    for node_id in missing_discriminators:
        score = calculate_information_gain(
            node_id,
            hypotheses,
            hypothesis_support_graph
        )
        node_scores.append((node_id, score))
    
    # Sort by score (descending)
    node_scores.sort(key=lambda x: x[1], reverse=True)
    
    # === STEP 5: Select highest-scoring node and formulate question ===
    if not node_scores:
        # No more discriminating questions
        return {"next_question": None}
    
    selected_node_id = node_scores[0][0]
    
    if selected_node_id not in NODE_QUESTIONS:
        # Node not yet in question database
        return {"next_question": None}
    
    question_template = NODE_QUESTIONS[selected_node_id]
    
    next_question = {
        "question_id": f"ask_{selected_node_id}",
        "text": question_template["text"],
        "target_node": selected_node_id,
        "reason": (
            f"This node is the strongest discriminator between {primary_hypothesis['label']} "
            f"and other competing hypotheses. Information gain: {node_scores[0][1]:.3f}"
        ),
        "priority": 1,
        "confidence_impact": question_template.get("confidence_impact", "medium")
    }
    
    return {
        "next_question": next_question,
        "candidate_nodes": node_scores[:3],  # For debugging/transparency
        "hypotheses_count": len(hypotheses),
        "competing_hypotheses": [h["label"] for h in hypotheses[:3]]
    }
```

---

## Support Graph Construction

**Key function that doesn't exist yet:**

```python
def build_hypothesis_support_graph(hypotheses, propagated_nodes, active_nodes):
    """
    For each hypothesis, determine which nodes:
    - Strong support it
    - Weak support it
    - Discriminate (could strengthen/weaken it)
    - Oppose it
    
    Returns:
    {
        "uip_pattern_hypothesis": {
            "strong_support": [...],
            "weak_support": [...],
            "discriminating": [...],
            "opposing": [...]
        },
        ...
    }
    """
    
    # This requires domain knowledge:
    # - What makes UIP vs NSIP vs OP?
    # - What nodes strengthen/weaken each?
    
    # Currently: needs manual specification in a knowledge base
    
    HYPOTHESIS_SEMANTICS = {
        "uip_pattern_hypothesis": {
            "strong_support": [
                "reticulation",
                "honeycombing",
                "uip_pattern"  # The pattern itself
            ],
            "weak_support": [
                "bilateral_lower_lobes",
                "subpleural_distribution"
            ],
            "discriminating": [
                "architectural_distortion",    # + UIP
                "traction_bronchiectasis",     # + UIP
                "cavitation",                  # - UIP (argues TB/infection)
                "consolidation",               # - UIP (argues OP/infection)
                "reverse_halo",                # - UIP (argues OP)
            ],
            "opposing": [
                "cavitation",
                "acute_consolidation"
            ]
        },
        # ... entries for other hypotheses
    }
    
    return HYPOTHESIS_SEMANTICS
```

---

## Example Walkthrough

### Scenario 1: UIP with Missing Nodes

**State:**
```
Active nodes: {reticulation, honeycombing, bilateral_lower_lobes, subpleural}
Propagated: {uip_pattern}
Hypotheses: [{diagnosis_id: "uip_pattern_hypothesis", score: 0.85}]
Already known: {}
```

**Process:**
1. Primary hypothesis: UIP-паттерн (score=0.85)
2. Support graph → discriminating nodes: [architectural_distortion, traction_bronchiectasis, cavitation, ...]
3. Missing & unknown: [architectural_distortion, traction_bronchiectasis, cavitation, ...]
4. Score each:
   - architectural_distortion: 0.25 × 0.85 = 0.2125
   - traction_bronchiectasis: 0.30 × 0.85 = 0.255 ← HIGHEST
   - cavitation: -0.40 × 0.85 = -0.34 (opposing)
5. Select: traction_bronchiectasis
6. Question: "Есть ли тракционные бронхоэктазы?"

**Output:**
```json
{
    "next_question": {
        "question_id": "ask_traction_bronchiectasis",
        "text": "Есть ли тракционные бронхоэктазы или бронхиолоэктазы в зоне ретикуляции?",
        "target_node": "traction_bronchiectasis",
        "reason": "Traction bronchiectasia is the strongest discriminator for UIP diagnosis.",
        "priority": 1
    }
}
```

### Scenario 2: Competing Hypotheses (UIP vs NSIP)

**State:**
```
Active nodes: {reticulation, honeycombing, ground_glass, bilateral_lower_lobes}
Propagated: {fibrotic_ild_pattern, uip_pattern}
Hypotheses: [
    {diagnosis_id: "uip_pattern_hypothesis", score: 0.85},
    {diagnosis_id: "fibrotic_ild_hypothesis", score: 0.60}
]
Already known: {}
```

**Process:**
1. Primary: UIP-паттерн (0.85)
2. Discriminators: architectural_distortion, traction_bronchiectasis, ...
3. Scoring (net across both hypotheses):
   - arch_distortion: +0.25×0.85 - 0.15×0.60 = +0.2125 - 0.09 = +0.1225
   - traction_bronchiectasis: +0.30×0.85 - 0.05×0.60 = +0.255 - 0.03 = +0.225 ← BEST
   - cavitation: -0.40×0.85 + 0.10×0.60 = -0.34 + 0.06 = -0.28 (weakens both)
4. Select: traction_bronchiectasis
5. Question: Same as Scenario 1

### Scenario 3: No Competing Hypotheses, All Discriminators Known

**State:**
```
Active nodes: {...full UIP signature...}
Propagated: {uip_pattern}
Hypotheses: [{diagnosis_id: "uip_pattern_hypothesis", score: 0.95}]
Already known: [
    "reticulation", "honeycombing", "bilateral_lower_lobes",
    "subpleural", "architectural_distortion", "traction_bronchiectasis",
    "cavitation" (known: absent)
]
```

**Process:**
1. Primary: UIP-паттерн (0.95)
2. Discriminators: [...same list...]
3. Filter already_known: ALL are in already_known!
4. No more questions
5. Return: None

**Output:**
```json
{
    "next_question": None,
    "reason": "All discriminating nodes for UIP already assessed. Diagnostic workflow complete."
}
```

---

## Key Advantages of This Approach

| Aspect | Old (Hardcoded) | New (Information-Theoretic) |
|--------|-----------------|---------------------------|
| **Scalability** | +1 rule per new hypothesis | +1 entry in support graph |
| **Explanation** | "Because it's UIP" | "This node discriminates between competing hypotheses" |
| **Flexibility** | Rigid order | Dynamic based on actual state |
| **New Patterns** | Requires code change | Just extend hypothesis_semantics |
| **Handles Mixed** | Only one primary hypothesis | Naturally handles competing hypotheses |
| **Clinical Logic** | Hidden in code | Explicit in support graph |

---

## Implementation Checklist

### Phase 1: Knowledge Base (No Code)
- [ ] Define `HYPOTHESIS_SEMANTICS` dictionary
  - strong_support, weak_support, discriminating, opposing for each hypothesis
- [ ] Map each node ID → question template
- [ ] Define information gain weights per node role

### Phase 2: Core Algorithm
- [ ] `build_hypothesis_support_graph()` function
- [ ] `calculate_information_gain()` function
- [ ] `select_next_question()` rewrite
- [ ] `NODE_QUESTIONS` database

### Phase 3: Testing
- [ ] Verify works for UIP (existing)
- [ ] Verify works for NSIP (competing with fibrotic_ild)
- [ ] Verify works for non-fibrotic (OP, emphysema, infections)
- [ ] Verify already_known_nodes prevents re-asking

### Phase 4: Evaluation
- [ ] Run against Golden Cases
- [ ] Expected: 24/26+ PASS (92%+)

---

## Open Questions for Clinical Review

1. **Cavitation discriminator:** Does cavitation actively OPPOSE UIP, or is it neutral?
2. **NSIP characteristics:** Which nodes distinguish NSIP from fibrotic_ild?
3. **OP vs CAP:** What discriminating nodes matter for organizing pneumonia?
4. **Emphysema:** Should emphysema have its own pattern, or is it always "not ILD"?
5. **Information gain weights:** Are 0.25, 0.30, etc. appropriate or should they be 0.15, 0.40?

---

## Summary

The redesigned Question Selection Engine will:

✅ **Ask questions based on information gain, not lookup tables**  
✅ **Naturally handle competing hypotheses**  
✅ **Explain why each question was chosen**  
✅ **Scale to new patterns without code changes**  
✅ **Respect already-known nodes**  
✅ **Emerge from network state, not external rules**

This aligns with Cognitive Core philosophy: **questions emerge from the dynamics of an activated network, not from external tables.**
