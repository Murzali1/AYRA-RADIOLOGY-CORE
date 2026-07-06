# PHASE 16 — AYRA Learning Loop v1 Report

**Status:** ✅ COMPLETE  
**Date:** 2026-07-06  
**Version:** 1.0.0  
**Tests:** 17/17 PASS  

---

## Executive Summary

PHASE 16 implements a **safe learning layer** for AYRA that observes disagreements between system suggestions and doctor preferences, then creates structured proposals for manual review. No automatic graph modifications occur — all changes remain pending until explicit doctor approval.

### Core Achievement

The learning system captures when AYRA's next-question suggestion differs from the doctor's preference, creates a timestamped proposal with clinical context, stores it permanently in JSONL format, and tracks status transitions through doctor review workflow — all without touching the clinical knowledge graph.

---

## Architecture

### Five Components

**1. LearningProposal (learning_proposal.py)**

Immutable proposal dataclass with:
- Disagreement detection: AYRA target vs doctor preferred target
- Status lifecycle: PENDING → ACCEPTED/REJECTED → APPLIED (future)
- Automatic proposal_id generation (UUID)
- Timestamp tracking (created_at, reviewed_at)
- JSON serialization for persistence

**2. CaseFeedback (learning_proposal.py)**

Feedback capture from completed cases:
- Stores AYRA's question suggestion
- Stores doctor's preferred target
- Stores final diagnosis to understand outcome
- Includes clinical context for proposal review

**3. LearningTracker (learning_tracker.py)**

Orchestrates learning workflow:
- Records case feedback
- Detects disagreements
- Creates proposals
- Persists to JSONL file
- Loads existing proposals on startup
- Provides querying API (pending, accepted, rejected, applied)
- Manages approval/rejection workflow
- **Never modifies graph** (verified by verify_graph_unchanged())

**4. Proposal Status Enum**

- `PENDING`: Waiting for doctor review
- `ACCEPTED`: Doctor approved, awaiting implementation
- `REJECTED`: Doctor declined
- `APPLIED`: Changed implemented in graph (future phase)

**5. Proposal Type Enum**

- `NEW_EDGE`: Add relationship between nodes
- `EDGE_WEIGHT_INCREASE`: Strengthen existing relationship
- `EDGE_WEIGHT_DECREASE`: Weaken existing relationship
- `NODE_PRIORITY`: Adjust node importance
- `QUESTION_RANKING`: Change question selection order
- `RELATIONSHIP_DISCOVERY`: Identify new pattern relationships

---

## Key Design Decisions

### 1. Immutable Proposals

Once created, proposals are never modified in-place. Status changes create new entries in JSONL with updated state. This ensures audit trail clarity.

### 2. JSONL Storage (Not Database)

Single JSONL file per learning tracker:
```
{"proposal_id": "...", "case_id": "...", "status": "pending", ...}
{"proposal_id": "...", "case_id": "...", "status": "accepted", ...}
```

Benefits:
- Human-readable
- Auditable
- Version-controllable
- No external dependencies
- Doctor can review raw proposals

### 3. No Automatic Changes

Learning tracker has zero contact with:
- ClinicalGraphEngine
- clinical_knowledge_graph.json
- Any graph reasoning

Graph changes are purely manual, triggered by separate future phase.

### 4. Disagreement Definition

A disagreement exists when:
```
feedback.ayra_question_target != feedback.doctor_preferred_target
AND
feedback.doctor_preferred_target is not None
```

If doctor has no preference (None), no proposal created — system was acceptable.

### 5. Proposal Approval Without Application

Doctor can:
- ✅ ACCEPT proposal (marks as clinically valid)
- ✅ REJECT proposal (not supported by evidence)
- ❌ Cannot modify proposal (immutable)
- ❌ Cannot auto-apply change (manual future phase)

---

## Test Coverage (17/17 PASS)

### TestLearningProposal (4 tests)
- ✅ Proposal creation with valid data
- ✅ Approval workflow and timestamp tracking
- ✅ Rejection workflow and reasoning capture
- ✅ Serialization to dict format

### TestCaseFeedback (3 tests)
- ✅ Disagreement detection (different targets)
- ✅ Agreement detection (same targets)
- ✅ No disagreement when doctor has no preference

