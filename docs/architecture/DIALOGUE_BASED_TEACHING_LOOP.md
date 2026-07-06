# Dialogue-Based Clinical Teaching Loop (PHASE 19)

**Version:** 1.0.0  
**Date:** 2026-07-06  
**Status:** Operational  
**Purpose:** Enable doctors to teach AYRA through natural dialogue without automatic graph modification

---

## Executive Summary

The Dialogue-Based Teaching Loop allows radiologists to propose new clinical relationships to AYRA during natural case discussion. Doctor statements are parsed for clinical content, proposals are created for doctor confirmation, and confirmed proposals feed into the Phase 17 (Manual Graph Application) workflow.

**Core Principle:** Teaching happens through dialogue → proposals → confirmation → graph changes, NOT through direct graph modification.

---

## Architecture

### Data Flow

```
Doctor Statement
  ↓
[DialogueTeachingParser]
  ├─ Extract findings
  ├─ Extract diagnoses
  ├─ Detect relationship type
  └─ Estimate confidence
  ↓
[DialogueTeachingManager]
  ├─ Check for clinical content
  ├─ Check for exactly 1 finding + 1 diagnosis
  └─ Create DialogueProposalPending (status: pending_confirmation)
  ↓
Doctor Reviews Proposal
  ├─ Confirm: DialogueProposalPending.status = "confirmed"
  └─ Reject: DialogueProposalPending.status = "rejected"
  ↓
[Convert to LearningProposal]
  └─ Only confirmed proposals convert
  ↓
[Phase 17 Workflow]
  ├─ Validation
  ├─ Graph patch generation
  └─ Manual application
  ↓
clinical_knowledge_graph.json
```

### Core Components

#### 1. DialogueStatement

Captures raw doctor teaching statement with parsed clinical content.

```python
@dataclass
class DialogueStatement:
    statement_id: str
    case_id: str
    raw_statement: str          # Exact doctor words
    doctor_id: str
    source: DialogueTeachingSource
    timestamp: str
    
    mentioned_findings: Set[str]        # Extracted finding nodes
    mentioned_diagnoses: Set[str]       # Extracted diagnosis nodes
    relationship_type: RelationshipType # EVIDENCE, CONFLICT, SAFETY, SYNDROME
    confidence: float                   # 0.0-1.0 confidence estimate
```

#### 2. DialogueTeachingParser

Parses natural language statements to extract clinical relationships.

```python
parser = DialogueTeachingParser()

# Parses statement to extract:
statement = parser.parse_statement(dialogue_statement)
# - mentioned_findings (ground_glass, consolidation, etc.)
# - mentioned_diagnoses (UIP, TB, pneumonia, etc.)
# - relationship_type (EVIDENCE, CONFLICT, etc.)
# - confidence (0.0-1.0)
```

**Capabilities:**
- Extracts finding mentions with aliases (ground glass, GGO, consolidation, etc.)
- Extracts diagnosis mentions with aliases (TB, UIP, HP, etc.)
- Detects relationship type from keywords
- Estimates doctor confidence from language certainty

**Aliases Supported:**
- Findings: ground_glass, consolidation, reticulation, honeycombing, tree_in_bud, cavitation, traction_bronchiectasis, lobes, distributions
- Diagnoses: UIP, tuberculosis, pneumonia, septic_pneumonia, organizing_pneumonia, hypersensitivity_pneumonitis, malignancy, lymphoma

#### 3. DialogueProposalPending

Proposal awaiting doctor confirmation before becoming LearningProposal.

```python
@dataclass
class DialogueProposalPending:
    proposal_id: str
    dialogue_statement_id: str
    raw_statement: str                  # What doctor said
    doctor_id: str
    
    from_finding: str                   # Finding node
    to_diagnosis: str                   # Diagnosis node
    relationship_type: RelationshipType
    
    status: str                         # pending_confirmation, confirmed, rejected
    confirmed_by: str
    confirmation_timestamp: Optional[str]
    rejection_reason: str
    created_at: str
```

**Methods:**
- `to_learning_proposal(case_id)` → LearningProposal (only if confirmed)
- `to_dict()` → JSON-serializable dict

#### 4. DialogueTeachingManager

Manages dialogue teaching lifecycle.

```python
manager = DialogueTeachingManager()

# Process doctor statement
proposal = manager.process_doctor_statement(
    raw_statement="Ground glass supports septic pneumonia.",
    case_id="case_001",
    doctor_id="Dr. Smith"
)
# Returns DialogueProposalPending if clinical content detected

# Doctor confirms or rejects
manager.confirm_proposal(proposal.proposal_id, "Dr. Smith")
manager.reject_proposal(proposal.proposal_id, "Dr. Smith", reason="...")

# Convert to learning proposal for Phase 17
learning_proposal = manager.convert_to_learning_proposal(
    proposal.proposal_id, 
    case_id="case_001"
)
```

