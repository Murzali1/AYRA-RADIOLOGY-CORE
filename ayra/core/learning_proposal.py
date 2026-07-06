"""AYRA Learning Loop v1 - Safe Learning Proposals

PHASE 16: Create learning proposals from disagreements between AYRA's
question suggestions and doctor's preferred direction.

Critical principle:
- NO automatic graph modifications
- NO automatic weight changes
- All proposals remain PENDING until doctor review
- Graph changes are manual in future phase

Learning happens through structured proposals, not automatic updates.
"""

from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, Set, List
from datetime import datetime
from enum import Enum
import uuid
import json


class ProposalStatus(Enum):
    """Learning proposal status."""
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    APPLIED = "applied"


class ProposalType(Enum):
    """Type of graph change proposed."""
    NEW_EDGE = "new_edge"
    EDGE_WEIGHT_INCREASE = "edge_weight_increase"
    EDGE_WEIGHT_DECREASE = "edge_weight_decrease"
    NODE_PRIORITY = "node_priority"
    QUESTION_RANKING = "question_ranking"
    RELATIONSHIP_DISCOVERY = "relationship_discovery"


@dataclass
class LearningProposal:
    """Proposal for a graph change based on observed disagreement.

    Never applied automatically.
    Stored for doctor review.
    Applied manually in future phase.
    """

    # Identifiers
    proposal_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    case_id: str = ""  # Clinical case ID
    finding_id: str = ""  # Finding being analyzed

    # Current state
    current_known_nodes: Set[str] = field(default_factory=set)

    # Disagreement
    ayra_question_target: str = ""  # Node AYRA suggested
    doctor_preferred_target: str = ""  # Node doctor prefers

    # Clinical context
    final_diagnosis_node: Optional[str] = None  # Where case ended
    clinical_context: str = ""  # Free-text clinical context

    # Proposed change
    proposal_type: ProposalType = ProposalType.NEW_EDGE
    source_node: str = ""  # From node (if edge change)
    target_node: str = ""  # To node (if edge change)
    proposed_weight_change: Optional[float] = None  # +0.1, -0.05, etc.
    current_edge_weight: Optional[float] = None  # What it is now

    # Justification
    reason: str = ""  # Why doctor preferred differently
    evidence_count: int = 0  # How many cases show this pattern
    supporting_cases: List[str] = field(default_factory=list)  # case_ids

    # Status
    status: ProposalStatus = ProposalStatus.PENDING
    doctor_notes: str = ""  # Notes from review
    reviewed_at: Optional[str] = None
    reviewed_by: str = ""

    # Metadata
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON storage."""
        return {
            "proposal_id": self.proposal_id,
            "case_id": self.case_id,
            "finding_id": self.finding_id,
            "current_known_nodes": sorted(list(self.current_known_nodes)) if self.current_known_nodes else [],
            "ayra_question_target": self.ayra_question_target,
            "doctor_preferred_target": self.doctor_preferred_target,
            "final_diagnosis_node": self.final_diagnosis_node,
            "clinical_context": self.clinical_context,
            "proposal_type": self.proposal_type.value,
            "source_node": self.source_node,
            "target_node": self.target_node,
            "proposed_weight_change": self.proposed_weight_change,
            "current_edge_weight": self.current_edge_weight,
            "reason": self.reason,
            "evidence_count": self.evidence_count,
            "supporting_cases": self.supporting_cases,
            "status": self.status.value,
            "doctor_notes": self.doctor_notes,
            "reviewed_at": self.reviewed_at,
            "reviewed_by": self.reviewed_by,
            "created_at": self.created_at,
        }

    def __repr__(self) -> str:
        """Human-readable representation."""
        return (
            f"LearningProposal({self.proposal_id[:4]}: "
            f"{self.ayra_question_target}→{self.doctor_preferred_target}, "
            f"status={self.status.value})"
        )

    def approve(self, reviewed_by: str = "", notes: str = "") -> None:
        """Mark proposal as accepted (but not applied).

        Actual graph change happens in future manual phase.
        """
        self.status = ProposalStatus.ACCEPTED
        self.reviewed_by = reviewed_by
        self.doctor_notes = notes
        self.reviewed_at = datetime.now().isoformat()

    def reject(self, reason: str = "", reviewed_by: str = "") -> None:
        """Mark proposal as rejected."""
        self.status = ProposalStatus.REJECTED
        self.doctor_notes = reason
        self.reviewed_by = reviewed_by
        self.reviewed_at = datetime.now().isoformat()


@dataclass
class CaseFeedback:
    """Feedback from a completed case."""

    case_id: str
    finding_id: str
    known_nodes: Set[str]
    ayra_question_target: str
    doctor_preferred_target: Optional[str] = None
    final_diagnosis: Optional[str] = None
    clinical_context: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def has_disagreement(self) -> bool:
        """Check if doctor preferred different target."""
        return (
            self.doctor_preferred_target is not None
            and self.doctor_preferred_target != self.ayra_question_target
        )

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "case_id": self.case_id,
            "finding_id": self.finding_id,
            "known_nodes": sorted(list(self.known_nodes)) if self.known_nodes else [],
            "ayra_question_target": self.ayra_question_target,
            "doctor_preferred_target": self.doctor_preferred_target,
            "final_diagnosis": self.final_diagnosis,
            "clinical_context": self.clinical_context,
            "timestamp": self.timestamp,
        }


def create_proposal_from_feedback(
    feedback: CaseFeedback,
    current_edge_weight: Optional[float] = None,
    clinical_context: str = "",
) -> Optional[LearningProposal]:
    """Create a learning proposal from case feedback.

    Returns None if no disagreement.

    Args:
        feedback: Completed case feedback
        current_edge_weight: Current weight of the preferred edge (if known)
        clinical_context: Additional context for the proposal

    Returns:
        LearningProposal or None if no disagreement
    """
    if not feedback.has_disagreement():
        return None

    proposal = LearningProposal(
        case_id=feedback.case_id,
        finding_id=feedback.finding_id,
        current_known_nodes=feedback.known_nodes,
        ayra_question_target=feedback.ayra_question_target,
        doctor_preferred_target=feedback.doctor_preferred_target,
        final_diagnosis_node=feedback.final_diagnosis,
        clinical_context=clinical_context or feedback.clinical_context,
        source_node=next(iter(feedback.known_nodes)) if len(feedback.known_nodes) == 1 else "",
        target_node=feedback.doctor_preferred_target,
        current_edge_weight=current_edge_weight,
        proposal_type=ProposalType.QUESTION_RANKING,
        reason=f"Doctor preferred {feedback.doctor_preferred_target} over {feedback.ayra_question_target}",
        evidence_count=1,
        status=ProposalStatus.PENDING,
    )

    return proposal
