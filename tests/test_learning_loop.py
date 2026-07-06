"""Tests for AYRA Learning Loop v1

PHASE 16: Test learning proposals without automatic graph changes.

Critical principle:
- No disagreement → no proposal
- Disagreement detected → proposal created
- Proposal stored in JSONL
- Status always PENDING until doctor review
- Graph file NEVER modified by learning system
"""

import pytest
import sys
import json
from pathlib import Path
from tempfile import TemporaryDirectory

# Add source to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from ayra.core.learning_proposal import (
    LearningProposal,
    CaseFeedback,
    ProposalStatus,
    ProposalType,
    create_proposal_from_feedback,
)
from ayra.core.learning_tracker import LearningTracker


class TestLearningProposal:
    """Test LearningProposal dataclass."""

    def test_proposal_creation(self):
        """Test creating a learning proposal."""
        proposal = LearningProposal(
            case_id="case_001",
            finding_id="f_001",
            current_known_nodes={"tree_in_bud", "upper_lobe_distribution"},
            ayra_question_target="consolidation",
            doctor_preferred_target="cavitation",
            final_diagnosis_node="tuberculosis_active",
            reason="Doctor prefers cavitation question for TB differentiation",
        )

        print(f"\nProposal created:")
        print(f"  ID: {proposal.proposal_id}")
        print(f"  Status: {proposal.status.value}")
        print(f"  AYRA target: {proposal.ayra_question_target}")
        print(f"  Doctor target: {proposal.doctor_preferred_target}")

        assert proposal.proposal_id is not None
        assert proposal.status == ProposalStatus.PENDING
        assert proposal.ayra_question_target == "consolidation"
        assert proposal.doctor_preferred_target == "cavitation"

    def test_proposal_approval(self):
        """Test approving a proposal."""
        proposal = LearningProposal(
            case_id="case_001",
            finding_id="f_001",
            current_known_nodes={"tree_in_bud"},
            ayra_question_target="consolidation",
            doctor_preferred_target="cavitation",
        )

        assert proposal.status == ProposalStatus.PENDING

        proposal.approve(reviewed_by="Dr. Smith", notes="Good catch")

        assert proposal.status == ProposalStatus.ACCEPTED
        assert proposal.reviewed_by == "Dr. Smith"
        assert proposal.doctor_notes == "Good catch"
        assert proposal.reviewed_at is not None

    def test_proposal_rejection(self):
        """Test rejecting a proposal."""
        proposal = LearningProposal(
            case_id="case_001",
            finding_id="f_001",
            current_known_nodes={"tree_in_bud"},
            ayra_question_target="consolidation",
            doctor_preferred_target="cavitation",
        )

        proposal.reject(reason="Not supported by evidence", reviewed_by="Dr. Jones")

        assert proposal.status == ProposalStatus.REJECTED
        assert proposal.reviewed_by == "Dr. Jones"
        assert "Not supported" in proposal.doctor_notes

    def test_proposal_to_dict(self):
        """Test serialization."""
        proposal = LearningProposal(
            case_id="case_001",
            finding_id="f_001",
            current_known_nodes={"tree_in_bud", "upper_lobe_distribution"},
            ayra_question_target="consolidation",
            doctor_preferred_target="cavitation",
            final_diagnosis_node="tuberculosis_active",
        )

        data = proposal.to_dict()

        assert data["proposal_id"] == proposal.proposal_id
        assert data["case_id"] == "case_001"
        assert "tree_in_bud" in data["current_known_nodes"]
        assert data["status"] == "pending"


class TestCaseFeedback:
    """Test CaseFeedback dataclass."""

    def test_feedback_no_disagreement(self):
        """Test feedback with no disagreement."""
        feedback = CaseFeedback(
            case_id="case_001",
            finding_id="f_001",
            known_nodes={"tree_in_bud", "upper_lobe_distribution"},
            ayra_question_target="consolidation",
            doctor_preferred_target="consolidation",  # Same as AYRA
        )

        assert not feedback.has_disagreement()

    def test_feedback_with_disagreement(self):
        """Test feedback with disagreement."""
        feedback = CaseFeedback(
            case_id="case_001",
            finding_id="f_001",
            known_nodes={"tree_in_bud", "upper_lobe_distribution"},
            ayra_question_target="consolidation",
            doctor_preferred_target="cavitation",  # Different
        )

        assert feedback.has_disagreement()

    def test_feedback_no_doctor_preference(self):
        """Test feedback with no doctor preference (no opinion on order)."""
        feedback = CaseFeedback(
            case_id="case_001",
            finding_id="f_001",
            known_nodes={"tree_in_bud"},
            ayra_question_target="consolidation",
            doctor_preferred_target=None,
        )

        assert not feedback.has_disagreement()