---

## Relationship Types

### EVIDENCE (Finding → Diagnosis)
Doctor proposes that a finding supports a diagnosis.

```
Example: "Ground glass supports pneumonia"
Creates: ground_glass → pneumonia (evidence edge)
```

### CONFLICT (Finding ↔ Finding/Diagnosis)
Doctor proposes that findings/diagnoses are incompatible.

```
Example: "Cavitation conflicts with ground glass"
Creates: cavitation ↔ ground_glass (conflict edge)
```

### SAFETY (Finding → Diagnosis)
Doctor proposes that a finding excludes/contradicts a diagnosis.

```
Example: "Normal hilum is a safety signal against lymphoma"
Creates: normal_hilum → lymphoma (safety edge)
```

### SYNDROME (Pattern → Syndrome)
Doctor proposes a pattern that suggests a syndrome.

```
Example: "Honeycombing and traction suggest UIP"
Creates: honeycombing → UIP, traction → UIP (syndrome edges)
```

---

## Workflow Examples

### Example 1: Critical Test Case

**Doctor Statement:**
```
"Ground glass supports septic pneumonia."
```

**Processing:**
1. Parser extracts:
   - Finding: ground_glass
   - Diagnosis: septic_pneumonia
   - Relationship: EVIDENCE
   - Confidence: 0.75 (moderate language)

2. Manager creates DialogueProposalPending:
   ```python
   DialogueProposalPending(
       from_finding="ground_glass",
       to_diagnosis="septic_pneumonia",
       relationship_type=RelationshipType.EVIDENCE,
       status="pending_confirmation"
   )
   ```

3. Doctor reviews and confirms

4. Converts to LearningProposal:
   ```python
   LearningProposal(
       doctor_preferred_target="septic_pneumonia",
       current_known_nodes={"ground_glass"},
       status=ProposalStatus.ACCEPTED,  # Confirmed by doctor
       source_node="ground_glass",
       target_node="septic_pneumonia"
   )
   ```

5. Routes to Phase 17 workflow for graph application

### Example 2: Multiple Findings (Requires Clarification)

**Doctor Statement:**
```
"Ground glass and honeycombing both suggest UIP."
```

**Processing:**
1. Parser extracts:
   - Findings: {ground_glass, honeycombing} (2 findings)
   - Diagnosis: UIP (1 diagnosis)

2. Manager returns None
   - Multiple findings + diagnosis combination
   - Would need clarification from doctor
   - Doctor could provide separate statements for each

### Example 3: No Clinical Content

**Doctor Statement:**
```
"The scan looks good today."
```

**Processing:**
1. Parser finds:
   - No findings mentioned
   - No diagnoses mentioned

2. Manager returns None
   - No clinical content to teach

---

## Confirmation Workflow

### Doctor Reviews Pending Proposals

```python
# Get all pending proposals
pending = manager.list_pending_proposals()

for proposal in pending:
    print(f"Finding: {proposal.from_finding}")
    print(f"Diagnosis: {proposal.to_diagnosis}")
    print(f"Confidence: {proposal.relationship_type}")
    print(f"Doctor said: {proposal.raw_statement}")
    
    # Doctor confirms if clinically sound
    if clinically_sound:
        manager.confirm_proposal(
            proposal.proposal_id,
            doctor_id="Dr. Smith"
        )
    else:
        manager.reject_proposal(
            proposal.proposal_id,
            doctor_id="Dr. Smith",
            reason="Not supported by evidence"
        )
```

### Only Confirmed Proposals Convert

```python
# Confirmed proposals can convert to learning proposals
learning_proposal = manager.convert_to_learning_proposal(
    proposal_id="p_123",
    case_id="case_001"
)

# Rejected proposals return None
if learning_proposal is None:
    print("Proposal was rejected - no learning proposal created")
```

---

## Safety & Architecture Compliance

✅ **No Direct Graph Modification**
- Dialogue creates proposals, not graph changes
- Graph only modified through Phase 17 workflow

✅ **No Python Diagnosis Logic**
- No hardcoded if-then rules
- All relationships proposed through dialogue
- Graph remains single source of medical knowledge

✅ **No New Reasoning Engine**
- Parser is simple keyword/alias extraction
- No machine learning or AI decision-making
- Doctor makes clinical decisions

✅ **AYRA Architecture v1.0 Preserved**
- No changes to ClinicalGraphEngine
- No architectural redesign
- Dialogue layer sits outside graph

✅ **Full Audit Trail**
- Raw doctor statements stored
- Confirmation timestamps recorded
- Proposals track through workflow

