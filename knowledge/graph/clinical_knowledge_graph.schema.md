# Clinical Knowledge Graph Schema (V2.1)

## Overview

The Clinical Knowledge Graph represents clinical reasoning as a directed, weighted knowledge network with complete visual metadata for UI visualization and scaling support. 

**Reasoning Architecture (V2.0):**
```
Observation → Morphologic Pattern → Radiologic Syndrome → Diagnostic Direction
```

**Status (V2.1):**
- ✅ 51 nodes with complete visual metadata
- ✅ 49 edges with animation and visual configuration  
- ✅ Ready for visualization UI
- ✅ Ready for scaling to 10-20 patterns
- ✅ ClinicalGraphEngine validates all metadata

## Node Types

### Pattern Nodes
Root patterns identified on imaging (ground_glass, consolidation, reticulation, honeycombing, etc.)

### Characteristic Nodes
Observable radiological features and their negations (consolidation, no_consolidation, traction_bronchiectasis, no_traction_bronchiectasis, etc.)
- Serve as observations/evidence in clinical reasoning
- Activate morphologic pattern nodes via supporting edges

### Required Observation Nodes (NEW - V2.2)
Intermediate nodes connecting diagnostic directions to prerequisite observations they require for evaluation.
- **Purpose:** Enable goal-directed question selection based on what observations are required for active diagnoses
- **Structure:** req_{direction}_{target}: e.g., req_uip_honeycombing
- **Clinical Role:** Transform question selection from "what haven't we asked" to "what do we need to evaluate this direction"
- **Examples:**
  - req_uip_honeycombing: UIP requires honeycombing check (clinical_priority=10)
  - req_hp_air_trapping: HP requires air trapping evaluation (clinical_priority=9)
  - req_op_consolidation: OP requires consolidation confirmation (clinical_priority=8)

**Key Fields:**
- `required_for_direction`: Which diagnostic direction needs this observation
- `target_observation`: Which characteristic/morphologic pattern this node targets
- `clinical_priority`: 1-10 scale for prioritization when multiple requirements are active
- `if_present_effect`: Clinical impact when target is found (true)
- `if_absent_effect`: Clinical impact when target is not found (false)

### Morphologic Pattern Nodes (NEW - V2.0)
Intermediate abstraction layer representing underlying tissue/cellular processes:
- **alveolar_pattern**: Alveolar filling process (consolidation, GGO with air bronchogram)
- **interstitial_pattern**: Interstitial involvement (reticulation, GGO)
- **fibrotic_pattern**: Chronic fibrotic process (traction bronchiectasis, honeycombing)
- **bronchiolar_pattern**: Small airway and bronchiolar disease (tree-in-bud)
- **small_airway_pattern**: Small airway disease (air trapping, mosaic attenuation)

**Clinical Role:** Transforms observation-level findings into pattern-level abstractions that guide syndrome diagnosis.

### Radiologic Syndrome Nodes (NEW - V2.0)
Intermediate syndrome layer representing clinical entities:
- **alveolar_inflammatory_syndrome**: Acute alveolar process
- **fibrosing_ild_syndrome**: Chronic fibrotic interstitial disease
- **small_airway_disease_syndrome**: Small airway and bronchiolar disease
- **organizing_pneumonia_pattern_syndrome**: Organizing pneumonia pattern
- **infectious_bronchiolitis_syndrome**: Viral/infectious bronchiolar disease

**Clinical Role:** Bridges morphologic patterns to diagnostic directions, providing clinical interpretability.

### Location/Distribution Nodes
Anatomical descriptors (bilateral, lower_lobe, subpleural, basal, peripheral, etc.)

### Question Nodes
Questions posed to the radiologist (q_consolidation, q_honeycombing, etc.)
- Must have corresponding characteristic node to test
- Each question targets exactly one characteristic

### Diagnostic Direction Nodes
Open diagnostic pathways (organizing_pneumonia, nsip, uip_fibrotic_disease, hypersensitivity_pneumonitis, infection_acute)
- Final decision points in clinical reasoning
- Activated by intermediate syndrome nodes

