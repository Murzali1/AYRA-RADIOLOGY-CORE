# Phase 5A Hypothesis Graph Audit

**Date:** 2026-07-12  
**Status:** Complete  
**Scope:** Graph Alpha (clinical_knowledge_graph.json)

## Executive Summary

Graph Alpha contains 12 diagnosis nodes (hypotheses) and 27 finding nodes (features).
Relationships follow a "supports" and "safety" edge model.
No existing hypothesis competition mechanism - each diagnosis independently scored.
Minimal existing integration with cognitive layer - integration needed.

## Audit Results

### 1. Hypothesis (Diagnosis) Nodes

**Count:** 12 nodes

| ID | Type | Clinical Term (RU) | Safety Critical | Category |
|---|---|---|---|---|
| UIP | diagnosis | Идиопатический легочный фиброз | ✅ Yes | fibrotic_disease |
| NSIP | diagnosis | Неспецифическая интерстициальная пневмония | ❌ No | fibrotic_disease |
| organizing_pneumonia | diagnosis | Организующаяся пневмония | ❌ No | inflammatory_pneumonia |
| hypersensitivity_pneumonitis | diagnosis | Гиперсенситивный пневмонит | ❌ No | inflammatory_pneumonia |
| viral_pneumonia | diagnosis | Вирусная пневмония | ❌ No | infection |
| bacterial_pneumonia | diagnosis | Бактериальная пневмония | ❌ No | infection |
| septic_embolic_pneumonia | diagnosis | Сепсис-эмболическая пневмония | ✅ Yes | infection |
| tuberculosis_active | diagnosis | Активный туберкулез | ✅ Yes | infection |
| sarcoidosis | diagnosis | Саркоидоз | ❌ No | systemic_disease |
| pulmonary_edema_cardiogenic | diagnosis | Кардиогенный отек легких | ❌ No | cardiac |
| lung_cancer_primary | diagnosis | Рак легкого | ✅ Yes | malignancy |
| pulmonary_metastases | diagnosis | Метастазы в легких | ✅ Yes | malignancy |

### 2. Feature (Finding) Nodes

**Count:** 27 nodes organized in categories:

**Parenchymal Patterns (8):**
- ground_glass, consolidation, honeycombing, reticulation, tree_in_bud, cavitation, nodule_solitary, nodule_multiple

**Distribution (6):**
- upper_lobe_predominance, lower_lobe_predominance, bilateral_distribution, subpleural_distribution, peribronchovascular_distribution, diffuse_distribution, centrilobular_distribution

**Structural Changes (7):**
- traction_bronchiectasis, air_trapping, volume_loss, architectural_distortion, bronchial_wall_thickening

**Mediastinal/Pleural (5):**
- mediastinal_lymphadenopathy, hilar_lymphadenopathy, pleural_effusion, pleural_thickening, air_bronchograms

**Temporal (1):**
- acute_presentation

**Other (1):**
- bilateral_distribution_symmetric

### 3. Edge Relationships

**Total edges:** 95

**Edge types:**
- `supports`: Feature positively supports diagnosis (weight 0.5–0.95)
- `safety`: Feature excludes or contraindicates diagnosis (weight 0.8–1.0)

**Edge statistics:**

| Diagnosis | Supporting Features | Safety Features | Total |
|---|---|---|---|
| UIP | 7 | 2 | 9 |
| NSIP | 5 | 3 | 8 |
| organizing_pneumonia | 4 | 3 | 7 |
| hypersensitivity_pneumonitis | 4 | 2 | 6 |
| viral_pneumonia | 4 | 1 | 5 |
| bacterial_pneumonia | 5 | 1 | 6 |
| septic_embolic_pneumonia | 3 | 0 | 3 |
| tuberculosis_active | 3 | 0 | 3 |
| sarcoidosis | 3 | 0 | 3 |
| pulmonary_edema_cardiogenic | 3 | 0 | 3 |
| lung_cancer_primary | 3 | 0 | 3 |
| pulmonary_metastases | 3 | 0 | 3 |

### 4. Relationship Map

