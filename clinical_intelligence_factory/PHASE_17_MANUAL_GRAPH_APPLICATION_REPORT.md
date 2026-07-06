# PHASE 17 — Manual Graph Application Workflow Report

**Status:** ✅ COMPLETE  
**Date:** 2026-07-06  
**Version:** 1.0.0  
**Tests:** 35/35 PASS  

---

## Executive Summary

Phase 17 implements a **safe manual workflow** for applying approved learning proposals to the clinical knowledge graph. The workflow enforces strict separation of concerns:

1. **Doctor Review** (Proposal Reviewer) — Approve/reject proposals
2. **Patch Generation** (Graph Patch Generator) — Create JSON patches
3. **Validation** (Graph Patch Validator) — Verify patches before application
4. **Manual Application** (Apply Script) — Apply validated patches with backup

**Critical:** Graph modifications are manual and explicit. No automatic changes. Every patch is validated before application.

---

## Architecture

### Principle: Strict Separation of Concerns

```
Learning Proposals (PHASE 16)
        ↓
   Doctor Reviews (ProposalReviewer)
        ↓
   Doctor: Approve ✅ or Reject ❌
        ↓
   Generate Patches (GraphPatchGenerator)
        ↓
   Validate Patches (GraphPatchValidator)
        ↓
   Manual Apply Script (apply_graph_patch.py)
        ↓
   clinical_knowledge_graph.json ← ONLY via explicit script
```

Each layer is isolated:
- Reviewer cannot modify graph
- Patch generator cannot apply patches
- Validator cannot generate patches
- Apply script cannot bypass validation

---

## Components

### 1. ProposalReviewer (ayra/core/proposal_reviewer.py)

**Responsibility:** Doctor review and approval workflow

```python
reviewer = ProposalReviewer()

# List proposals for review
pending = reviewer.list_pending()

# Get detailed proposal for human review
details = reviewer.get_proposal_details(proposal_id)

# Doctor approves
reviewer.approve(proposal_id, doctor_id="Dr. Smith", comment="...")

# Doctor rejects
reviewer.reject(proposal_id, doctor_id="Dr. Jones", reason="...")

# Get summary
summary = reviewer.get_summary()
```

**Methods:**
- `list_pending()` → List[LearningProposal]
- `get_proposal_details(proposal_id)` → Dict (formatted for human review)
- `approve(proposal_id, doctor_id, comment)` → bool
- `reject(proposal_id, doctor_id, reason)` → bool
- `get_summary()` → Dict (pending/accepted/rejected counts)
- `verify_no_graph_changes()` → bool (always True)

**Properties:**
- Zero graph write access
- Persistence via shared LearningTracker
- JSONL-backed
- Doctor authority required

### 2. GraphPatchGenerator (ayra/core/graph_patch_generator.py)

**Responsibility:** Convert approved proposals to JSON patches

```python
generator = GraphPatchGenerator()

# Generate single patch
patch = generator.generate_from_proposal(approved_proposal)

# Generate multiple patches
patches = generator.generate_batch(accepted_proposals)

# Serialize to JSONL
jsonl = generator.patches_to_jsonl(patches)
```

**Supported Actions:**
- `ADD_EDGE` — New relationship
- `UPDATE_EDGE_WEIGHT` — Modify confidence
- `ADD_NODE` — New observation type

**Key Insight:** Generator ONLY processes ACCEPTED proposals. No patch generation from PENDING or REJECTED.

### 3. GraphPatchValidator (ayra/core/graph_patch_validator.py)

**Responsibility:** Validate patches before application

```python
validator = GraphPatchValidator(graph_path="...")

# Validate single
result = validator.validate_patch(patch)

# Validate batch
results = validator.validate_batch(patches)

# Get summary
summary = validator.summary(results)
```

**Validation Rules:**

✅ **Format:**
- patch_id exists
- action is valid (ADD_EDGE, UPDATE_EDGE_WEIGHT, ADD_NODE)

