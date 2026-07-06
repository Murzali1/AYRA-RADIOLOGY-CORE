"""PHASE 17: Proposal Reviewer - Safe Doctor-Supervised Approval Workflow

Responsibility:
- Load pending proposals
- Present for doctor review
- Record doctor approval/rejection decisions
- Track reviewer identity and timestamps
- Maintain JSONL persistence
- NO graph modification
"""

from typing import List, Optional, Dict
from pathlib import Path
from datetime import datetime
import json

from .learning_proposal import LearningProposal, ProposalStatus
from .learning_tracker import LearningTracker


class ProposalReviewer:
    """Manage doctor review and approval of learning proposals.

    Reviewers can:
    ✅ List pending proposals
    ✅ Approve proposals (mark as ACCEPTED)
    ✅ Reject proposals (mark as REJECTED)
    ✅ Add doctor notes/reasoning

    Cannot:
    ❌ Modify proposal details
    ❌ Modify clinical knowledge graph
    ❌ Create patches (separate phase)
    """

    def __init__(self, proposals_file: Optional[str] = None):
        """Initialize reviewer with shared tracker.

        Args:
            proposals_file: JSONL file with proposals (auto-loads existing)
        """
        self.tracker = LearningTracker(proposals_file=proposals_file)

    def list_pending(self) -> List[LearningProposal]:
        """Get all proposals awaiting doctor review.

        Returns:
            List of pending proposals sorted by creation date
        """
        pending = self.tracker.get_pending_proposals()
        # Sort by created_at, oldest first
        return sorted(pending, key=lambda p: p.created_at)

    def get_proposal_details(self, proposal_id: str) -> Optional[Dict]:
        """Get human-readable proposal details for review.

        Args:
            proposal_id: ID of proposal to review

        Returns:
            Dict with formatted proposal information, or None if not found
        """
        proposal = self.tracker.get_proposal(proposal_id)
        if not proposal:
            return None

        return {
            "proposal_id": proposal.proposal_id,
            "case_id": proposal.case_id,
            "status": proposal.status.value,
            "created_at": proposal.created_at,

            "disagreement": {
                "ayra_suggested": proposal.ayra_question_target,
                "doctor_preferred": proposal.doctor_preferred_target,
                "reason": proposal.reason,
            },

            "clinical_context": {
                "known_nodes": sorted(list(proposal.current_known_nodes)),
                "final_diagnosis": proposal.final_diagnosis_node,
                "context": proposal.clinical_context,
            },

            "proposed_change": {
                "type": proposal.proposal_type.value,
                "source_node": proposal.source_node,
                "target_node": proposal.target_node,
                "weight_change": proposal.proposed_weight_change,
                "current_weight": proposal.current_edge_weight,
            },

            "evidence": {
                "evidence_count": proposal.evidence_count,
                "supporting_cases": proposal.supporting_cases,
            },
        }

    def approve(
        self,
        proposal_id: str,
        doctor_id: str,
        comment: str = ""
    ) -> bool:
        """Approve a proposal for graph application.

        Doctor approval means:
        ✅ Proposal is clinically sound
        ✅ Ready for patch generation
        ✅ Awaiting manual graph update (future phase)

        Does NOT:
        ❌ Modify graph
        ❌ Generate patch
        ❌ Apply changes

        Args:
            proposal_id: ID of proposal to approve
            doctor_id: Doctor identifier (e.g., "Dr. Smith")
            comment: Optional approval reasoning

        Returns:
            True if approved, False if not found
        """
        proposal = self.tracker.get_proposal(proposal_id)
        if not proposal:
            return False

        # Record approval in proposal
        proposal.status = ProposalStatus.ACCEPTED
        proposal.reviewed_by = doctor_id
        proposal.reviewed_at = datetime.now().isoformat()
        proposal.doctor_notes = comment

        # Persist to JSONL
        self.tracker._save_proposal(proposal)

        return True

    def reject(
        self,
        proposal_id: str,
        doctor_id: str,
        reason: str = ""
    ) -> bool:
        """Reject a proposal.

        Doctor rejection means:
        ❌ Proposal is NOT clinically sound
        ❌ Not supported by evidence
        ❌ Will not generate patch

        Does NOT:
        ❌ Modify graph

        Args:
            proposal_id: ID of proposal to reject
            doctor_id: Doctor identifier
            reason: Rejection reasoning

        Returns:
            True if rejected, False if not found
        """
        proposal = self.tracker.get_proposal(proposal_id)
        if not proposal:
            return False

        # Record rejection in proposal
        proposal.status = ProposalStatus.REJECTED
        proposal.reviewed_by = doctor_id
        proposal.reviewed_at = datetime.now().isoformat()
        proposal.doctor_notes = reason

        # Persist to JSONL
        self.tracker._save_proposal(proposal)

        return True

    def get_summary(self) -> Dict:
        """Get review summary statistics.

        Returns:
            Dict with pending/accepted/rejected counts
        """
        summary = self.tracker.get_proposal_summary()

        pending = self.list_pending()

        return {
            "total": summary["total_proposals"],
            "pending": summary["pending"],
            "pending_oldest_created_at": pending[0].created_at if pending else None,
            "accepted": summary["accepted"],
            "rejected": summary["rejected"],
            "awaiting_patch_generation": summary["accepted"],
        }

    def verify_no_graph_changes(self) -> bool:
        """Verify reviewer never modified clinical knowledge graph.

        Always returns True - reviewer has zero graph write access.

        Returns:
            True (reviewer is architecturally prevented from modifying graph)
        """
        return self.tracker.verify_graph_unchanged()
