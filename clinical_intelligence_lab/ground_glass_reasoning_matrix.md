# Ground Glass Reasoning Matrix

**Clinical Framework for Ground Glass Opacity Analysis**

This matrix defines the clinical reasoning space for ground glass patterns.  
It guides scenario generation and helps identify gaps in diagnostic coverage.

---

## Ground Glass Pattern Variations

### 1. Extent
- **Focal** (small, localized area)
- **Multifocal** (several separate areas)
- **Diffuse** (widespread throughout lungs)

### 2. Laterality
- **Unilateral** (one lung)
- **Bilateral** (both lungs)

### 3. Lobar Distribution
- **Upper lobes** (apical, posterior)
- **Middle lobe** (right only)
- **Lower lobes** (basilar, posterior)
- **Perihilar** (central around hilum)

### 4. Distribution Pattern
- **Peripheral** (away from hilum)
- **Central** (around hilum)
- **Subpleural** (next to pleural surface)
- **Peribronchovascular** (around bronchi/vessels)

### 5. Associated Findings
- **No associated findings** (pure ground glass)
- **Consolidation** (denser opacification)
- **Air bronchogram** (visible airways in consolidation)
- **Reticulation** (network pattern overlay)
- **Traction bronchiectasis** (bronchial dilation from fibrosis)
- **Honeycombing** (cystic spaces, indicates advanced fibrosis)
- **Air trapping** (hyperinflation on expiration)
- **Centrilobular nodules** (small nodules at lobule centers)
- **Pleural effusion** (fluid in pleural space)
- **Tree-in-bud** (small airways filled with secretions)

---

## Diagnostic Direction Matrix

### Ground Glass Scenarios → Open Diagnoses

| Scenario Type | OP | Infection | NSIP | HP | UIP/ILD | Safety Issues |
|---|---|---|---|---|---|---|
| **GGO alone** | Possible | Possible | Possible | Possible | Possible | Too ambiguous, needs more data |
| **GGO + consolidation** | ↑ YES | ↑ YES | Possible | Low | Low | Must rule out acute process |
| **GGO + air_bronchogram** | ↑↑ LIKELY | ↑↑ LIKELY | Low | Low | Low | Suggests acute inflammation |
| **GGO + reticulation** | Low | Low | ↑ YES | Possible | ↑ YES | Fibrotic tendency, ask discriminators |
| **GGO + traction_bronchiectasis** | Low | Low | Possible | Low | ↑↑ LIKELY | Strong fibrosis marker |
| **GGO + honeycombing** | No | No | No | No | ↑↑↑ CERTAIN | Advanced fibrosis, UIP likely |
| **GGO + air_trapping** | Low | Possible | Low | ↑↑ LIKELY | Low | HP-specific marker |
| **GGO + centrilobular** | Low | Possible | Low | ↑↑ LIKELY | Low | HP/respiratory bronchiolitis |
| **GGO + pleural_effusion** | Possible | ↑ YES | Low | Low | Low | Must rule out systemic disease |
| **GGO bilateral lower** | Low | Possible | ↑ YES | Possible | ↑ YES | Classic ILD pattern, both inflammatory and fibrotic possible |
| **GGO bilateral upper** | Low | Possible | Low | ↑ YES | Low | HP more common in upper lobes |
| **GGO focal unilateral** | ↑ YES | ↑ YES | Low | Low | Low | Acute process likely, less fibrotic |
| **GGO + no_consolidation + no_retic** | Low | Possible | Possible | Possible | Low | Pure GGO without fibrotic markers |

---

## Diagnostic Questions by Scenario

### When GGO is primary finding:

**Best 1st Question: Consolidation?**
- YES → Favors OP, Infection, acute process
- NO → Favors NSIP, HP, ILD

**Best 2nd Question (if YES to consolidation):**
- Air bronchogram? (YES → OP/Infection)
- Tree-in-bud? (YES → Infection)

**Best 2nd Question (if NO to consolidation):**
- Reticulation? (YES → Fibrosis trend)
- Air trapping? (YES → HP)

**Best 3rd Question (if reticulation found):**
- Traction bronchiectasis? (YES → Fibrosis)
- Subpleural sparing? (YES → NSIP)

**Best 3rd Question (if air trapping found):**
- Centrilobular nodules? (YES → HP)
- Mosaic attenuation? (YES → HP)

---

## Clinical Reasoning by Diagnosis

### Organizing Pneumonia (OP)
- Typical: Consolidation + air bronchogram
- Variant: Peribronchovascular consolidation
- GGO role: Accompanies consolidation, may precede it
- Discriminator: Air bronchogram presence
- Migration: YES (characteristic feature)

### Infection (Bacterial/Viral)
- Typical: Consolidation + tree-in-bud
- Variant: Pure GGO (viral, atypical)
- GGO role: Often combined with consolidation
- Discriminator: Tree-in-bud, clinical symptoms
- Acute: YES (rapid onset)

### NSIP (Non-Specific Interstitial Pneumonia)
- Typical: Bilateral lower GGO + reticulation
- Variant: Subpleural sparing (helpful feature)
- GGO role: Often dominates early
- Discriminator: Traction bronchiectasis absent/mild
- Distribution: Bilateral > unilateral