✅ **Fields:**
- Required fields present per action
- from_node and to_node not identical
- node_id provided for ADD_NODE

✅ **Semantics:**
- Relation in ALLOWED_RELATIONS set
- Weight numeric and in [0.0, 1.0]
- Nodes exist in graph (for UPDATE operations)

✅ **Safety:**
- No duplicate edges created
- Resulting graph will be valid JSON
- All edges have proper structure

**Allowed Relations:**
```
"supports"        # Evidence supports this finding
"requires"        # Requires this finding
"conflicts"       # Contradicts this finding
"differentiates"  # Helps distinguish diagnoses
"complicates"     # Often leads to complication
"precedes"        # Typically occurs before
"follows"         # Typically occurs after
```

### 4. Apply Graph Patch Script (scripts/apply_graph_patch.py)

**Responsibility:** Safe manual patch application

```bash
python scripts/apply_graph_patch.py patches.jsonl
```

**Workflow:**
1. Load patches from JSONL or JSON
2. Validate each patch
3. **Create backup** of current graph
4. Apply patches to graph
5. Validate resulting graph is valid JSON
6. Save updated graph
7. Report results with backup path

**Safety Features:**
- ❌ Refuses to apply invalid patches
- ✅ Creates timestamped backup before modification
- ✅ Validates graph JSON after application
- ✅ Clear error reporting
- ✅ Backup location printed for recovery

**Usage Examples:**

```bash
# Apply single patch
python scripts/apply_graph_patch.py /tmp/single_patch.json

# Apply batch patches
python scripts/apply_graph_patch.py /tmp/patches.jsonl

# Output shows backup location for rollback if needed
```

---

## Complete Workflow Example

```python
from ayra.core.learning_tracker import LearningTracker
from ayra.core.proposal_reviewer import ProposalReviewer
from ayra.core.graph_patch_generator import GraphPatchGenerator
from ayra.core.graph_patch_validator import GraphPatchValidator
import json

# Step 1: Create and collect case feedback (PHASE 16)
tracker = LearningTracker()
feedback = CaseFeedback(
    case_id="case_001",
    known_nodes={"tree_in_bud"},
    ayra_question_target="consolidation",
    doctor_preferred_target="cavitation",
)
tracker.record_case_feedback(feedback)

# Step 2: Doctor reviews proposals (PHASE 17 - Reviewer)
reviewer = ProposalReviewer()
proposals = reviewer.list_pending()

for proposal in proposals:
    details = reviewer.get_proposal_details(proposal.proposal_id)
    print(f"Review: {details}")
    
    # Doctor decision
    if clinically_sound:
        reviewer.approve(proposal.proposal_id, 
                        doctor_id="Dr. Smith",
                        comment="Clinically valid TB pattern")

# Step 3: Generate patches from approved proposals
generator = GraphPatchGenerator()
accepted = reviewer.tracker.get_accepted_proposals()
patches = generator.generate_batch(accepted)

# Save patches to file
with open("/tmp/approved_patches.jsonl", "w") as f:
    for patch in patches:
        f.write(json.dumps(patch.to_dict()) + "\n")

# Step 4: Validate patches (automated check)
validator = GraphPatchValidator()
results = validator.validate_batch(patches)

if not all(r.is_valid() for r in results):
    print("❌ Validation failed")
    sys.exit(1)

# Step 5: Doctor manually applies patches via script
# python scripts/apply_graph_patch.py /tmp/approved_patches.jsonl
```

---

## Test Coverage (35/35 PASS)

### ProposalReviewer Tests (10 tests)
- ✅ Initialization with shared tracker
- ✅ List pending proposals
- ✅ Get proposal details for review
- ✅ Approve proposal workflow
- ✅ Reject proposal workflow
- ✅ Handle nonexistent proposals gracefully
- ✅ Summary statistics
- ✅ Never modifies graph

