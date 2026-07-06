# AYRA Finding Lifecycle Architecture

**Purpose:** Design a clean lifecycle management system for individual radiological findings.

**Status:** Architecture document (no implementation)

**Date:** 2026-07-06

---

## Core Principle

**AYRA does not reason over the whole study simultaneously.**

AYRA reasons over **one ACTIVE Finding at a time**.

- **Study** orchestrates which Finding is active
- **Graph** reasons about the active Finding
- **Finding** stores and updates its state

This separation enables:
- Clean responsibility boundaries
- Pausable/resumable analysis
- Multi-finding handling without state explosion
- Future finding comparison and merging

---

## Finding Lifecycle

### States

```
NEW
  ↓
ACTIVE
  ↓
EVIDENCE_COLLECTION
  ↓
SUFFICIENT_EVIDENCE
  ↓
COMPLETE
```

### State Definitions

**NEW**
- Finding created by parser
- Not yet being analyzed
- Has observed_nodes from parsing
- No graph reasoning yet

**ACTIVE**
- Study selected this finding for analysis
- Graph is focused on this finding
- Waiting for next question or evidence gap analysis

**EVIDENCE_COLLECTION**
- Graph is actively asking questions
- Collecting evidence relevant to this finding
- unknown_nodes being populated with diagnostic value
- Questions targeted at resolving high-impact gaps

**SUFFICIENT_EVIDENCE**
- No required evidence gaps remain
- No safety-critical evidence gaps remain
- Remaining unknown evidence has network impact below threshold
- Finding is clinically "done"

**COMPLETE**
- Finding closed
- Study may switch to next unfinished finding
- Study records completion timestamp
- Finding archived in study history

---

## State Transition Criteria

### NEW → ACTIVE
- User selects finding OR Study auto-selects next unfinished
- Finding moves to current analysis

### ACTIVE → EVIDENCE_COLLECTION
- Graph begins identifying evidence gaps
- First question is asked

### EVIDENCE_COLLECTION → SUFFICIENT_EVIDENCE
- Evidence gaps addressed
- Completion check passes:
  1. No required evidence missing
  2. No safety evidence missing
  3. Remaining unknown evidence impact < threshold

### SUFFICIENT_EVIDENCE → COMPLETE
- User confirms (optional)
- Or system auto-completes after delay
- Study records completion and switches to next finding

---

## Study Responsibilities

Study is the **orchestrator** of Findings.

### Study Must Know

```python
current_active_finding: Optional[Finding]
completed_findings: List[Finding]
remaining_findings: List[Finding]
```

### Study Methods

- `activate_finding(finding_id)` — Switch to different finding
- `next_finding()` — Auto-select next unfinished finding
- `mark_complete(finding_id)` — Close a finding
- `findings_status()` — Summary of all findings

### Study Never

- ❌ Performs diagnosis
- ❌ Computes network activation
- ❌ Decides evidence gaps
- ❌ Asks questions directly

**Study's job:** Route analysis between findings. Nothing more.

---

## Finding Responsibilities

Finding is a **state container**.

### Finding Owns

```python
finding_id: str
pattern: str                    # What (morphologic)
laterality: Optional[str]       # Where (side)
lobe: Optional[str]            # Where (level)
distributions: List[str]       # Where (spatial)
extent: Optional[str]          # How much
characteristics: List[str]     # Associated features
negations: List[str]           # What's NOT present

# Lifecycle tracking
status: LifecycleState          # NEW, ACTIVE, EVIDENCE_COLLECTION, etc.
observed_nodes: Set[str]       # From parser
negative_nodes: Set[str]       # Things explicitly NOT present
unknown_nodes: Set[str]        # Things we don't know yet
missing_evidence: Set[str]     # High-value gaps identified by graph
```

### Finding Methods

- `add_observed_node(node)` — Parser provides node
- `add_negative_node(node)` — Doctor says X is absent
- `add_unknown_node(node)` — Graph identifies gap
- `remove_unknown_node(node)` — Evidence collected
- `update_status(new_status)` — Lifecycle progression

### Finding Never

- ❌ Computes activation
- ❌ Decides what to ask
- ❌ Evaluates evidence value
- ❌ Determines completion