### Hypersensitivity Pneumonitis (HP)
- Typical: Bilateral GGO + air trapping
- Variant: Centrilobular nodules, mosaic pattern
- GGO role: Often accompanying air trapping
- Discriminator: Air trapping (expiratory imaging)
- Distribution: Upper > lower (inhalation antigen dependent)

### UIP/IPF (Fibrotic ILD)
- Typical: Reticular pattern + honeycombing
- Variant: UIP pattern with traction bronchiectasis
- GGO role: Minimal (fibrotic disease dominates)
- Discriminator: Honeycombing, subpleural basal
- Distribution: Basal > apical

---

## Critical Discrimination Points

### Consolidation Presence
```
If YES (consolidation with GGO):
  → OP, Infection most likely
  → Next: air bronchogram? tree-in-bud? migration?

If NO (pure GGO or minimal consolidation):
  → NSIP, HP, ILD more likely
  → Next: reticulation? air trapping?
```

### Reticulation Presence
```
If YES (GGO + reticulation):
  → Fibrotic disease tendency
  → Next: traction bronchiectasis? honeycombing?

If NO (GGO without reticulation):
  → Inflammatory or acute process
  → Next: consolidation? air trapping?
```

### Traction Bronchiectasis
```
If YES (present with GGO + reticulation):
  → UIP/IPF very likely
  → Next: honeycombing? subpleural location?

If NO (absent):
  → NSIP possible, UIP less likely
  → Next: subpleural sparing? air trapping?
```

### Air Trapping
```
If YES (GGO + air trapping):
  → HP strongly favored
  → Next: centrilobular nodules? mosaic?

If NO (absent):
  → HP less likely
  → Next: reticulation? consolidation?
```

---

## Dangerous Diagnosis Screening

Always screen for:
- **Infection:** Look for consolidation, tree-in-bud, pleural effusion
- **Hemorrhage/Edema:** Look for rapid onset, clinical context, pleural effusion
- **Malignancy:** Look for focal location, absence of fibrotic features
- **Acute respiratory distress:** Look for diffuse GGO, clinical urgency

---

## Scenario Coverage Map

To generate comprehensive scenarios, cover this decision tree:

```
Ground Glass
├── Focal
│   ├── Unilateral
│   │   ├── + Consolidation → OP/Infection
│   │   ├── + Air_bronchogram → OP/Infection
│   │   ├── - Consolidation → ?
│   │   └── - Associated_findings → ?
│   └── Bilateral
│       ├── Upper → HP?
│       ├── Lower → ILD?
│       └── Perihilar → ?
├── Multifocal
│   ├── Bilateral → ILD/HP?
│   ├── + Reticulation → Fibrosis?
│   └── + Tree_in_bud → Infection?
└── Diffuse
    ├── + Bilateral_lower → NSIP/UIP?
    ├── + Air_trapping → HP?
    └── + Honeycombing → UIP certain
```

---

## Expected Answer Patterns

### After 1 Question (Consolidation?):
- 40% → OP/Infection territory
- 60% → ILD/HP territory

### After 2 Questions (consolidation + reticulation?):
- 30% → OP (consolidation YES)
- 20% → Infection (consolidation YES + tree-in-bud)
- 25% → NSIP (reticulation YES, no traction)
- 15% → HP (air trapping YES)
- 10% → UIP (reticulation YES + traction YES)

### After 3 Questions:
- Typically narrows to 2-3 most likely diagnoses
- Remaining questions focus on discriminators

---

## Red Flags Requiring Immediate Escalation

- ✗ Consolidation + no air bronchogram (unclear etiology)
- ✗ Rapid change (may indicate infection or hemorrhage)
- ✗ Pleural effusion with GGO (systemic disease or infection)
- ✗ Asymmetric pattern (focal process, malignancy concern)
- ✗ Clinical distress + diffuse GGO (acute respiratory distress)

---

## Reasoning Confidence Levels

| Pattern | Confidence | Next Steps |
|---|---|---|
| Honeycombing + subpleural + bilateral lower | 95% UIP | Confirm with traction |
| GGO + air_bronchogram + consolidation | 90% OP or Infection | Tree-in-bud distinguishes |
| GGO + air_trapping + centrilobular | 85% HP | Confirm with clinical history |
| Bilateral lower GGO + reticulation + no traction | 80% NSIP | Check for subpleural sparing |
| Focal unilateral GGO | 60% Acute process or focal disease | Requires multiple discriminators |
| Pure GGO no associated findings | 40% Too early to commit | Must ask more questions |

---

## Matrix Use in Scenario Generation

This matrix guides:
1. **Which combinations to test** (ensure coverage of all diagnostic paths)
2. **What questions to expect** (validate system asks appropriate discriminators)
3. **What answers should mean** (if YES → which diagnosis favored)
4. **Risk identification** (which scenarios are ambiguous or dangerous)
5. **Completeness** (have we covered all major variations?)

20 scenarios should sample this space systematically.
