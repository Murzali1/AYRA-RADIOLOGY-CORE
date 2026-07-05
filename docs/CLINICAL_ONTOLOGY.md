# AYRA Clinical Ontology V1

**Status:** Active Specification  
**Version:** 1.0  
**Date:** 2026-07-05  
**Authority:** Chief Architect  

---

## Core Principle

**All clinical knowledge lives in the graph.**

Python code MUST NOT contain:
- Hardcoded node names (ground_glass, reticulation, UIP, etc.)
- Clinical logic based on specific findings
- Special-case handling for diagnoses
- Diagnostic rules or algorithms (except graph queries)

Python code MAY ONLY:
- Read node properties from the graph
- Traverse edges according to their weights and types
- Apply generic graph algorithms (activation, scoring, ranking)
- Render node metadata

---

## Ontology Model

Every node in the graph MUST conform to a standard set of fields organized by node type.

### Universal Fields (ALL nodes)

```json
{
  "id": "string (unique identifier)",
  "type": "string (node type)",
  "label_ru": "string (Russian clinical term)",
  "label_en": "string (English clinical term)",
  "description_ru": "string (clinical meaning in Russian)",
  
  "category": "string (semantic category)",
  "visibility": "string (visible|hidden|developer_only)",
  "audit_status": "string (draft|reviewed|validated)",
  
  "layer": "int (0-5, reasoning layer)",
  "clinical_group": "string (observation|morphology|syndrome|...)",
  
  "visual_color": "string (color for visualization)",
  "visual_icon": "string (icon identifier)",
  "importance": "int (1-10 clinical importance)"
}
```

**Required fields for ALL nodes:** id, type, label_ru, label_en, description_ru, category, layer, audit_status

---

## Node Type: Observation (Characteristic)

**Definition:** What the radiologist sees. Observable findings.

**Examples:** ground_glass, consolidation, reticulation, honeycombing, tree_in_bud

**Additional Fields:**

```json
{
  "id": "ground_glass",
  "type": "characteristic",
  "label_ru": "матовое стекло",
  "label_en": "ground glass opacity",
  "description_ru": "Частичное или полное заполнение альвеол жидкостью или клеточным материалом...",
  "category": "observation",
  
  "organ": "lung",
  "system": "respiratory",
  "compartment": "alveolar",
  
  "process_types": [
    "inflammatory",
    "infectious",
    "vascular",
    "neoplastic"
  ],
  
  "possible_causes": [
    {
      "mechanism": "partial_airspace_filling",
      "description": "Частичное заполнение альвеолярного пространства"
    },
    {
      "mechanism": "interstitial_thickening",
      "description": "Утолщение интерстиция легкого"
    },
    {
      "mechanism": "partial_alveolar_collapse",
      "description": "Частичный коллапс альвеол"
    },
    {
      "mechanism": "increased_capillary_blood",
      "description": "Увеличение кровенаполнения капилляров"
    }
  ],
  
  "severity_importance": 7,
  "visibility": "visible",
  "audit_status": "validated"
}
```

**Required fields for Observation:**
- id, type, label_ru, label_en, description_ru
- category (must be "observation")
- organ, system, compartment
- process_types (list of applicable types)
- possible_causes (list with mechanism and description)
- severity_importance (1-10)

**Field Definitions:**

- **organ:** lung, pleura, mediastinum, etc.
- **system:** respiratory, cardiovascular, etc.
- **compartment:** alveolar, interstitial, airway, vascular, pleural, etc.
- **process_types:** inflammatory, fibrotic, infectious, vascular, neoplastic, airway, traumatic, congenital, metabolic, degenerative
- **possible_causes:** List of physiological mechanisms that produce this finding (NOT diagnoses)
- **severity_importance:** 1-10 scale of clinical importance

---

## Node Type: Morphologic Pattern

**Definition:** Intermediate abstraction layer. Observable patterns of tissue/cellular processes.

**Examples:** alveolar_pattern, interstitial_pattern, fibrotic_pattern, bronchiolar_pattern

**Additional Fields:**

```json
{
  "id": "alveolar_pattern",
  "type": "morphologic_pattern",
  "label_ru": "альвеолярный паттерн",
  "label_en": "alveolar pattern",
  "description_ru": "Паттерн, представляющий процесс заполнения альвеолярного пространства...",
  "category": "morphology",
  
  "represents": [
    "mechanism of tissue/cellular involvement"
  ],
  
  "derived_from": [
    "consolidated list of observations that activate this pattern"
  ],
  
  "clinical_meaning": "What does this pattern tell us about the underlying process?",
  "severity_importance": 6,
  "audit_status": "validated"
}
```

