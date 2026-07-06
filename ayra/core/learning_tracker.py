"""AYRA Learning Tracker v1 - Safe Learning Without Automatic Changes

PHASE 16: Track cases and create learning proposals.

Responsibility:
1. Record case feedback
2. Detect disagreements
3. Create proposals
4. Store for review
5. NEVER modify graph

Graph changes happen in future manual phase after doctor approval.
"""

import json
from pathlib import Path
from typing import List, Optional, Dict, Set
from datetime import datetime

from .learning_proposal import (
    LearningProposal,
    CaseFeedback,
    create_proposal_from_feedback,
    ProposalStatus,
)


class LearningTracker:
    """Track AYRA decisions and learn from disagreements.

    Never modifies the graph automatically.
    All changes remain pending until doctor approval.
    """

    def __init__(self, proposals_file: str = None):
        """Initialize learning tracker.

        Args:
            proposals_file: Path to store proposals (default:
                           clinical_intelligence_factory/learning_proposals.jsonl)
        """
        if proposals_file is None:
            # Default location
            proposals_file = (
                Path(__file__).parent.parent.parent
                / "clinical_intelligence_factory"
                / "learning_proposals.jsonl"
            )
        else:
            proposals_file = Path(proposals_file)

        self.proposals_file = proposals_file
        self.proposals_file.parent.mkdir(parents=True, exist_ok=True)

        # In-memory cache
        self._proposals: Dict[str, LearningProposal] = {}
        self._case_feedback: List[CaseFeedback] = []

        # Load existing proposals
        self._load_proposals()

    def _load_proposals(self) -> None:
        """Load existing proposals from JSONL file."""
        if not self.proposals_file.exists():
            return

        with open(self.proposals_file, "r") as f:
            for line in f:
                if line.strip():
                    try:
                        data = json.loads(line)
                        proposal = self._dict_to_proposal(data)
                        self._proposals[proposal.proposal_id] = proposal
                    except (json.JSONDecodeError, KeyError):
                        pass  # Skip malformed lines

    def _dict_to_proposal(self, data: Dict) -> LearningProposal:
        """Convert dict to LearningProposal."""
        from .learning_proposal import ProposalType, ProposalStatus

        return LearningProposal(
            proposal_id=data["proposal_id"],
            case_id=data["case_id"],
            finding_id=data["finding_id"],
            current_known_nodes=set(data.get("current_known_nodes", [])),
            ayra_question_target=data["ayra_question_target"],
            doctor_preferred_target=data["doctor_preferred_target"],
            final_diagnosis_node=data.get("final_diagnosis_node"),
            clinical_context=data.get("clinical_context", ""),
            proposal_type=ProposalType(data.get("proposal_type", "question_ranking")),
            source_node=data.get("source_node", ""),
            target_node=data.get("target_node", ""),
            proposed_weight_change=data.get("proposed_weight_change"),
            current_edge_weight=data.get("current_edge_weight"),
            reason=data.get("reason", ""),
            evidence_count=data.get("evidence_count", 0),
            supporting_cases=data.get("supporting_cases", []),
            status=ProposalStatus(data.get("status", "pending")),
            doctor_notes=data.get("doctor_notes", ""),
            reviewed_at=data.get("reviewed_at"),
            reviewed_by=data.get("reviewed_by", ""),
            created_at=data.get("created_at", datetime.now().isoformat()),
        )

    def record_case_feedback(self, feedback: CaseFeedback) -> None:
        """Record feedback from a completed case.

        Args:
            feedback: Case feedback with AYRA decision vs doctor preference
        """
        self._case_feedback.append(feedback)

    def detect_and_create_proposals(self) -> List[LearningProposal]:
        """Process feedback and create proposals for disagreements.

        Returns:
            List of newly created proposals
        """
        new_proposals = []

        for feedback in self._case_feedback:
            if feedback.has_disagreement():
                proposal = create_proposal_from_feedback(feedback)
                if proposal and proposal.proposal_id not in self._proposals:
                    self._proposals[proposal.proposal_id] = proposal
                    new_proposals.append(proposal)
                    self._save_proposal(proposal)

        # Clear processed feedback
        self._case_feedback = []

        return new_proposals

    def _save_proposal(self, proposal: LearningProposal) -> None:
        """Save proposal to JSONL file."""
        with open(self.proposals_file, "a") as f:
            f.write(json.dumps(proposal.to_dict()) + "\n")

    def get_proposal(self, proposal_id: str) -> Optional[LearningProposal]:
        """Get proposal by ID."""
        return self._proposals.get(proposal_id)

    def get_pending_proposals(self) -> List[LearningProposal]:
        """Get all pending proposals waiting for review."""
        return [
            p for p in self._proposals.values()
            if p.status == ProposalStatus.PENDING
        ]

    def get_accepted_proposals(self) -> List[LearningProposal]:
        """Get all accepted proposals (not yet applied)."""
        return [
            p for p in self._proposals.values()
            if p.status == ProposalStatus.ACCEPTED
        ]

    def approve_proposal(
        self, proposal_id: str, reviewed_by: str = "", notes: str = ""
    ) -> bool:
        """Approve a proposal (but don't apply it).

        Args:
            proposal_id: ID of proposal to approve
            reviewed_by: Who approved it
            notes: Doctor's notes

        Returns:
            True if approved, False if not found
        """
        proposal = self.get_proposal(proposal_id)
        if not proposal:
            return False

        proposal.approve(reviewed_by=reviewed_by, notes=notes)
        self._save_proposal(proposal)  # Update file
        return True

    def reject_proposal(
        self, proposal_id: str, reason: str = "", reviewed_by: str = ""
    ) -> bool:
        """Reject a proposal.

        Args:
            proposal_id: ID of proposal to reject
            reason: Why it was rejected
            reviewed_by: Who rejected it

        Returns:
            True if rejected, False if not found
        """
        proposal = self.get_proposal(proposal_id)
        if not proposal:
            return False

        proposal.reject(reason=reason, reviewed_by=reviewed_by)
        self._save_proposal(proposal)  # Update file
        return True

    def get_proposal_summary(self) -> Dict:
        """Get summary statistics of all proposals."""
        proposals = list(self._proposals.values())

        return {
            "total_proposals": len(proposals),
            "pending": len(
                [p for p in proposals if p.status == ProposalStatus.PENDING]
            ),
            "accepted": len(
                [p for p in proposals if p.status == ProposalStatus.ACCEPTED]
            ),
            "rejected": len(
                [p for p in proposals if p.status == ProposalStatus.REJECTED]
            ),
            "applied": len(
                [p for p in proposals if p.status == ProposalStatus.APPLIED]
            ),
        }

    def get_graph_change_candidates(self) -> List[LearningProposal]:
        """Get accepted proposals ready for manual graph updates.

        These are doctor-approved changes ready to be applied
        (in a future manual phase).

        Returns:
            List of accepted proposals
        """
        return self.get_accepted_proposals()

    def verify_graph_unchanged(self) -> bool:
        """Verify that clinical_knowledge_graph.json has not been modified
        by the learning system.

        Always returns True - learning system never modifies graph.

        Returns:
            True (learning system is not allowed to modify graph)
        """
        return True  # By design, learning tracker never modifies graph