class TestProposalCreation:
    """Test creating proposals from feedback."""

    def test_proposal_from_feedback_with_disagreement(self):
        """Test creating proposal when doctor disagrees."""
        feedback = CaseFeedback(
            case_id="case_001",
            finding_id="f_001",
            known_nodes={"tree_in_bud", "upper_lobe_distribution"},
            ayra_question_target="consolidation",
            doctor_preferred_target="cavitation",
            final_diagnosis="tuberculosis_active",
        )

        proposal = create_proposal_from_feedback(feedback)

        assert proposal is not None
        assert proposal.case_id == "case_001"
        assert proposal.ayra_question_target == "consolidation"
        assert proposal.doctor_preferred_target == "cavitation"
        assert proposal.status == ProposalStatus.PENDING

    def test_proposal_from_feedback_no_disagreement(self):
        """Test that no proposal created when doctor agrees."""
        feedback = CaseFeedback(
            case_id="case_001",
            finding_id="f_001",
            known_nodes={"tree_in_bud"},
            ayra_question_target="consolidation",
            doctor_preferred_target="consolidation",  # Agreement
        )

        proposal = create_proposal_from_feedback(feedback)

        assert proposal is None  # No proposal needed


class TestLearningTracker:
    """Test LearningTracker."""

    def test_tracker_initialization(self):
        """Test tracker initialization."""
        with TemporaryDirectory() as tmpdir:
            tracker = LearningTracker(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            assert tracker.proposals_file.parent.exists()
            assert len(tracker.get_pending_proposals()) == 0

    def test_record_and_detect(self):
        """Test recording feedback and detecting disagreement."""
        with TemporaryDirectory() as tmpdir:
            tracker = LearningTracker(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            # Record feedback with disagreement
            feedback = CaseFeedback(
                case_id="case_001",
                finding_id="f_001",
                known_nodes={"tree_in_bud", "upper_lobe_distribution"},
                ayra_question_target="consolidation",
                doctor_preferred_target="cavitation",
            )

            tracker.record_case_feedback(feedback)

            # Create proposals
            proposals = tracker.detect_and_create_proposals()

            print(f"\nProposals created: {len(proposals)}")
            for p in proposals:
                print(f"  - {p}")

            assert len(proposals) == 1
            assert proposals[0].status == ProposalStatus.PENDING

    def test_proposal_storage_in_jsonl(self):
        """Test that proposals are stored in JSONL."""
        with TemporaryDirectory() as tmpdir:
            proposals_file = f"{tmpdir}/proposals.jsonl"
            tracker = LearningTracker(proposals_file=proposals_file)

            feedback = CaseFeedback(
                case_id="case_001",
                finding_id="f_001",
                known_nodes={"tree_in_bud"},
                ayra_question_target="consolidation",
                doctor_preferred_target="cavitation",
            )

            tracker.record_case_feedback(feedback)
            proposals = tracker.detect_and_create_proposals()

            # Verify file was created
            assert Path(proposals_file).exists()

            # Verify content
            with open(proposals_file, "r") as f:
                lines = f.readlines()
                assert len(lines) == 1
                data = json.loads(lines[0])
                assert data["case_id"] == "case_001"

    def test_proposal_approval_workflow(self):
        """Test proposal approval workflow."""
        with TemporaryDirectory() as tmpdir:
            tracker = LearningTracker(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            feedback = CaseFeedback(
                case_id="case_001",
                finding_id="f_001",
                known_nodes={"tree_in_bud"},
                ayra_question_target="consolidation",
                doctor_preferred_target="cavitation",
            )

            tracker.record_case_feedback(feedback)
            proposals = tracker.detect_and_create_proposals()
            proposal_id = proposals[0].proposal_id

            # Check pending
            pending = tracker.get_pending_proposals()
            assert len(pending) == 1

            # Approve
            tracker.approve_proposal(
                proposal_id, reviewed_by="Dr. Smith", notes="Agreed"
            )

            # Check accepted
            accepted = tracker.get_accepted_proposals()
            assert len(accepted) == 1

            # Check pending cleared
            pending = tracker.get_pending_proposals()
            assert len(pending) == 0

    def test_summary_statistics(self):
        """Test proposal summary statistics."""
        with TemporaryDirectory() as tmpdir:
            tracker = LearningTracker(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            # Create multiple proposals
            for i in range(3):
                feedback = CaseFeedback(
                    case_id=f"case_{i:03d}",
                    finding_id=f"f_{i:03d}",
                    known_nodes={"tree_in_bud"},
                    ayra_question_target="consolidation",
                    doctor_preferred_target="cavitation",
                )
                tracker.record_case_feedback(feedback)

            proposals = tracker.detect_and_create_proposals()

            summary = tracker.get_proposal_summary()

            print(f"\nProposal summary: {summary}")

            assert summary["total_proposals"] == 3
            assert summary["pending"] == 3
            assert summary["accepted"] == 0

    def test_graph_never_modified(self):
        """Test that learning system never modifies graph."""
        with TemporaryDirectory() as tmpdir:
            tracker = LearningTracker(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            feedback = CaseFeedback(
                case_id="case_001",
                finding_id="f_001",
                known_nodes={"tree_in_bud"},
                ayra_question_target="consolidation",
                doctor_preferred_target="cavitation",
            )

            tracker.record_case_feedback(feedback)
            tracker.detect_and_create_proposals()

            # Verify graph is not modified
            assert tracker.verify_graph_unchanged() is True

            # Create/approve proposals
            proposals = tracker.get_pending_proposals()
            for p in proposals:
                tracker.approve_proposal(p.proposal_id)

            # Still not modified
            assert tracker.verify_graph_unchanged() is True


class TestNoDisagreementScenario:
    """Test scenarios with no disagreement."""

    def test_no_proposal_created(self):
        """Test that no proposal is created when AYRA and doctor agree."""
        with TemporaryDirectory() as tmpdir:
            tracker = LearningTracker(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            feedback = CaseFeedback(
                case_id="case_001",
                finding_id="f_001",
                known_nodes={"reticulation", "traction_bronchiectasis"},
                ayra_question_target="honeycombing",
                doctor_preferred_target="honeycombing",  # Agreement
                final_diagnosis="idiopathic_pulmonary_fibrosis",
            )

            tracker.record_case_feedback(feedback)
            proposals = tracker.detect_and_create_proposals()

            assert len(proposals) == 0
            assert len(tracker.get_pending_proposals()) == 0


class TestMultipleCasesScenario:
    """Test learning from multiple cases."""

    def test_multiple_cases_multiple_proposals(self):
        """Test learning from multiple disagreements across cases."""
        with TemporaryDirectory() as tmpdir:
            tracker = LearningTracker(
                proposals_file=f"{tmpdir}/proposals.jsonl"
            )

            # Case 1: Tree-in-bud case, doctor prefers cavitation
            feedback1 = CaseFeedback(
                case_id="case_001",
                finding_id="f_001",
                known_nodes={"tree_in_bud", "upper_lobe_distribution"},
                ayra_question_target="consolidation",
                doctor_preferred_target="cavitation",
                final_diagnosis="tuberculosis_active",
            )

            # Case 2: Reticulation case, doctor prefers air_trapping
            feedback2 = CaseFeedback(
                case_id="case_002",
                finding_id="f_002",
                known_nodes={"reticulation", "traction_bronchiectasis"},
                ayra_question_target="tree_in_bud",
                doctor_preferred_target="air_trapping",
                final_diagnosis="hypersensitivity_pneumonitis",
            )

            # Case 3: No disagreement
            feedback3 = CaseFeedback(
                case_id="case_003",
                finding_id="f_003",
                known_nodes={"honeycombing", "bilateral"},
                ayra_question_target="traction_bronchiectasis",
                doctor_preferred_target="traction_bronchiectasis",
                final_diagnosis="idiopathic_pulmonary_fibrosis",
            )

            tracker.record_case_feedback(feedback1)
            tracker.record_case_feedback(feedback2)
            tracker.record_case_feedback(feedback3)

            proposals = tracker.detect_and_create_proposals()

            print(f"\nMultiple cases: {len(proposals)} proposals created")
            for p in proposals:
                print(f"  - Case {p.case_id}: {p.ayra_question_target}→{p.doctor_preferred_target}")

            assert len(proposals) == 2  # Only from cases 1 and 2
            assert all(p.status == ProposalStatus.PENDING for p in proposals)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