**Required fields for Morphologic Pattern:**
- id, type, label_ru, label_en, description_ru
- category (must be "morphology")
- represents (what physiological process this represents)
- derived_from (which observations activate this pattern)
- clinical_meaning (clinical interpretation)

---

## Node Type: Radiologic Syndrome

**Definition:** Syndrome classification layer. Clinical entities.

**Examples:** alveolar_inflammatory_syndrome, fibrosing_ild_syndrome, small_airway_disease_syndrome

**Additional Fields:**

```json
{
  "id": "fibrosing_ild_syndrome",
  "type": "radiologic_syndrome",
  "label_ru": "синдром фиброзирующего интерстициального заболевания",
  "label_en": "fibrosing interstitial lung disease syndrome",
  "description_ru": "Синдром, представляющий хроническое фиброзирующее интерстициальное заболевание легких...",
  "category": "syndrome",
  
  "clinical_goal": "Identify chronic interstitial fibrosis pattern",
  
  "supports_processes": [
    "fibrosis",
    "chronic_inflammation"
  ],
  
  "important_differentials": [
    "uip_fibrotic_disease",
    "nsip",
    "fibrotic_hp"
  ],
  
  "severity_importance": 8,
  "audit_status": "validated"
}
```

**Required fields for Radiologic Syndrome:**
- id, type, label_ru, label_en, description_ru
- category (must be "syndrome")
- clinical_goal (what does this syndrome help us evaluate?)
- supports_processes (what pathological processes does this represent?)
- important_differentials (which directions does this syndrome help distinguish?)

---

## Node Type: Diagnostic Direction

**Definition:** Open diagnostic pathways. Clinical hypotheses to evaluate.

**Examples:** uip_fibrotic_disease, nsip, organizing_pneumonia, hypersensitivity_pneumonitis, infection_acute

**Additional Fields:**

```json
{
  "id": "uip_fibrotic_disease",
  "type": "diagnostic_direction",
  "label_ru": "УИП / фиброзирующее интерстициальное заболевание",
  "label_en": "UIP / fibrotic interstitial lung disease",
  "description_ru": "Диагностическое направление: оценка наличия UIP паттерна...",
  "category": "direction",
  
  "clinical_objective": "Evaluate if findings are consistent with UIP/fibrotic ILD",
  
  "required_confidence": 0.7,
  
  "minimum_required_observations": [
    "honeycombing",
    "traction_bronchiectasis"
  ],
  
  "cannot_be_excluded_by": [
    "absence_of_consolidation",
    "absence_of_air_bronchogram"
  ],
  
  "severity_importance": 9,
  "audit_status": "validated"
}
```