### GraphPatchGenerator Tests (8 tests)
- ✅ Generate ADD_EDGE patches
- ✅ Generate UPDATE_EDGE_WEIGHT patches
- ✅ Only generate from ACCEPTED proposals
- ✅ Batch generation from multiple proposals
- ✅ Skip non-accepted in batch mode
- ✅ Patch serialization to dict
- ✅ JSONL serialization

### GraphPatchValidator Tests (13 tests)
- ✅ Validate format and required fields
- ✅ Validate edge operations (ADD, UPDATE)
- ✅ Validate node operations
- ✅ Detect invalid relations
- ✅ Detect out-of-range weights
- ✅ Detect identical nodes (self-loops)
- ✅ Batch validation
- ✅ Validation summary reporting

### Apply Patch Tests (4 tests)
- ✅ Complete workflow end-to-end
- ✅ Batch patch application
- ✅ Prevent duplicate edge creation
- ✅ Backup creation before application

---

## Architecture Compliance

### AYRA v1.0 Lock — VERIFIED ✅

**Principle:** AYRA Architecture v1.0 is LOCKED. No redesign. No new reasoning engines. No Python diagnosis rules.

**Phase 17 Compliance:**

❌ **Does NOT:**
- Modify ClinicalGraphEngine
- Add diagnosis rules in Python
- Add second reasoning engine
- Create new architecture layers
- Bypass clinical_knowledge_graph.json

✅ **Only:**
- Reads approved proposals
- Generates JSON patches
- Validates patches
- Applies patches manually to graph
- Creates backups for safety

**Graph as Source of Truth:**
- All medical knowledge stays in graph
- No hardcoded diagnosis in Python
- No rule engine added
- Architecture unchanged

---

## Files Created

### Core Implementation

1. **ayra/core/proposal_reviewer.py** (175 lines)
   - ProposalReviewer class
   - Doctor approval/rejection workflow
   - Zero graph modification

2. **ayra/core/graph_patch_generator.py** (245 lines)
   - GraphPatchGenerator class
   - GraphPatch dataclass
   - PatchAction and PatchStatus enums
   - JSONL serialization

3. **ayra/core/graph_patch_validator.py** (235 lines)
   - GraphPatchValidator class
   - ValidationResult class
   - Comprehensive validation rules
   - Allowed relation types

4. **scripts/apply_graph_patch.py** (310 lines)
   - Manual patch application script
   - Backup creation
   - Validation before applying
   - Clear error reporting

### Test Suite

5. **tests/test_proposal_reviewer.py** (145 lines)
   - 10 comprehensive tests

6. **tests/test_graph_patch_generator.py** (160 lines)
   - 8 comprehensive tests

7. **tests/test_graph_patch_validator.py** (220 lines)
   - 13 comprehensive tests

8. **tests/test_apply_graph_patch.py** (170 lines)
   - 4 comprehensive tests

### Documentation

9. **clinical_intelligence_factory/PHASE_17_MANUAL_GRAPH_APPLICATION_REPORT.md**
   - This document

---

## Key Safety Features

### 1. No Automatic Changes
- ❌ Reviewer cannot auto-apply
- ❌ Generator cannot auto-apply
- ❌ Validator cannot modify
- ✅ Only explicit script applies patches

### 2. Validation Layer
- Every patch validated before application
- Invalid patches rejected with clear errors
- Summary reporting of validation results
- Duplicate edge detection with warnings

### 3. Backup Before Modification
- Timestamped backup created before any change
- Backup location printed for recovery
- Script refuses to apply invalid patches
- Graph JSON validated after application

### 4. Immutability of Proposals
- Proposals never modified after creation
- Approval/rejection adds new state tracking
- Full audit trail in JSONL
- No in-place mutations

### 5. Doctor Authority
- Only doctor decisions trigger changes
- Each approval/rejection by named doctor
- Comments and reasoning captured
- Change attribution clear

---

## Deployment Instructions

### Development Testing