**Finding's job:** Store state accurately. Nothing more.

---

## Graph Responsibilities

Graph is the **reasoner** about one Finding.

### Graph Receives

```python
active_finding: Finding
active_nodes: Set[str]          # All nodes from this finding
```

### Graph Computes

- **Activation:** Network propagation for this finding's nodes
- **Diagnostic directions:** What diagnoses are supported?
- **Network impact:** Which unknown nodes have highest value?
- **Next evidence:** Single highest-impact evidence gap

### Graph Returns

```python
next_evidence_node: str         # What to ask about
evidence_gap_value: float       # Network impact of this gap
remaining_gaps: Dict[str, float]  # Other gaps ranked
completion_signal: bool         # Are we done with this finding?
```

### Graph Never

- ❌ Switches findings
- ❌ Stores state
- ❌ Tracks which finding is active
- ❌ Decides completion timeline

**Graph's job:** Reason about one finding. Unchanged from current implementation.

---

## Question Loop (One Finding)

```
Study: "Next finding please"
  ↓
Finding state: ACTIVE
  ↓
Graph: "Here's the finding's nodes"
  ↓
Graph computation:
  - Activation propagation
  - Network impact analysis
  - Evidence gap ranking
  ↓
Graph: "Ask about X (impact: 0.87)"
  ↓
Question asked to doctor
  ↓
Doctor answers
  ↓
Finding: Add node to observed_nodes OR negative_nodes
  ↓
Finding: Remove node from unknown_nodes
  ↓
Finding: Update status if sufficient evidence reached
  ↓
Loop back OR
  ↓
Finding: status = COMPLETE
  ↓
Study: next_finding()
```

---

## Finding Completion Criteria

### Do NOT Use Fixed Numbers

❌ WRONG: "Stop after 5 questions"
❌ WRONG: "Stop after 10 nodes are observed"

### DO Use Clinical Completeness

✅ RIGHT: "Stop when all this is true:"

```
1. No REQUIRED evidence gaps remain
   Examples:
   - Location fully specified (laterality answered)
   - Pattern clearly identified
   - Safety questions answered (is this TB? Is this malignancy?)

2. No SAFETY evidence gaps remain
   Examples:
   - No dangerous mimics unexcluded
   - No critical differential diagnoses unexamined

3. Remaining UNKNOWN evidence has impact < threshold
   Example:
   - Unknown nodes exist but each has < 0.1 network impact
   - Answering them wouldn't change reasoning significantly
```

### Completion Check Pseudocode

```
Finding.is_complete():
  if required_evidence_missing():
    return False
  if safety_evidence_missing():
    return False
  for unknown_node in finding.unknown_nodes:
    impact = graph.compute_node_impact(unknown_node)
    if impact > COMPLETION_THRESHOLD:  # e.g., 0.15
      return False
  return True
```

---

## State Machine Diagram

```
┌─────────────────────────────────────────────────┐
│ Parser creates Finding                          │
│ Study receives Finding                          │
└──────────────────┬──────────────────────────────┘
                   │
                   ↓
            ┌──────────────┐
            │    NEW       │
            │ Finding      │
            │ created      │
            └──────┬───────┘
                   │
        Study.activate_finding() called
                   │
                   ↓
            ┌──────────────┐
            │   ACTIVE     │
            │ Graph starts │
            │ reasoning    │
            └──────┬───────┘
                   │
         Graph identifies evidence gaps
                   │
                   ↓
        ┌──────────────────────────┐
        │ EVIDENCE_COLLECTION      │
        │ Questions being asked    │
        │ Nodes being populated    │
        └──────┬──────────────────┘
               │
       Loop: Ask → Answer → Update nodes
               │
               ↓
        Completion check()
        - Required evidence?
        - Safety evidence?
        - Impact threshold?
               │
          (if YES)
               │
               ↓
        ┌──────────────────────────┐
        │ SUFFICIENT_EVIDENCE      │
        │ No more high-value gaps  │
        └──────┬──────────────────┘
               │
          (optional delay or user confirm)
               │
               ↓
        ┌──────────────────────────┐
        │    COMPLETE              │
        │ Finding closed           │
        │ Study switches findings  │
        └──────────────────────────┘
```