**Required fields for Diagnostic Direction:**
- id, type, label_ru, label_en, description_ru
- category (must be "direction")
- clinical_objective (what are we trying to evaluate?)
- required_confidence (0-1 confidence threshold)
- minimum_required_observations (findings that must be known to diagnose this)
- cannot_be_excluded_by (findings that don't exclude this direction)

---

## Node Type: Required Observation

**Definition:** Prerequisite observations for evaluating a diagnostic direction.

**Examples:** req_uip_honeycombing, req_op_consolidation, req_hp_air_trapping

**Additional Fields:**

```json
{
  "id": "req_uip_honeycombing",
  "type": "required_observation",
  "label_ru": "требуется: сотовая перестройка",
  "label_en": "required: honeycombing",
  "description_ru": "Сотовая перестройка критична для оценки UIP...",
  "category": "requirement",
  
  "required_for_direction": "uip_fibrotic_disease",
  "target_observation": "honeycombing",
  
  "why_required": "Honeycombing is diagnostic hallmark of UIP. Essential for diagnosis.",
  "importance": 10,
  
  "blocks_completion": true,
  
  "alternative_observations": [
    "no_honeycombing"
  ],
  
  "severity_importance": 10,
  "audit_status": "validated"
}
```

**Required fields for Required Observation:**
- id, type, label_ru, label_en, description_ru
- category (must be "requirement")
- required_for_direction (which direction requires this?)
- target_observation (what observation must be evaluated?)
- why_required (clinical justification)
- importance (1-10 priority)
- blocks_completion (does missing this block diagnosis?)
- alternative_observations (what observations would satisfy this requirement?)

---

## Field Validation Rules

### Category Field (All Nodes)

**Valid values:**
- "observation" (for characteristics)
- "morphology" (for morphologic patterns)
- "syndrome" (for radiologic syndromes)
- "direction" (for diagnostic directions)
- "requirement" (for required observations)
- "question" (for questions)
- "location" (for anatomical locations)
- "pattern" (for root patterns)

**Constraint:** category MUST match node type semantically

### Process Types (Observations Only)

**Valid values:**
- inflammatory
- fibrotic
- infectious
- vascular
- neoplastic
- airway
- traumatic
- congenital
- metabolic
- degenerative

**Constraint:** Must be lowercase, must match known list

### Organ/System/Compartment (Observations Only)

**Valid values for organ:** lung, pleura, mediastinum, heart, airways, diaphragm

**Valid values for system:** respiratory, cardiovascular, immunologic, metabolic

**Valid values for compartment:**
- alveolar (within alveolar spaces)
- interstitial (between alveoli)
- airway (conducting or terminal bronchioles)
- vascular (pulmonary circulation)
- pleural (pleural space/layers)
- mediastinal (central chest structures)

**Constraint:** Must be from approved lists

### Audit Status (All Nodes)

**Valid values:**
- "draft" (not yet reviewed)
- "reviewed" (reviewed but not validated)
- "validated" (clinically validated)
- "legacy" (old, kept for backward compatibility)

**Constraint:** All production nodes MUST be at least "reviewed", preferably "validated"

---

## Completeness Checklist

Every node type has minimum required fields:

### Observation Node Completeness ✓
- [ ] id (unique)
- [ ] type == "characteristic"
- [ ] label_ru (non-empty)
- [ ] label_en (non-empty)
- [ ] description_ru (non-empty, >20 chars)
- [ ] category == "observation"
- [ ] organ (from approved list)
- [ ] system (from approved list)
- [ ] compartment (from approved list)
- [ ] process_types (non-empty array, valid values)
- [ ] possible_causes (non-empty array with mechanism + description)
- [ ] severity_importance (1-10)
- [ ] visibility (visible|hidden|developer_only)
- [ ] audit_status (draft|reviewed|validated)
- [ ] layer (0 for observation)
- [ ] clinical_group (observation)
- [ ] visual_color (color name)
- [ ] visual_icon (icon name)

**Total: 18 required fields**

### Morphologic Pattern Node Completeness ✓
- [ ] id (unique)
- [ ] type == "morphologic_pattern"
- [ ] label_ru, label_en, description_ru
- [ ] category == "morphology"
- [ ] represents (non-empty string)
- [ ] derived_from (array of observations)
- [ ] clinical_meaning (non-empty string)
- [ ] severity_importance (1-10)
- [ ] audit_status (validated)
- [ ] layer (1 for morphology)

**Total: 10 required fields**

### Radiologic Syndrome Node Completeness ✓
- [ ] id (unique)
- [ ] type == "radiologic_syndrome"
- [ ] label_ru, label_en, description_ru
- [ ] category == "syndrome"
- [ ] clinical_goal (non-empty)
- [ ] supports_processes (non-empty array)
- [ ] important_differentials (non-empty array)
- [ ] severity_importance (1-10)
- [ ] audit_status (validated)
- [ ] layer (2 for syndrome)

**Total: 10 required fields**

### Diagnostic Direction Node Completeness ✓
- [ ] id (unique)
- [ ] type == "diagnostic_direction"
- [ ] label_ru, label_en, description_ru
- [ ] category == "direction"
- [ ] clinical_objective (non-empty)
- [ ] required_confidence (0-1 float)
- [ ] minimum_required_observations (array)
- [ ] cannot_be_excluded_by (array)
- [ ] severity_importance (1-10)
- [ ] audit_status (validated)
- [ ] layer (3 for direction)

**Total: 11 required fields**

### Required Observation Node Completeness ✓
- [ ] id (unique)
- [ ] type == "required_observation"
- [ ] label_ru, label_en, description_ru
- [ ] category == "requirement"
- [ ] required_for_direction (non-empty)
- [ ] target_observation (non-empty)
- [ ] why_required (non-empty, >20 chars)
- [ ] importance (1-10)
- [ ] blocks_completion (boolean)
- [ ] alternative_observations (array)
- [ ] severity_importance (1-10)
- [ ] audit_status (validated)
- [ ] layer (3.5 for required observation)

**Total: 13 required fields**

---

## Examples

### Example 1: Observation - Ground Glass

```json
{
  "id": "ground_glass",
  "type": "characteristic",
  "label_ru": "матовое стекло",
  "label_en": "ground glass opacity",
  "description_ru": "Участок повышенной плотности в легочной ткани, через который видны сосуды и бронхи",
  "category": "observation",
  
  "organ": "lung",
  "system": "respiratory",
  "compartment": "alveolar",
  
  "process_types": [
    "inflammatory",
    "infectious",
    "vascular",
    "neoplastic"
  ],
  
  "possible_causes": [
    {"mechanism": "partial_airspace_filling", "description": "Частичное заполнение альвеолярного пространства"},
    {"mechanism": "interstitial_thickening", "description": "Утолщение интерстиция"},
    {"mechanism": "partial_alveolar_collapse", "description": "Частичный коллапс альвеол"},
    {"mechanism": "increased_capillary_blood", "description": "Увеличение кровенаполнения"}
  ],
  
  "severity_importance": 7,
  "visibility": "visible",
  "audit_status": "validated",
  
  "layer": 0,
  "clinical_group": "observation",
  "visual_color": "blue",
  "visual_icon": "dot",
  "importance": 7
}
```

### Example 2: Diagnostic Direction - UIP

```json
{
  "id": "uip_fibrotic_disease",
  "type": "diagnostic_direction",
  "label_ru": "УИП / фиброзирующее интерстициальное заболевание легких",
  "label_en": "Usual Interstitial Pneumonia / fibrotic ILD",
  "description_ru": "Диагностическое направление: оценка наличия типичного паттерна UIP",
  "category": "direction",
  
  "clinical_objective": "Determine if imaging findings are consistent with UIP pattern",
  "required_confidence": 0.85,
  
  "minimum_required_observations": [
    "honeycombing",
    "traction_bronchiectasis",
    "subpleural_basal_distribution"
  ],
  
  "cannot_be_excluded_by": [
    "absence_of_consolidation",
    "absence_of_air_bronchogram",
    "younger_age"
  ],
  
  "severity_importance": 9,
  "visibility": "visible",
  "audit_status": "validated",
  
  "layer": 3,
  "clinical_group": "direction",
  "visual_color": "orange",
  "visual_icon": "direction",
  "importance": 9
}
```

### Example 3: Required Observation

```json
{
  "id": "req_uip_honeycombing",
  "type": "required_observation",
  "label_ru": "требуется: сотовая перестройка",
  "label_en": "required: honeycombing",
  "description_ru": "Сотовая перестройка критична для подтверждения UIP паттерна",
  "category": "requirement",
  
  "required_for_direction": "uip_fibrotic_disease",
  "target_observation": "honeycombing",
  
  "why_required": "Honeycombing is diagnostic hallmark of UIP. Hallmark finding that confirms typical UIP pattern.",
  "importance": 10,
  "blocks_completion": true,
  
  "alternative_observations": [
    "no_honeycombing"
  ],
  
  "severity_importance": 10,
  "visibility": "visible",
  "audit_status": "validated",
  
  "layer": 3.5,
  "clinical_group": "requirement",
  "visual_color": "white",
  "visual_icon": "question",
  "importance": 10
}
```

---

## Implementation Rules

### Rule 1: No Clinical Logic in Python

❌ **FORBIDDEN:**
```python
if node['id'] == 'ground_glass' and patient_age < 50:
    risk_level = 'critical'
```

✅ **ALLOWED:**
```python
# Read from ontology
risk_config = node.get('ontology', {})
severity = risk_config.get('severity_importance', 5)
```

### Rule 2: All Knowledge in Graph

❌ **FORBIDDEN:**
```python
# Clinical rules as code
UIP_FINDINGS = {'honeycombing', 'traction_bronchiectasis'}
OP_FINDINGS = {'consolidation', 'air_bronchogram'}
```

✅ **ALLOWED:**
```python
# Read from graph
uip_direction = self.nodes['uip_fibrotic_disease']
required_obs = uip_direction.get('minimum_required_observations', [])
```

### Rule 3: Validation at Load Time

❌ **FORBIDDEN:**
```python
# Validation happens during diagnosis
if answer == 'honeycombing':
    validate(answer)  # Too late!
```

✅ **ALLOWED:**
```python
# Validation happens once at startup
self.validate_graph()  # Checks all ontology fields
```

---

## Versioning

The Clinical Ontology uses semantic versioning:

- **V1.0:** Initial ontology with 18+ fields per node type
- **V1.1+:** Additional fields, new process types, extended descriptions
- **V2.0:** Breaking changes (restructure node types, new required fields)

Current version: **V1.0** (this document)

---

## Evolution Path

### Phase 1 (Current - V1.0)
- Define ontology fields
- Add minimal required fields to graph
- Validate with ontology_validator.py

### Phase 2 (Future)
- Migrate all informal descriptions to structured ontology
- Add complete process_types to all observations
- Populate all possible_causes for each finding

### Phase 3 (Future)
- Connect ontology to external standards (SNOMED CT, RadLex)
- Add mapping to ICD-10/ICD-11
- Standardize terminology across languages

---

## Conclusion

The Clinical Ontology ensures that:
1. **All clinical knowledge is explicit** (not hidden in code)
2. **All knowledge is traceable** (query graph, not Python logic)
3. **All knowledge is auditable** (audit_status on every node)
4. **All knowledge is maintainable** (change one place, affects everywhere)

This ontology is the foundation for moving AYRA from a code-driven system to a **knowledge-driven system**.

---

**Document Author:** Chief Architect  
**Status:** Ready for Implementation  
**Authority:** Architectural Specification