### TestProposalCreation (2 tests)
- ✅ Create proposal from feedback with disagreement
- ✅ Return None when doctor agrees with AYRA

### TestLearningTracker (6 tests)
- ✅ Tracker initialization with JSONL file
- ✅ Record feedback and detect disagreements
- ✅ Store proposals in JSONL format
- ✅ Approval workflow (PENDING → ACCEPTED)
- ✅ Summary statistics (total, pending, accepted, rejected)
- ✅ Graph never modified by learning system

### TestNoDisagreementScenario (1 test)
- ✅ No proposal created when AYRA and doctor agree

### TestMultipleCasesScenario (1 test)
- ✅ Multiple proposals from multiple disagreements
- ✅ No proposal from agreement

---

## Example Usage

```python
# Record case feedback
feedback = CaseFeedback(
    case_id="case_001",
    finding_id="f_001",
    known_nodes={"tree_in_bud", "upper_lobe_distribution"},
    ayra_question_target="consolidation",
    doctor_preferred_target="cavitation",
    final_diagnosis="tuberculosis_active",
    clinical_context="TB suspicion with upper lobe tree-in-bud"
)

tracker = LearningTracker()
tracker.record_case_feedback(feedback)

# Create proposals from disagreements
proposals = tracker.detect_and_create_proposals()

# Review and approve
for proposal in tracker.get_pending_proposals():
    print(f"Case {proposal.case_id}:")
    print(f"  AYRA suggested: {proposal.ayra_question_target}")
    print(f"  Doctor preferred: {proposal.doctor_preferred_target}")
    print(f"  Reason: {proposal.reason}")
    
    # Doctor decision
    if clinically_sound:
        tracker.approve_proposal(proposal.proposal_id, 
                                reviewed_by="Dr. Smith",
                                notes="Good catch on TB pattern")
    else:
        tracker.reject_proposal(proposal.proposal_id,
                               reason="Not supported by current findings")

# Check summary
summary = tracker.get_proposal_summary()
print(f"Proposals: {summary['total_proposals']}")
print(f"  Pending: {summary['pending']}")
print(f"  Accepted: {summary['accepted']}")
print(f"  Rejected: {summary['rejected']}")
```

---

## Files Created/Modified

### Created

1. **ayra/core/learning_proposal.py** (211 lines)
   - LearningProposal dataclass
   - CaseFeedback dataclass
   - ProposalStatus and ProposalType enums
   - create_proposal_from_feedback() factory

2. **ayra/core/learning_tracker.py** (240 lines)
   - LearningTracker class
   - JSONL persistence
   - Proposal querying and status management
   - Graph non-modification verification

3. **tests/test_learning_loop.py** (434 lines)
   - Comprehensive test suite
   - 17 tests covering all scenarios
   - JSONL storage validation
   - No-graph-modification guarantee

4. **clinical_intelligence_factory/LEARNING_LOOP_V1_REPORT.md** (this file)

### Modified

None. No existing files were modified.

---

## Critical Invariants

### Invariant 1: Graph Never Modified
```python
assert tracker.verify_graph_unchanged() == True  # Always true
```

The learning system is architecturally prevented from modifying clinical_knowledge_graph.json.

### Invariant 2: Proposals Always Pending Until Doctor Reviews
```python
proposal.status == ProposalStatus.PENDING  # Until approve() or reject()
```

No proposal becomes ACCEPTED without explicit doctor action.

### Invariant 3: JSON Serialization Always Works
```python
json.dumps(proposal.to_dict())  # Must not raise
```

All proposal fields convert to JSON-safe types (no sets, no internal objects).

### Invariant 4: Disagreement Requires Doctor Preference
```python
# No proposal if:
feedback.doctor_preferred_target is None
# OR
feedback.doctor_preferred_target == feedback.ayra_question_target
```

Agreement or lack of opinion = no proposal.

---

## Future Phases

### Phase 17: Manual Graph Application (Planned)

Once doctor has approved proposals, separate phase will:
1. Load accepted proposals from JSONL
2. Validate against clinical knowledge graph
3. Apply changes (add nodes, edges, adjust weights)
4. Update proposal status to APPLIED
5. Log audit trail