**FEATURE → HYPOTHESIS (supports/safety):**
- Clear directional graph: findings contribute evidence for diagnoses
- No HYPOTHESIS → HYPOTHESIS edges (no inter-diagnosis relationships defined)
- Pattern follows evidence-based approach

**PATTERN → HYPOTHESIS:**
- No explicit pattern nodes in Graph Alpha
- Patterns are derived from feature combinations in cognitive layer
- Cognitive layer patterns (UIP_PATTERN, TREE_IN_BUD_PATTERN, etc.) map to diagnosis definitions

**CONCEPT → HYPOTHESIS:**
- No explicit CONCEPT nodes in Graph Alpha
- Concepts are abstract entities in cognitive layer (FIBROSING_INTERSTITIAL_PROCESS, AIRWAY_CENTERED_PROCESS, etc.)
- Concepts group related features and patterns

**CONTEXT → HYPOTHESIS:**
- No explicit context relationships in Graph Alpha
- Context (patient age, clinical presentation, temporal factors) applies to entire reasoning session
- Not encoded as separate nodes

### 5. Hypothesis Competition Mechanism

**Current state:** None explicitly defined

Observations:
- Each diagnosis scored independently against features
- No mutual exclusion rules between diagnoses
- Honeycombing creates strong support for UIP and excludes (via safety edges) several diagnoses
- Cavitation and acute_presentation used as safety filters

**Edge weights show precedence:**
- High support weights (0.85–0.95) for characteristic features
- Medium support weights (0.65–0.75) for suggestive features
- Safety weight 1.0 represents complete exclusion when present

### 6. Existing Integration Points

**UniversalGraphEngine (GraphState):**
- Maintains node activations
- Stores edges with weights and metadata
- No hypothesis-specific logic
- Ready to be wrapped by cognitive layer

**GraphState API:**
- `get_diagnosis_nodes()`: Returns all diagnosis IDs
- `get_activation(node_id)`: Get current activation
- `set_activation(node_id, value)`: Set activation
- `get_outgoing_edges(source_node_id)`: Get edges from a node

**Can reuse:**
- Edge traversal logic for finding supporting features
- Edge weights as evidence strength multipliers
- Safety edge concept for confidence penalties

### 7. What Cannot Be Reused

**GraphState activation values:** Read-only snapshot of previous iteration
- Must be recalculated based on session evidence
- Cannot assume GraphState activation == current hypothesis confidence

**Hard-coded diagnosis definitions:** Cannot reference hypothesis by ID check
- All logic must use graph edges and relationships
- Extensible to new diagnoses without code changes

**Direct weight application:** Cannot apply edge weight directly as activation delta
- Must normalize and combine multiple feature contributions
- Must account for confidence and evidence quality

### 8. Recommendations for Phase 5A

✅ Create HypothesisEvaluation as session-local evaluation (not in GraphState)
✅ Use graph edges to determine feature→hypothesis support
✅ Implement configurable activation formula (not hardcoded)
✅ Add confidence calculation separate from activation
✅ Use safety edges to apply confidence penalties
✅ Detect hypothesis competition by comparing top-N activations
✅ Flag contradictions when hypothesis has active conflicts
✅ Record all calculations for traceability

❌ Do not modify GraphState activations
❌ Do not create new node types
❌ Do not implement auto-looping
❌ Do not finalize diagnoses

## Example: UIP Hypothesis Scoring

**Supporting features (if present):**
- honeycombing: +0.95
- reticulation: +0.85
- traction_bronchiectasis: +0.90
- upper_lobe_predominance: +0.70
- subpleural_distribution: +0.85
- architectural_distortion: +0.80
- lower_lobe_predominance: +0.65
- bilateral_distribution: +0.75

**Safety (exclusion) features (if present):**
- cavitation: confidence -0.8
- acute_presentation: confidence -0.2

**Expected behavior:**
- With honeycombing + reticulation + traction: High activation (0.8+), high confidence
- With cavitation present: Activation may remain, but confidence sharply reduced
- Without any supporting features: Activation low (0.1-0.3)

## Conclusion

Graph Alpha provides well-structured diagnosis definitions suitable for cognitive layer integration.
No major refactoring needed.
Phase 5A can proceed with wrapping existing graph structure in session-local evaluation layer.
