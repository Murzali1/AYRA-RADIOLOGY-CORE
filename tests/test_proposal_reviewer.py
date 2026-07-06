"""Tests for Proposal Reviewer

PHASE 17: Test doctor review and approval workflow.
"""

import pytest
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).parent.parent))

from ayra.core.learning_proposal import (
    LearningProposal,
    CaseFeedback,
    ProposalStatus,
    ProposalType,
)
from ayra.core.proposal_reviewer import ProposalReviewer


class TestProposalReviewer:
    """Test ProposalReviewer workflow."""

    def test_reviewer_initialization(self):
        """Test reviewer initializes with shared tracker."""
        with TemporaryDirectory() as tmpdir:
            reviewer = ProposalReviewer(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )
            assert reviewer.tracker is not None

    def test_list_pending_empty(self):
        """Test listing pending when none exist."""
        with TemporaryDirectory() as tmpdir:
            reviewer = ProposalReviewer(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )
            pending = reviewer.list_pending()
            assert len(pending) == 0

    def test_list_pending_multiple(self):
        """Test listing multiple pending proposals."""
        with TemporaryDirectory() as tmpdir:
            reviewer = ProposalReviewer(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            # Create proposals via tracker
            for i in range(3):
                feedback = CaseFeedback(
                    case_id=f"case_{i:03d}",
                    finding_id=f"f_{i:03d}",
                    known_nodes={"tree_in_bud"},
                    ayra_question_target="consolidation",
                    doctor_preferred_target="cavitation",
                )
                reviewer.tracker.record_case_feedback(feedback)

            reviewer.tracker.detect_and_create_proposals()

            # List pending
            pending = reviewer.list_pending()
            assert len(pending) == 3
            assert all(p.status == ProposalStatus.PENDING for p in pending)

    def test_get_proposal_details(self):
        """Test getting proposal details for review."""
        with TemporaryDirectory() as tmpdir:
            reviewer = ProposalReviewer(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            # Create proposal
            proposal = LearningProposal(
                case_id="case_001",
                finding_id="f_001",
                current_known_nodes={"tree_in_bud", "upper_lobe"},
                ayra_question_target="consolidation",
                doctor_preferred_target="cavitation",
                final_diagnosis_node="tuberculosis_active",
                reason="TB pattern with cavitation",
            )
            reviewer.tracker._proposals[proposal.proposal_id] = proposal
            reviewer.tracker._save_proposal(proposal)

            # Get details
            details = reviewer.get_proposal_details(proposal.proposal_id)

            assert details is not None
            assert details["case_id"] == "case_001"
            assert details["disagreement"]["ayra_suggested"] == "consolidation"
            assert details["disagreement"]["doctor_preferred"] == "cavitation"
            assert "tree_in_bud" in details["clinical_context"]["known_nodes"]

    def test_approve_proposal(self):
        """Test approving a proposal."""
        with TemporaryDirectory() as tmpdir:
            reviewer = ProposalReviewer(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            # Create proposal
            proposal = LearningProposal(
                case_id="case_001",
                finding_id="f_001",
                current_known_nodes={"tree_in_bud"},
                ayra_question_target="consolidation",
                doctor_preferred_target="cavitation",
            )
            reviewer.tracker._proposals[proposal.proposal_id] = proposal
            reviewer.tracker._save_proposal(proposal)

            # Approve
            success = reviewer.approve(
                proposal.proposal_id,
                doctor_id="Dr. Smith",
                comment="Good catch on TB pattern"
            )

            assert success
            approved_proposal = reviewer.tracker.get_proposal(proposal.proposal_id)
            assert approved_proposal.status == ProposalStatus.ACCEPTED
            assert approved_proposal.reviewed_by == "Dr. Smith"
            assert "Good catch" in approved_proposal.doctor_notes

    def test_reject_proposal(self):
        """Test rejecting a proposal."""
        with TemporaryDirectory() as tmpdir:
            reviewer = ProposalReviewer(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            # Create proposal
            proposal = LearningProposal(
                case_id="case_001",
                finding_id="f_001",
                current_known_nodes={"reticulation"},
                ayra_question_target="tree_in_bud",
                doctor_preferred_target="honeycombing",
            )
            reviewer.tracker._proposals[proposal.proposal_id] = proposal
            reviewer.tracker._save_proposal(proposal)

            # Reject
            success = reviewer.reject(
                proposal.proposal_id,
                doctor_id="Dr. Jones",
                reason="Honeycombing not supported by findings"
            )

            assert success
            rejected_proposal = reviewer.tracker.get_proposal(proposal.proposal_id)
            assert rejected_proposal.status == ProposalStatus.REJECTED
            assert rejected_proposal.reviewed_by == "Dr. Jones"
            assert "not supported" in rejected_proposal.doctor_notes.lower()

    def test_approve_nonexistent(self):
        """Test approving nonexistent proposal."""
        with TemporaryDirectory() as tmpdir:
            reviewer = ProposalReviewer(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            success = reviewer.approve("nonexistent_id", "Dr. Smith")
            assert not success

    def test_reject_nonexistent(self):
        """Test rejecting nonexistent proposal."""
        with TemporaryDirectory() as tmpdir:
            reviewer = ProposalReviewer(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            success = reviewer.reject("nonexistent_id", "Dr. Smith")
            assert not success

    def test_summary_statistics(self):
        """Test reviewer summary statistics."""
        with TemporaryDirectory() as tmpdir:
            reviewer = ProposalReviewer(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            # Create and approve/reject some proposals
            for i in range(3):
                proposal = LearningProposal(
                    case_id=f"case_{i:03d}",
                    finding_id=f"f_{i:03d}",
                    current_known_nodes={"pattern"},
                    ayra_question_target="target_a",
                    doctor_preferred_target="target_b",
                )
                reviewer.tracker._proposals[proposal.proposal_id] = proposal
                reviewer.tracker._save_proposal(proposal)

            # Approve 2, leave 1 pending
            pending = reviewer.list_pending()
            reviewer.approve(pending[0].proposal_id, "Dr. Smith")
            reviewer.approve(pending[1].proposal_id, "Dr. Smith")

            summary = reviewer.get_summary()

            print(f"\nSummary: {summary}")
            assert summary["total"] == 3
            assert summary["pending"] == 1
            assert summary["accepted"] == 2

    def test_no_graph_modification(self):
        """Test reviewer never modifies graph."""
        with TemporaryDirectory() as tmpdir:
            reviewer = ProposalReviewer(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            assert reviewer.verify_no_graph_changes() is True


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