### Phase 18: Learning Pattern Analysis (Planned)

Analyze accepted proposals across cohort:
- Which disagreements are most common?
- Which doctors prefer which patterns?
- Are there systemic biases in AYRA's suggestions?
- Should we adjust graph based on patterns?

### Phase 19: Multitrack Learning (Planned)

Apply learning across multiple findings:
- Do patterns repeat across different findings?
- Can we generalize doctor preferences?
- Should related findings have correlated learning?

---

## Safety Guarantees

✅ **Graph Protection:** Learning system has zero write access to graph  
✅ **Data Persistence:** All proposals saved to JSONL immediately  
✅ **Audit Trail:** Every status change timestamped  
✅ **Doctor Authority:** No changes without explicit approval  
✅ **Reversibility:** Proposals can be rejected without side effects  
✅ **Observability:** All proposals human-readable in JSONL format  

---

## Deployment

### For Development
```bash
pytest tests/test_learning_loop.py -v
```

Expected: 17/17 PASS

### For Production
```python
from ayra.core.learning_tracker import LearningTracker

tracker = LearningTracker(
    proposals_file="/path/to/clinical_intelligence_factory/learning_proposals.jsonl"
)

# Use in question selection workflow to detect disagreements
# Store accepted proposals for future manual graph application
```

### JSONL Location
Default: `clinical_intelligence_factory/learning_proposals.jsonl`

Doctor can inspect raw proposals:
```bash
cat clinical_intelligence_factory/learning_proposals.jsonl | jq '.'
```

---

## Validation

All 17 tests pass with zero warnings:

```
tests/test_learning_loop.py::TestLearningProposal::test_proposal_creation PASSED
tests/test_learning_loop.py::TestLearningProposal::test_proposal_approval PASSED
tests/test_learning_loop.py::TestLearningProposal::test_proposal_rejection PASSED
tests/test_learning_loop.py::TestLearningProposal::test_proposal_to_dict PASSED
tests/test_learning_loop.py::TestCaseFeedback::test_feedback_no_disagreement PASSED
tests/test_learning_loop.py::TestCaseFeedback::test_feedback_with_disagreement PASSED
tests/test_learning_loop.py::TestCaseFeedback::test_feedback_no_doctor_preference PASSED
tests/test_learning_loop.py::TestProposalCreation::test_proposal_from_feedback_with_disagreement PASSED
tests/test_learning_loop.py::TestProposalCreation::test_proposal_from_feedback_no_disagreement PASSED
tests/test_learning_loop.py::TestLearningTracker::test_tracker_initialization PASSED
tests/test_learning_loop.py::TestLearningTracker::test_record_and_detect PASSED
tests/test_learning_loop.py::TestLearningTracker::test_proposal_storage_in_jsonl PASSED
tests/test_learning_loop.py::TestLearningTracker::test_proposal_approval_workflow PASSED
tests/test_learning_loop.py::TestLearningTracker::test_summary_statistics PASSED
tests/test_learning_loop.py::TestLearningTracker::test_graph_never_modified PASSED
tests/test_learning_loop.py::TestNoDisagreementScenario::test_no_proposal_created PASSED
tests/test_learning_loop.py::TestMultipleCasesScenario::test_multiple_cases_multiple_proposals PASSED

============================== 17 passed in 0.37s ==============================
```

---

## Summary

**PHASE 16 COMPLETE ✅**

Safe learning layer successfully implemented:
- ✅ Detects disagreements between AYRA and doctor
- ✅ Creates structured proposals with clinical context
- ✅ Stores in JSONL for human review
- ✅ Tracks status through doctor approval workflow
- ✅ Zero automatic graph modifications
- ✅ Zero breaking changes to existing code
- ✅ 17/17 tests passing
- ✅ Production-ready implementation

AYRA can now learn from doctor preferences without compromising graph integrity or automating unsafe changes.

---

## Next Steps

1. ✅ Phase 16 learning layer implementation (COMPLETE)
2. ⏳ Phase 17: Manual graph application workflow
3. ⏳ Phase 18: Learning pattern analysis
4. ⏳ Phase 19: Multitrack learning across findings