---

## Responsibility Matrix

| Action | Study | Finding | Graph | Parser |
|--------|-------|---------|-------|--------|
| Create Finding | - | ✓ | - | ✓ |
| Switch to Finding | ✓ | - | - | - |
| Store state | - | ✓ | - | - |
| Compute activation | - | - | ✓ | - |
| Identify evidence gaps | - | - | ✓ | - |
| Track completion | ✓ | ✓ | - | - |
| Ask questions | ✓ via Graph | - | ✓ | - |
| Receive answers | ✓ | ✓ | - | - |
| Update nodes | - | ✓ | - | - |
| Diagnose | - | - | ✓ | - |

**Key:** Each component has one job. No overlap.

---

## Why This Does NOT Require Engine Redesign

### Current Architecture (Unchanged)

```
ClinicalGraphEngine.choose_next_question(current_findings: Set[str]) → Question

Input:  Set of nodes (from all findings or one finding)
Output: Next question
No knowledge of Study, Finding, or lifecycle
```

### New Layer (Sits On Top)

```
Study owns Findings
  ↓
Study selects current_active_finding
  ↓
Study.all_active_nodes() returns current_finding's nodes
  ↓
Engine.choose_next_question(nodes) — NO CHANGE
  ↓
Answer returned
  ↓
Study routes answer to Finding
  ↓
Finding updates state
  ↓
Study checks completion
  ↓
Loop back to engine
```

**The engine sees exactly the same interface.**

The only difference is:
- OLD: Nodes from all findings (merged)
- NEW: Nodes from one finding at a time (isolated)

**Engine logic: unchanged.**

---

## Finding Lifecycle Enables Future Capabilities

### 1. Pausable Analysis

```python
finding.status = LifecycleState.EVIDENCE_COLLECTION
# ... interrupt ...
study.pause()
# ... later ...
study.resume()
# Same finding, same state, continue from where we left off
```

### 2. Finding Comparison

```python
# With lifecycle, can support:
graph.compare_findings(finding1, finding2)
# "Which finding is more concerning?"
# "How do they relate to each other?"
```

### 3. Finding Merging

```python
# Support merging findings that were incorrectly segmented:
study.merge_findings(finding_id_1, finding_id_2)
# Combine their observed_nodes, unknown_nodes, etc.
```

### 4. Finding Splitting

```python
# Support splitting findings that actually describe two pathologies:
study.split_finding(finding_id, new_finding_data)
```

### 5. Automatic Report Generation

```python
# Per-finding reports (not just aggregate):
for finding in study.completed_findings:
  report_section = finding.generate_report()
  full_report.add_section(report_section)
```

### 6. Temporal Tracking

```python
# Track how findings change across multiple studies:
finding.add_history_point(timestamp, nodes_state)
finding.evolution = [state_t1, state_t2, state_t3]
```

---

## Design Principles

### 1. Single Responsibility

- **Study:** Orchestration
- **Finding:** State storage
- **Graph:** Reasoning
- **Parser:** Extraction

Each does one thing well. No overlap.

### 2. No Engine Changes Required

Engine continues to work exactly as before.
Lifecycle is a wrapper around existing engine.

### 3. Progressive Disclosure

Findings progress through lifecycle based on evidence quality, not arbitrary limits.

### 4. Safety First

Completion requires:
- Required evidence collected
- Safety evidence addressed
- Remaining gaps below impact threshold

### 5. Clinically Sensible

A finding is "done" when an experienced radiologist would be satisfied.
Not when we've asked X questions.
Not when we've found Y nodes.
When the evidence is sufficient.

---

## Example: Two-Finding Workflow

### Initial State

```
Study receives parser output:
  Finding 1: ground_glass, right, upper
  Finding 2: consolidation, left, lower

status quo:
  current_active_finding = None
  completed_findings = []
  remaining_findings = [Finding1, Finding2]
```

### Iteration 1