### Diagnosis Nodes (Future)
Final diagnoses from diagnostic directions

### Risk Nodes (Future)
Clinical risk factors and safety considerations

## Edge Relation Types

### Clinical Support/Weakening
- **supports**: Node strongly indicates diagnosis direction
  - Weight: 1-6 (higher = stronger indication)
  - Example: honeycombing→uip_fibrotic_disease (weight 6)

- **weakens**: Node makes diagnosis less likely
  - Weight: -1 to -6 (lower = stronger contradiction)
  - Example: no_traction_bronchiectasis→uip_fibrotic_disease (weight -3)

- **excludes**: Node definitively rules out diagnosis
  - Weight: -10 (absolute exclusion)
  - Example: (future) normal_lungs→infection_acute

### Diagnostic Testing
- **tests**: Question node targets characteristic node
  - Weight: 1 (fixed, indicates edge exists)
  - Example: q_consolidation→consolidation

### Goal-Directed Question Selection (NEW - V2.2)
- **requires_observation**: Diagnostic direction requires this observation to be evaluated
  - Weight: 1-3 (higher = more critical for diagnosis)
  - Direction: diagnostic_direction → required_observation
  - Example: uip_fibrotic_disease → req_uip_honeycombing (weight 3)

- **targets_observation**: Required observation targets specific characteristic/morphologic pattern
  - Weight: 1 (fixed, indicates targeting relationship)
  - Direction: required_observation → target_observation
  - Example: req_uip_honeycombing → honeycombing (weight 1)

- **satisfied_by**: Characteristic satisfies a required observation when found
  - Weight: 1-3 (higher = stronger satisfaction)
  - Direction: target_observation → required_observation
  - Example: honeycombing → req_uip_honeycombing (weight 3)

- **negated_by**: Opposite characteristic blocks a required observation
  - Weight: -1 to -3 (negative indicates negation)
  - Direction: opposite_observation → required_observation
  - Example: no_honeycombing → req_uip_honeycombing (weight -3)

### Logical Conflicts
- **conflicts_with**: Two nodes cannot both be true
  - Weight: -10 (absolute contradiction)
  - Example: consolidation↔no_consolidation

### Semantic Relations
- **depends_on**: Node requires another node to be meaningful
  - Weight: variable
  - Example: air_bronchogram depends_on consolidation (weight 2)

- **localizes**: Distribution refines pattern interpretation
  - Weight: 1-3
  - Example: subpleural refines traction_bronchiectasis→uip (weight 3)

- **suggests_next**: After this node, ask that question
  - Weight: 2-5
  - Example: consolidation→q_air_bronchogram (weight 3)

- **refines**: Characteristic specifies or narrows pattern
  - Weight: 1-4

- **increases_priority**: Adds diagnostic urgency
  - Weight: 1-5
  - Example: fever→infection_acute (weight 3)

- **decreases_priority**: Reduces diagnostic likelihood
  - Weight: -1 to -5

## Node Structure (V2.2)

```json
{
  "id": "string (unique identifier)",
  "type": "string (pattern|characteristic|morphologic_pattern|radiologic_syndrome|question|diagnostic_direction|location|required_observation)",
  
  "label_ru": "string (Russian medical term)",
  "label_en": "string (English medical term)",
  "synonyms_ru": ["array", "of", "alternative", "terms"],
  "description_ru": "string (clinical meaning and context in Russian)",
  
  "clinical_weight": "float (0-1, baseline clinical importance)",
  "importance": "int (1-10, higher = more important)",
  
  "clinical_group": "string (observation|morphology|syndrome|direction|diagnosis|question|risk|requirement)",
  "layer": "int (0=observation, 1=morphologic_pattern, 2=radiologic_syndrome, 3=diagnostic_direction, 3.5=required_observation, 4=question, 5=diagnosis)",
  "audit_status": "string (draft|reviewed|validated|legacy)",
  
  "visual_group": "string (input_observation|morphologic_layer|syndrome_layer|diagnostic_direction_layer|required_observation_layer|question_layer|hidden_support)",
  "visual_color": "string (blue|purple|green|orange|cyan|red|gray|white)",
  "visual_icon": "string (dot|lung|pattern|syndrome|direction|question|warning)",
  "visibility": "string (visible|hidden|developer_only)"
}
```