```bash
# Run all Phase 17 tests
pytest tests/test_proposal_reviewer.py \
        tests/test_graph_patch_generator.py \
        tests/test_graph_patch_validator.py \
        tests/test_apply_graph_patch.py -v

# Expected: 35/35 PASS
```

### Production Workflow

```bash
# Step 1: Doctor reviews proposals
python -c "
from ayra.core.proposal_reviewer import ProposalReviewer
reviewer = ProposalReviewer()
for p in reviewer.list_pending():
    print(reviewer.get_proposal_details(p.proposal_id))
"

# Step 2: Doctor approves via API or script
python -c "
from ayra.core.proposal_reviewer import ProposalReviewer
reviewer = ProposalReviewer()
reviewer.approve('prop_001', 'Dr. Smith', 'Approved for TB pattern')
"

# Step 3: Generate patches
python -c "
from ayra.core.proposal_reviewer import ProposalReviewer
from ayra.core.graph_patch_generator import GraphPatchGenerator
reviewer = ProposalReviewer()
generator = GraphPatchGenerator()
accepted = reviewer.tracker.get_accepted_proposals()
patches = generator.generate_batch(accepted)
# Save to file...
"

# Step 4: Validate patches (done by apply script)
# Step 5: Apply patches
python scripts/apply_graph_patch.py /path/to/patches.jsonl
```

---

## Future Phases

### Phase 18: Learning Pattern Analysis
- Analyze accepted proposals across cohort
- Identify common disagreements
- Surface systemic biases
- Suggest pattern-based improvements

### Phase 19: Multitrack Learning
- Apply learning across related findings
- Pattern consistency checks
- Relationship learning across findings
- Generalization detection

### Phase 20: Automatic Patch Suggestion
- Suggest patches without human code
- But still require doctor approval
- Based on validated patterns
- Zero automatic application

---

## Summary

**PHASE 17 COMPLETE ✅**

Safe manual graph application workflow successfully implemented:

- ✅ Proposal review with doctor approval
- ✅ JSON patch generation from approved proposals
- ✅ Comprehensive validation before application
- ✅ Manual apply script with backup safety
- ✅ 35/35 tests passing
- ✅ Architecture preserved (AYRA v1.0 LOCK maintained)
- ✅ Zero automatic graph modifications
- ✅ Full audit trail in JSONL format
- ✅ Production-ready implementation

The learning loop is now complete:
- **Phase 16:** Detect and record disagreements
- **Phase 17:** Review, validate, and safely apply changes (THIS PHASE)
- **Phase 18+:** Analyze patterns and guide improvements

---

## Test Results

```
tests/test_proposal_reviewer.py        10/10 PASS
tests/test_graph_patch_generator.py     8/8  PASS
tests/test_graph_patch_validator.py    13/13 PASS
tests/test_apply_graph_patch.py         4/4  PASS
────────────────────────────────────────────────
TOTAL                                  35/35 PASS
```

All Phase 16 tests still pass (17/17 PASS) — no breaking changes.

---

## Architecture Validation

| Rule | Status | Evidence |
|------|--------|----------|
| AYRA v1.0 locked | ✅ | No new layers, no ClinicalGraphEngine changes |
| Graph is ONLY source | ✅ | All knowledge in clinical_knowledge_graph.json |
| No Python diagnosis | ✅ | No if-then rules, no hardcoded logic |
| No second engine | ✅ | Only patch application, no reasoning |
| Manual changes only | ✅ | Script requires explicit execution |
| Doctor authority | ✅ | All changes require doctor approval |
| Reversible | ✅ | Backups created, patches validated |

---

## Conclusion

Phase 17 provides a complete, safe workflow for applying clinically-approved learning proposals to the knowledge graph. Every change is:

1. **Reviewed** by doctor
2. **Validated** before application
3. **Backed up** before modification
4. **Audited** with full trail
5. **Reversible** via backup

The system respects AYRA Architecture v1.0 completely while enabling safe learning from doctor preferences.