```
Study.next_finding() → Finding1 (ground_glass right upper)
Finding1.status = ACTIVE

Graph receives:
  {ground_glass, right, upper_lobe_distribution, focal_distribution}

Graph computes:
  - Activation: nodes propagate
  - Next evidence: "Is there consolidation? Is there traction?"
  - Impact ranking

Engine asks: "Do you see consolidation?"
Doctor answers: "No"

Finding1.add_negative_node("consolidation")
Finding1.remove_unknown_node("consolidation")

Completion check:
  - Required evidence (location): YES ✓
  - Safety evidence (TB? malignancy?): Ask more
  
Finding1.status = EVIDENCE_COLLECTION (still collecting)
```

### Iteration 2

```
Graph asks: "Is there traction bronchiectasis?"
Doctor answers: "No"

Finding1.add_negative_node("traction_bronchiectasis")
Finding1.remove_unknown_node("traction_bronchiectasis")

Completion check:
  - Required evidence: YES ✓
  - Safety evidence: YES ✓
  - Remaining gaps impact: 0.08 < threshold (0.15) ✓

Finding1.status = SUFFICIENT_EVIDENCE
→ Finding1.status = COMPLETE

Study.remaining_findings = [Finding2]
Study.completed_findings = [Finding1]
```

### Iteration 3

```
Study.next_finding() → Finding2 (consolidation left lower)
Finding2.status = ACTIVE

Same process for Finding2...
(Ask about characteristics, extent, findings that support/exclude consolidation)

Finding2.status = COMPLETE

Study.remaining_findings = []
Study.completed_findings = [Finding1, Finding2]
```

### Result

All findings analyzed independently with full relationship preservation.

---

## Lifecycle State Transitions (Formal)

```
NEW → ACTIVE
  Trigger: Study.activate_finding(id) OR Study.next_finding()
  Action: Finding marked as current_active_finding
  
ACTIVE → EVIDENCE_COLLECTION
  Trigger: Graph identifies evidence gaps
  Action: First question prepared
  
EVIDENCE_COLLECTION → EVIDENCE_COLLECTION (loop)
  Trigger: Answer received
  Action: Finding.update_nodes(), completion check
  
EVIDENCE_COLLECTION → SUFFICIENT_EVIDENCE
  Trigger: Completion check passes
  Condition:
    - required_evidence_complete() AND
    - safety_evidence_complete() AND
    - remaining_gaps_impact() < threshold
  Action: Finding.status updated
  
SUFFICIENT_EVIDENCE → COMPLETE
  Trigger: User confirm OR system auto-complete
  Action: Study.mark_complete(id)
  
COMPLETE → (Study archives or returns to NEW for next study)
```

---

## Why This Architecture

### Before Finding Lifecycle

```
All findings merged → One big set of nodes → Engine processes entire study
Problem: Multi-finding case becomes "mega-node" mess
```

### After Finding Lifecycle

```
One finding active → Its nodes isolated → Engine reasons about one thing
→ Switch to next finding → Its nodes isolated → Engine reasons cleanly
Problem: Solved. Clean separation.
```

---

## Non-Implementation Notes

This document describes the **architecture** only.

Implementation would require:

1. **Finding class enhancement**
   - Add status tracking
   - Add node set management (observed, negative, unknown)
   
2. **Study class enhancement**
   - Add current_active_finding tracking
   - Add next_finding() method
   - Add completion checking

3. **Orchestration loop**
   - In application layer (not engine)
   - Route Study → active Finding → Engine → Finding update

**The engine itself: UNCHANGED**

---

## Summary

### Finding Lifecycle Provides

✅ Clean state management for individual findings  
✅ Clear routing of analysis (one finding at a time)  
✅ Clinically sensible completion criteria (not arbitrary limits)  
✅ Foundation for future multi-finding workflows  
✅ No engine modifications required  
✅ Backward compatible with existing code  

### Responsibilities Separated

- **Study:** "Which finding should we analyze?"
- **Finding:** "What do we know/not know?"
- **Graph:** "What evidence gap should we address?"
- **Parser:** "What nodes are in the text?"

Each component has one job. The system is extensible, maintainable, and clinically sound.

---

## Future Work (Not This Document)

- Implementation of Finding state tracking
- Implementation of completion check logic
- Automatic Finding comparison
- Automatic Finding merging/splitting
- Multi-study temporal tracking
- Per-finding report generation

All enabled by this architecture. None required for Phase 14 completion.