**New in Required Observation Nodes (V2.2):**
```json
{
  "id": "req_uip_honeycombing",
  "type": "required_observation",
  "label_ru": "требуется: сотовая перестройка",
  "label_en": "required: honeycombing",
  "description_ru": "Сотовая перестройка критична для оценки UIP",
  
  "required_for_direction": "uip_fibrotic_disease",
  "target_observation": "honeycombing",
  "clinical_priority": 10,
  "if_present_effect": "strongly supports UIP/fibrotic ILD",
  "if_absent_effect": "weakens typical UIP, keeps NSIP/HP open",
  
  "visual_group": "required_observation_layer",
  "visual_color": "white",
  "visual_icon": "question",
  "importance": 10,
  "layer": 3.5,
  "audit_status": "validated"
}
```

**Fields (V2.2):**
- `label_en`: English translation for UI
- `description_ru`: Clinical meaning and context
- `importance`: Clinical importance score (1-10)
- `clinical_group`: Classification (required is new)
- `layer`: Reasoning layer (3.5 for required_observation layer)
- `audit_status`: Clinical validation status
- `visual_*`: Complete visualization configuration
- `required_for_direction`: (NEW) Direction this node serves
- `target_observation`: (NEW) What observation to target
- `clinical_priority`: (NEW) Priority 1-10
- `if_present_effect`: (NEW) Clinical impact when true
- `if_absent_effect`: (NEW) Clinical impact when false

## Edge Structure (V2.1)

```json
{
  "from": "string (source node id)",
  "to": "string (target node id)",
  "relation": "string (supports|weakens|excludes|tests|conflicts_with|depends_on|localizes|suggests_next|refines)",
  "weight": "int (-10 to 6, relationship strength)",
  "clinical_note": "string (why this relationship exists)",
  "confidence": "float (0-1, how certain this relationship is)",
  
  "visual_strength": "int (1-10, visualization edge thickness, usually abs(weight))",
  "visual_color": "string (green|orange|red|cyan|purple|blue|gray)",
  "animation_type": "string (pulse|flow|fade|none)",
  "visibility": "string (visible|hidden|developer_only)",
  "audit_status": "string (draft|reviewed|validated|legacy)"
}
```

**New Fields (V2.1):**
- `visual_strength`: Edge thickness for visualization (1-10 scale)
- `visual_color`: Color mapping based on relation type
- `animation_type`: Animation effect when visualizing
- `visibility`: Edge visibility in UI
- `audit_status`: Clinical validation status

**Visual Color by Relation:**
- `supports` → green (positive influence)
- `weakens` → orange (negative influence)
- `excludes` → red (conflict)
- `tests` → cyan (question link)
- `conflicts_with` → red (mutual exclusion)
- `depends_on` → purple (prerequisite)
- `localizes` → blue (location refinement)

**Animation Types:**
- `flow` → directional flow for reasoning chains
- `pulse` → emphasize for tests/conflicts
- `fade` → subtle for dependencies
- `none` → static edge

## Graph Metadata (V2.2)

```json
{
  "metadata": {
    "version": "2.2",
    "architecture": "single_clinical_graph_brain_with_goal_selection",
    "active_reasoning_engine": "ClinicalGraphEngine",
    "visualization_ready": true,
    "total_nodes": 61,
    "total_edges": 80,
    "required_observation_count": 10,
    "rules": [
      "ClinicalGraphEngine is the only active reasoning engine",
      "All clinical knowledge lives in this graph",
      "No new diagnostic logic may be added outside graph",
      "Required Observation Layer enables goal-directed question selection"
    ]
  }
}
```