---

## Implementation Details

### Alias Matching

Aliases are matched longest-first to avoid substring conflicts:

```
Text: "septic pneumonia"

Correct order (longest first):
  1. "septic pneumonia" → septic_pneumonia (MATCHED)
  2. "pneumonia" → skipped (already matched)

Wrong order (shortest first):
  1. "pneumonia" → pneumonia (MATCHED)
  2. "septic pneumonia" → not found (already consumed)
  Result: Both nodes created incorrectly
```

### Confidence Estimation

Based on language certainty:

```
"definitely supports" → 0.9 (definitive)
"think supports" → 0.75 (confident)
"possibly supports" → 0.4 (tentative)
Default → 0.5 (neutral)
```

### Relationship Detection

Priority order (checked sequentially):

1. SAFETY: "safety", "contraindicated"
2. EVIDENCE: "supports", "suggests", "because", etc.
3. CONFLICT: "contradicts", "conflicts", "excludes", etc.
4. SYNDROME: "syndrome", "pattern", "triad", etc.
5. UNKNOWN: No keywords matched

---

## Integration with Phase 17

### Conversion to LearningProposal

```python
dialogue_proposal.to_learning_proposal(case_id)
→ LearningProposal(
    status=ProposalStatus.ACCEPTED,  # Confirmed by doctor
    doctor_preferred_target=dialogue_proposal.to_diagnosis,
    source_node=dialogue_proposal.from_finding,
    reason="Doctor teaching via dialogue: [raw statement]"
)
→ Phase 17 Workflow
  ├─ Graph patch generation
  ├─ Validation
  └─ Manual application
```

---

## Extending Dialogue Teaching

### Adding New Aliases

```python
# In DialogueTeachingParser.__init__()
self.finding_aliases["new finding"] = "new_finding_node"
self.diagnosis_aliases["new disease"] = "new_disease_node"
```

### Adding New Relationship Types

```python
# Add to RelationshipType enum
class RelationshipType(Enum):
    NEW_TYPE = "new_type"

# Add to keyword detection
NEW_TYPE_KEYWORDS = {"keyword1", "keyword2"}

# Add to detection method
if any(kw in text for kw in self.NEW_TYPE_KEYWORDS):
    return RelationshipType.NEW_TYPE
```

---

## Limitations & Future Enhancements

### Current Limitations

1. **Single Finding + Diagnosis Only**
   - Multiple findings require separate statements
   - Future: Could support "findings A + B suggest C"

2. **Keyword-Based Extraction**
   - Relies on specific keywords
   - Future: Could use NLP for better understanding

3. **No Clarification Loop**
   - If ambiguous, returns None
   - Future: Could ask doctor for clarification

### Future Enhancements

1. **Multi-Finding Teaching**
   - "Honeycombing + traction suggest UIP"
   - Create multiple proposals in sequence

2. **NLP-Based Parsing**
   - Better understanding of clinical language
   - Learn new aliases from doctor usage

3. **Confidence Calibration**
   - Track which doctor-proposed relationships become accepted
   - Adjust confidence estimates accordingly

4. **Dialogue History Analysis**
   - Find patterns in doctor teaching
   - Suggest high-confidence relationships for approval

---

## Test Coverage

**30 Comprehensive Tests:**
- DialogueStatement creation and detection
- Parser initialization and extraction
- Finding/diagnosis alias matching (longest-first)
- Relationship type detection
- Confidence estimation
- Proposal creation and serialization
- Manager initialization and operations
- Confirmation/rejection workflow
- Conversion to LearningProposal
- End-to-end workflow validation

**Critical Test Case:**
```
Doctor: "Ground glass supports septic pneumonia."
Result: DialogueProposalPending
  ✓ from_finding: ground_glass
  ✓ to_diagnosis: septic_pneumonia
  ✓ relationship_type: EVIDENCE
  ✓ status: pending_confirmation
```

---

## References

- PHASE 16: Learning Loop v1 (Learning Proposals)
- PHASE 17: Manual Graph Application (Graph Patching)
- PHASE 18: Clinical Knowledge Expansion Protocol
- AYRA Architecture v1.0 Lock Document

---

## Summary

The Dialogue-Based Teaching Loop enables radiologists to teach AYRA through natural clinical dialogue. Proposals created from doctor statements are reviewed and confirmed before conversion to LearningProposals that feed into the Phase 17 workflow. No direct graph modification occurs—all changes remain under doctor control.

**Key Strengths:**
- Natural dialogue interface for teaching
- Full doctor control and confirmation
- Non-intrusive (proposals only, no automatic changes)
- Integrates seamlessly with Phase 17 workflow
- Maintains AYRA Architecture v1.0 integrity
