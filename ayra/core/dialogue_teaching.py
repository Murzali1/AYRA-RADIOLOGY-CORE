"""PHASE 19: Dialogue-Based Clinical Teaching Loop

Enable doctors to teach AYRA through natural clinical dialogue without
automatic graph modification. Doctor proposals become LearningProposals
that require explicit confirmation before entering workflow.

Architecture:
- Parse doctor statements
- Detect clinical relationships
- Create LearningProposals
- Manage confirmation workflow
- Route to Phase 17 (manual graph application)

No direct graph modification.
No Python diagnosis logic.
No new reasoning engines.
AYRA Architecture v1.0 preserved.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Set
from datetime import datetime
from enum import Enum
import re
import uuid

from .learning_proposal import (
    LearningProposal,
    ProposalStatus,
    ProposalType,
)


class DialogueTeachingSource(Enum):
    """Source of teaching proposal."""
    DOCTOR_DIALOGUE = "doctor_dialogue_teaching"
    DOCTOR_CASE_REVIEW = "doctor_case_review_teaching"
    CLINICAL_CONFERENCE = "clinical_conference_teaching"


class RelationshipType(Enum):
    """Type of relationship doctor is teaching."""
    EVIDENCE = "evidence"           # Finding supports diagnosis
    CONFLICT = "conflict"           # Findings contradict
    SAFETY = "safety"               # Finding excludes diagnosis
    SYNDROME = "syndrome"           # Pattern suggests syndrome
    UNKNOWN = "unknown"             # Couldn't determine


@dataclass
class DialogueStatement:
    """Raw doctor teaching statement."""

    statement_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    case_id: str = ""              # Which case
    raw_statement: str = ""        # Exact doctor words
    doctor_id: str = ""            # Who said it
    source: DialogueTeachingSource = DialogueTeachingSource.DOCTOR_DIALOGUE
    timestamp: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )

    # Extracted clinical elements
    mentioned_findings: Set[str] = field(default_factory=set)
    mentioned_diagnoses: Set[str] = field(default_factory=set)
    relationship_type: RelationshipType = RelationshipType.UNKNOWN
    confidence: float = 0.0  # How confident is doctor in this relationship?

    def has_clinical_content(self) -> bool:
        """Check if statement mentions findings and diagnoses."""
        return len(self.mentioned_findings) > 0 and len(
            self.mentioned_diagnoses
        ) > 0


@dataclass
class DialogueProposalPending:
    """Proposal awaiting doctor confirmation before becoming LearningProposal."""

    proposal_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    dialogue_statement_id: str = ""

    # What doctor said
    raw_statement: str = ""
    doctor_id: str = ""

    # What we detected
    from_finding: str = ""
    to_diagnosis: str = ""
    relationship_type: RelationshipType = RelationshipType.UNKNOWN

    # Status
    status: str = "pending_confirmation"  # pending_confirmation, confirmed, rejected
    confirmed_by: str = ""
    confirmation_timestamp: Optional[str] = None
    rejection_reason: str = ""

    # Metadata
    created_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )

    def to_learning_proposal(self, case_id: str) -> Optional[LearningProposal]:
        """Convert confirmed dialogue proposal to LearningProposal."""
        if self.status != "confirmed":
            return None  # Not confirmed yet

        proposal = LearningProposal(
            case_id=case_id,
            finding_id=f"dialogue_{self.proposal_id}",
            current_known_nodes={self.from_finding},
            ayra_question_target="",  # AYRA didn't suggest this
            doctor_preferred_target=self.to_diagnosis,
            proposal_type=ProposalType.QUESTION_RANKING
            if self.relationship_type == RelationshipType.EVIDENCE
            else ProposalType.RELATIONSHIP_DISCOVERY,
            source_node=self.from_finding,
            target_node=self.to_diagnosis,
            reason=f"Doctor teaching via dialogue: {self.raw_statement}",
            status=ProposalStatus.ACCEPTED,  # Confirmed by doctor
            reviewed_by=self.confirmed_by,
            reviewed_at=self.confirmation_timestamp,
            doctor_notes=f"Dialogue teaching - {self.relationship_type.value}",
        )
        return proposal

    def to_dict(self) -> Dict:
        """Convert to dict for JSON storage."""
        return {
            "proposal_id": self.proposal_id,
            "dialogue_statement_id": self.dialogue_statement_id,
            "raw_statement": self.raw_statement,
            "doctor_id": self.doctor_id,
            "from_finding": self.from_finding,
            "to_diagnosis": self.to_diagnosis,
            "relationship_type": self.relationship_type.value,
            "status": self.status,
            "confirmed_by": self.confirmed_by,
            "confirmation_timestamp": self.confirmation_timestamp,
            "rejection_reason": self.rejection_reason,
            "created_at": self.created_at,
        }


class DialogueTeachingParser:
    """Parse doctor statements to detect clinical relationships."""

    # Keyword patterns for different relationship types
    EVIDENCE_KEYWORDS = {
        "supports",
        "suggests",
        "indicates",
        "because",
        "therefore",
        "think",
        "believe",
        "likely",
        "diagnosis",
        "consistent",
        "typical",
        "pattern",
    }

    SAFETY_KEYWORDS = {
        "safety",
        "contraindicated",
    }

    CONFLICT_KEYWORDS = {
        "contradicts",
        "conflicts",
        "rules out",
        "excludes",
        "cannot have",
        "inconsistent",
        "incompatible",
    }

    SYNDROME_KEYWORDS = {
        "syndrome",
        "pattern",
        "complex",
        "triad",
        "constellation",
        "cluster",
    }

    def __init__(self):
        """Initialize parser with clinical terminology mappings."""
        # Map common doctor language to graph node names
        self.finding_aliases = {
            "ground glass": "ground_glass",
            "ggo": "ground_glass",
            "chaotic": "ground_glass",              # Indicator of ground glass
            "parenchymal": "ground_glass",          # Indicator of ground glass
            "consolidation": "consolidation",
            "reticular": "reticulation",
            "reticular pattern": "reticulation",
            "honeycombing": "honeycombing",
            "tree in bud": "tree_in_bud",
            "tree-in-bud": "tree_in_bud",
            "cavitation": "cavitation",
            "cavity": "cavitation",
            "traction": "traction_bronchiectasis",
            "bronchiectasis": "traction_bronchiectasis",
            "upper lobe": "upper_lobe",
            "lower lobe": "lower_lobe",
            "bilateral": "bilateral_distribution",
            "diffuse": "diffuse_distribution",
            "subpleural": "subpleural_distribution",
            "peribronchovascular": "peribronchovascular_distribution",
        }

        self.diagnosis_aliases = {
            "uip": "UIP",
            "u.i.p": "UIP",
            "idiopathic pulmonary fibrosis": "UIP",
            "ipf": "UIP",
            "tb": "tuberculosis_active",
            "tuberculosis": "tuberculosis_active",
            "active tuberculosis": "tuberculosis_active",
            "op": "organizing_pneumonia",
            "organizing pneumonia": "organizing_pneumonia",
            "pneumonia": "pneumonia",
            "septic pneumonia": "septic_pneumonia",
            "bacterial pneumonia": "bacterial_pneumonia",
            "hp": "hypersensitivity_pneumonitis",
            "hypersensitivity pneumonitis": "hypersensitivity_pneumonitis",
            "malignancy": "malignancy",
            "cancer": "malignancy",
            "lymphoma": "lymphoma",
        }

    def parse_statement(self, statement: DialogueStatement) -> DialogueStatement:
        """Parse doctor statement to detect clinical relationships."""
        text = statement.raw_statement.lower()

        # Extract findings
        mentioned_findings = self._extract_findings(text)
        statement.mentioned_findings = set(mentioned_findings)

        # Extract diagnoses
        mentioned_diagnoses = self._extract_diagnoses(text)
        statement.mentioned_diagnoses = set(mentioned_diagnoses)

        # Detect relationship type
        relationship_type = self._detect_relationship_type(text)
        statement.relationship_type = relationship_type

        # Estimate confidence from text
        confidence = self._estimate_confidence(text)
        statement.confidence = confidence

        return statement

    def _extract_findings(self, text: str) -> List[str]:
        """Extract finding mentions from text."""
        findings = []

        # Sort by length (longest first) to match more specific terms first
        sorted_aliases = sorted(
            self.finding_aliases.items(),
            key=lambda x: len(x[0]),
            reverse=True
        )

        for alias, node_name in sorted_aliases:
            if alias.lower() in text:
                findings.append(node_name)
                # Remove matched text to avoid duplicate matches
                text = text.replace(alias.lower(), "")

        return findings

    def _extract_diagnoses(self, text: str) -> List[str]:
        """Extract diagnosis mentions from text."""
        diagnoses = []

        # Sort by length (longest first) to match more specific terms first
        # e.g., "septic pneumonia" before "pneumonia"
        sorted_aliases = sorted(
            self.diagnosis_aliases.items(),
            key=lambda x: len(x[0]),
            reverse=True
        )

        for alias, node_name in sorted_aliases:
            if alias.lower() in text:
                diagnoses.append(node_name)
                # Remove matched text to avoid duplicate matches
                text = text.replace(alias.lower(), "")

        return diagnoses

    def _detect_relationship_type(self, text: str) -> RelationshipType:
        """Detect what type of relationship doctor is proposing."""
        # Check for safety FIRST (before conflict, as some keywords overlap)
        if any(kw in text for kw in self.SAFETY_KEYWORDS):
            return RelationshipType.SAFETY

        # Check for conflict
        if any(kw in text for kw in self.CONFLICT_KEYWORDS):
            return RelationshipType.CONFLICT

        # Check for evidence relationship
        if any(kw in text for kw in self.EVIDENCE_KEYWORDS):
            return RelationshipType.EVIDENCE

        # Check for syndrome
        if any(kw in text for kw in self.SYNDROME_KEYWORDS):
            return RelationshipType.SYNDROME

        return RelationshipType.UNKNOWN

    def _estimate_confidence(self, text: str) -> float:
        """Estimate doctor's confidence in the statement."""
        confidence = 0.5  # Default moderate confidence

        # Increase for definitive language
        if any(word in text for word in ["definitely", "clearly", "certainly"]):
            confidence = 0.9

        # Increase for confident language
        elif any(
            word in text for word in ["think", "believe", "suggests", "likely"]
        ):
            confidence = 0.75

        # Decrease for uncertain language
        elif any(word in text for word in ["maybe", "possibly", "might", "could"]):
            confidence = 0.4

        return confidence