**Metadata Purpose (V2.2):**
- Governs graph behavior and visualization readiness
- Declares active reasoning engine (ClinicalGraphEngine)
- Enforces separation of concerns (all logic in graph, not code)
- Indicates visualization UI readiness status
- Tracks Required Observation Layer implementation

**Layer Definitions (V2.2):**
- Layer 0: Observation (characteristics, patterns)
- Layer 1: Morphologic Pattern (tissue/cellular abstraction)
- Layer 2: Radiologic Syndrome (clinical entities)
- Layer 3: Diagnostic Direction (open diagnostic pathways)
- Layer 3.5: Required Observation (NEW - prerequisite observations for directions)
- Layer 4: Question (radiologist prompts)
- Layer 5: Diagnosis (final diagnoses)

## Query Operations (V2.0 Multi-Layer)

### Layer 1: Activation
1. Start with known_observations (set of characteristic nodes)
2. Mark these nodes as KNOWN
3. Mark conflicting nodes as KNOWN+NEGATED

### Layer 2: Pattern Activation
1. For each KNOWN node, find edges to morphologic_pattern nodes
2. If edge weight > 0, activate the pattern node
3. Patterns now represent observation-level abstractions

**Example:**
```
Known: {'consolidation', 'air_bronchogram'}
  ↓
Activated patterns: {'alveolar_pattern'} (consolidation→alveolar weight +4)
```

### Layer 3: Syndrome Activation
1. For each activated morphologic_pattern, find edges to radiologic_syndrome nodes
2. If edge weight > 0, activate the syndrome node
3. Syndromes now represent clinical entities

**Example:**
```
Activated patterns: {'alveolar_pattern'}
  ↓
Activated syndromes: {'alveolar_inflammatory_syndrome'} (alveolar_pattern→syndrome weight +4)
```

### Layer 4: Scoring
For each diagnostic_direction node:
- Sum weights of all edges FROM known + activated pattern + activated syndrome nodes TO this direction
- Result: direction_score (float, -30 to 30)
- Higher = more supported by current findings

**Example:**
```
Known: {'consolidation'}
Activated: {'alveolar_pattern', 'alveolar_inflammatory_syndrome'}
Scores:
  organizing_pneumonia: +3 (consolidation) +3 (alveolar_pattern) = +6
  infection_acute: +3 (consolidation) +3 (alveolar_pattern) = +6
  uip_fibrotic_disease: -2 (no fibrosis markers)
```

### Layer 5: Candidate Selection
For each untested characteristic node:
1. Check if node or conflict node is known → SKIP
2. Calculate value = how much this node would differentiate active directions
3. Select node with highest value

**Backward Compatibility:**
- System supports legacy direct observation→direction edges
- Multi-layer path always preferred (when available) for richer reasoning
- Single-layer fallback for patterns without intermediate nodes

## Scaling (V2.0)

**Current Ground Glass Implementation:**
- Patterns: 1 (ground_glass)
- Characteristics: 18 (+9 negations)
- Morphologic patterns: 5
- Radiologic syndromes: 5
- Questions: 9
- Diagnostic directions: 5
- Locations: 8
- **Total nodes: 51**
- **Total edges: 49**

**Multi-Pattern Scaling (Projected):**
- Patterns: 10-20 root patterns
- Characteristics per pattern: 20-50 (some shared across patterns)
- Morphologic patterns: 10-20 (shared abstraction layer)
- Radiologic syndromes: 10-20 (shared abstraction layer)
- Questions: 40-80
- Diagnostic directions: 15-30
- Locations: 10-15
- **Total nodes: 300-800**
- **Total edges: 2000-10000 (still linear growth)**

**Scaling Benefits of V2.0:**
- Intermediate layers reduce direct edge density (from O(n²) to O(n log n) in practice)
- Pattern and syndrome nodes are pattern-agnostic (reusable across multiple root patterns)
- Each new pattern adds only ~10-20 edges to shared intermediate layers
- Clinical semantics encoded at pattern/syndrome level, not at individual finding level