class DialogueTeachingManager:
    """Manage dialogue teaching proposals lifecycle."""

    def __init__(self):
        """Initialize manager."""
        self.parser = DialogueTeachingParser()
        self._pending_proposals: Dict[str, DialogueProposalPending] = {}
        self._dialogue_history: List[DialogueStatement] = []

    def process_doctor_statement(
        self, raw_statement: str, case_id: str, doctor_id: str
    ) -> Optional[DialogueProposalPending]:
        """Process doctor teaching statement and create pending proposal.

        Args:
            raw_statement: Exact doctor words
            case_id: Which case this relates to
            doctor_id: Who said it

        Returns:
            DialogueProposalPending if clinical content detected, None otherwise
        """
        # Create statement
        statement = DialogueStatement(
            case_id=case_id,
            raw_statement=raw_statement,
            doctor_id=doctor_id,
        )

        # Parse statement
        statement = self.parser.parse_statement(statement)

        # Store in history
        self._dialogue_history.append(statement)

        # Check if it has clinical content
        if not statement.has_clinical_content():
            return None

        # If only one finding and one diagnosis, create proposal
        if (
            len(statement.mentioned_findings) == 1
            and len(statement.mentioned_diagnoses) == 1
        ):
            finding = list(statement.mentioned_findings)[0]
            diagnosis = list(statement.mentioned_diagnoses)[0]

            proposal = DialogueProposalPending(
                dialogue_statement_id=statement.statement_id,
                raw_statement=raw_statement,
                doctor_id=doctor_id,
                from_finding=finding,
                to_diagnosis=diagnosis,
                relationship_type=statement.relationship_type,
            )

            # Store pending proposal
            self._pending_proposals[proposal.proposal_id] = proposal

            return proposal

        # If multiple findings/diagnoses, return None
        # (would need clarification from doctor)
        return None

    def get_pending_proposal(self, proposal_id: str) -> Optional[DialogueProposalPending]:
        """Get pending proposal by ID."""
        return self._pending_proposals.get(proposal_id)

    def list_pending_proposals(self) -> List[DialogueProposalPending]:
        """Get all proposals awaiting confirmation."""
        return [
            p
            for p in self._pending_proposals.values()
            if p.status == "pending_confirmation"
        ]

    def confirm_proposal(
        self, proposal_id: str, doctor_id: str
    ) -> Optional[DialogueProposalPending]:
        """Doctor confirms the proposal.

        Args:
            proposal_id: ID of proposal to confirm
            doctor_id: Doctor confirming

        Returns:
            Updated proposal, or None if not found
        """
        proposal = self._pending_proposals.get(proposal_id)
        if not proposal:
            return None

        proposal.status = "confirmed"
        proposal.confirmed_by = doctor_id
        proposal.confirmation_timestamp = datetime.now().isoformat()

        return proposal

    def reject_proposal(
        self, proposal_id: str, doctor_id: str, reason: str = ""
    ) -> Optional[DialogueProposalPending]:
        """Doctor rejects the proposal.

        Args:
            proposal_id: ID of proposal to reject
            doctor_id: Doctor rejecting
            reason: Why it was rejected

        Returns:
            Updated proposal, or None if not found
        """
        proposal = self._pending_proposals.get(proposal_id)
        if not proposal:
            return None

        proposal.status = "rejected"
        proposal.confirmed_by = doctor_id
        proposal.confirmation_timestamp = datetime.now().isoformat()
        proposal.rejection_reason = reason

        return proposal

    def convert_to_learning_proposal(
        self, proposal_id: str, case_id: str
    ) -> Optional[LearningProposal]:
        """Convert confirmed dialogue proposal to LearningProposal.

        This feeds into the Phase 17 workflow.

        Args:
            proposal_id: ID of dialogue proposal
            case_id: Case ID for the learning proposal

        Returns:
            LearningProposal, or None if not confirmed
        """
        proposal = self._pending_proposals.get(proposal_id)
        if not proposal:
            return None

        return proposal.to_learning_proposal(case_id)

    def get_dialogue_history(self, case_id: str) -> List[DialogueStatement]:
        """Get dialogue history for a case."""
        return [s for s in self._dialogue_history if s.case_id == case_id]
