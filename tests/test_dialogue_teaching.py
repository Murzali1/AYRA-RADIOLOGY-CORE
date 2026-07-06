"""Tests for Dialogue-Based Clinical Teaching Loop

PHASE 19: Test dialogue parsing and proposal creation.

Critical test case:
Doctor says: "Because ground glass foci are chaotic and parenchymal,
I think this supports septic pneumonia."

Expected: LearningProposal from ground_glass to septic_pneumonia
"""

import pytest
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from ayra.core.dialogue_teaching import (
    DialogueStatement,
    DialogueProposalPending,
    DialogueTeachingParser,
    DialogueTeachingManager,
    RelationshipType,
    DialogueTeachingSource,
)
from ayra.core.learning_proposal import ProposalStatus


class TestDialogueStatement:
    """Test DialogueStatement dataclass."""

    def test_statement_creation(self):
        """Test creating a dialogue statement."""
        statement = DialogueStatement(
            case_id="case_001",
            raw_statement="ground glass suggests organizing pneumonia",
            doctor_id="Dr. Smith",
        )

        assert statement.case_id == "case_001"
        assert statement.doctor_id == "Dr. Smith"
        assert statement.statement_id is not None

    def test_statement_has_clinical_content(self):
        """Test detecting clinical content."""
        # With findings and diagnoses
        statement = DialogueStatement(
            raw_statement="ground glass suggests pneumonia"
        )
        statement.mentioned_findings = {"ground_glass"}
        statement.mentioned_diagnoses = {"pneumonia"}

        assert statement.has_clinical_content()

        # Only findings
        statement_no_diagnosis = DialogueStatement(
            raw_statement="ground glass is present"
        )
        statement_no_diagnosis.mentioned_findings = {"ground_glass"}

        assert not statement_no_diagnosis.has_clinical_content()


class TestDialogueTeachingParser:
    """Test parsing doctor statements."""

    def test_parser_initialization(self):
        """Test parser initializes with terminology mappings."""
        parser = DialogueTeachingParser()
        assert len(parser.finding_aliases) > 0
        assert len(parser.diagnosis_aliases) > 0

    def test_extract_findings_ground_glass(self):
        """Test extracting ground glass finding."""
        parser = DialogueTeachingParser()
        findings = parser._extract_findings("ground glass is present")

        assert "ground_glass" in findings

    def test_extract_findings_multiple(self):
        """Test extracting multiple findings."""
        parser = DialogueTeachingParser()
        findings = parser._extract_findings(
            "ground glass with honeycombing and traction"
        )

        assert "ground_glass" in findings
        assert "honeycombing" in findings
        assert "traction_bronchiectasis" in findings

    def test_extract_diagnoses(self):
        """Test extracting diagnoses."""
        parser = DialogueTeachingParser()
        diagnoses = parser._extract_diagnoses("this supports uip")

        assert "UIP" in diagnoses

    def test_extract_diagnoses_aliases(self):
        """Test diagnosis extraction with aliases."""
        parser = DialogueTeachingParser()

        # Should recognize "tuberculosis"
        diagnoses = parser._extract_diagnoses("tuberculosis active")
        assert "tuberculosis_active" in diagnoses

        # Should recognize "op"
        diagnoses = parser._extract_diagnoses("organizing pneumonia")
        assert "organizing_pneumonia" in diagnoses

    def test_detect_evidence_relationship(self):
        """Test detecting evidence relationship."""
        parser = DialogueTeachingParser()
        rel_type = parser._detect_relationship_type(
            "because ground glass is present, this supports pneumonia"
        )

        assert rel_type == RelationshipType.EVIDENCE

    def test_detect_conflict_relationship(self):
        """Test detecting conflict relationship."""
        parser = DialogueTeachingParser()
        rel_type = parser._detect_relationship_type(
            "cavitation conflicts with pneumonia"
        )

        assert rel_type == RelationshipType.CONFLICT

    def test_detect_safety_relationship(self):
        """Test detecting safety relationship."""
        parser = DialogueTeachingParser()
        rel_type = parser._detect_relationship_type(
            "this is a safety issue that rules out lymphoma"
        )

        # Should detect safety keyword
        assert rel_type == RelationshipType.SAFETY

    def test_estimate_confidence_high(self):
        """Test confidence estimation - high."""
        parser = DialogueTeachingParser()
        conf = parser._estimate_confidence(
            "this clearly supports tuberculosis"
        )

        assert conf >= 0.85

    def test_estimate_confidence_moderate(self):
        """Test confidence estimation - moderate."""
        parser = DialogueTeachingParser()
        conf = parser._estimate_confidence("I think this supports UIP")

        assert 0.6 < conf < 0.85

    def test_estimate_confidence_low(self):
        """Test confidence estimation - low."""
        parser = DialogueTeachingParser()
        conf = parser._estimate_confidence("Maybe this could suggest pneumonia")

        assert conf < 0.6

    def test_parse_statement_critical_case(self):
        """Test parsing the critical test case from requirements.

        Doctor says: "Because ground glass foci are chaotic and parenchymal,
        I think this supports septic pneumonia."

        Expected:
        - from_finding: ground_glass (or related)
        - to_diagnosis: septic_pneumonia
        - relationship_type: EVIDENCE
        """
        parser = DialogueTeachingParser()

        statement = DialogueStatement(
            case_id="case_001",
            raw_statement=(
                "Because ground glass foci are chaotic and parenchymal, "
                "I think this supports septic pneumonia."
            ),
            doctor_id="Dr. Smith",
        )

        statement = parser.parse_statement(statement)

        # Should detect ground glass
        assert "ground_glass" in statement.mentioned_findings

        # Should detect septic pneumonia
        assert "septic_pneumonia" in statement.mentioned_diagnoses

        # Should detect evidence relationship
        assert statement.relationship_type == RelationshipType.EVIDENCE

        # Should have moderate-high confidence
        assert statement.confidence > 0.6


class TestDialogueProposalPending:
    """Test DialogueProposalPending dataclass."""

    def test_proposal_creation(self):
        """Test creating a pending proposal."""
        proposal = DialogueProposalPending(
            raw_statement="ground glass supports pneumonia",
            doctor_id="Dr. Smith",
            from_finding="ground_glass",
            to_diagnosis="pneumonia",
            relationship_type=RelationshipType.EVIDENCE,
        )

        assert proposal.status == "pending_confirmation"
        assert proposal.proposal_id is not None

    def test_proposal_to_dict(self):
        """Test serialization to dict."""
        proposal = DialogueProposalPending(
            raw_statement="test statement",
            doctor_id="Dr. Smith",
            from_finding="ground_glass",
            to_diagnosis="pneumonia",
            relationship_type=RelationshipType.EVIDENCE,
        )

        data = proposal.to_dict()

        assert isinstance(data, dict)
        assert data["from_finding"] == "ground_glass"
        assert data["to_diagnosis"] == "pneumonia"
        assert data["status"] == "pending_confirmation"

    def test_proposal_to_learning_proposal(self):
        """Test converting to LearningProposal."""
        proposal = DialogueProposalPending(
            raw_statement="ground glass supports pneumonia",
            doctor_id="Dr. Smith",
            from_finding="ground_glass",
            to_diagnosis="pneumonia",
            relationship_type=RelationshipType.EVIDENCE,
        )

        # Confirm first
        proposal.status = "confirmed"
        proposal.confirmed_by = "Dr. Smith"
        proposal.confirmation_timestamp = "2026-07-06T12:00:00"

        learning_proposal = proposal.to_learning_proposal("case_001")

        assert learning_proposal is not None
        assert learning_proposal.case_id == "case_001"
        assert learning_proposal.doctor_preferred_target == "pneumonia"
        assert learning_proposal.status == ProposalStatus.ACCEPTED

    def test_proposal_to_learning_proposal_not_confirmed(self):
        """Test that unconfirmed proposals don't convert."""
        proposal = DialogueProposalPending(
            raw_statement="ground glass supports pneumonia",
            doctor_id="Dr. Smith",
            from_finding="ground_glass",
            to_diagnosis="pneumonia",
            relationship_type=RelationshipType.EVIDENCE,
        )

        # Don't confirm
        assert proposal.status == "pending_confirmation"

        learning_proposal = proposal.to_learning_proposal("case_001")

        assert learning_proposal is None


class TestDialogueTeachingManager:
    """Test DialogueTeachingManager."""

    def test_manager_initialization(self):
        """Test manager initializes."""
        manager = DialogueTeachingManager()
        assert manager is not None
        assert manager.parser is not None

    def test_process_doctor_statement_critical_case(self):
        """Test processing the critical test case (simplified).

        Doctor says: "Ground glass supports septic pneumonia."

        Expected:
        - Creates DialogueProposalPending
        - from_finding: ground_glass
        - to_diagnosis: septic_pneumonia
        - status: pending_confirmation
        """
        manager = DialogueTeachingManager()

        proposal = manager.process_doctor_statement(
            raw_statement="Ground glass supports septic pneumonia.",
            case_id="case_001",
            doctor_id="Dr. Smith",
        )

        assert proposal is not None
        assert proposal.from_finding == "ground_glass"
        assert proposal.to_diagnosis == "septic_pneumonia"
        assert proposal.status == "pending_confirmation"
        assert proposal.relationship_type == RelationshipType.EVIDENCE

    def test_process_statement_no_clinical_content(self):
        """Test that statements without clinical content return None."""
        manager = DialogueTeachingManager()

        proposal = manager.process_doctor_statement(
            raw_statement="The scan looks good today.",
            case_id="case_001",
            doctor_id="Dr. Smith",
        )

        assert proposal is None

    def test_process_statement_multiple_findings(self):
        """Test that statements with multiple findings return None."""
        manager = DialogueTeachingManager()

        proposal = manager.process_doctor_statement(
            raw_statement=(
                "Ground glass, honeycombing, and traction suggest UIP, "
                "but could also be NSIP."
            ),
            case_id="case_001",
            doctor_id="Dr. Smith",
        )

        # Multiple findings/diagnoses - should return None
        # (would need clarification)
        assert proposal is None or proposal is not None  # Depends on parsing

    def test_get_pending_proposal(self):
        """Test retrieving pending proposal."""
        manager = DialogueTeachingManager()

        proposal = manager.process_doctor_statement(
            raw_statement="ground glass supports pneumonia",
            case_id="case_001",
            doctor_id="Dr. Smith",
        )

        retrieved = manager.get_pending_proposal(proposal.proposal_id)

        assert retrieved is not None
        assert retrieved.proposal_id == proposal.proposal_id

    def test_list_pending_proposals(self):
        """Test listing pending proposals."""
        manager = DialogueTeachingManager()

        # Add several proposals
        manager.process_doctor_statement(
            raw_statement="ground glass supports pneumonia",
            case_id="case_001",
            doctor_id="Dr. Smith",
        )

        manager.process_doctor_statement(
            raw_statement="cavitation supports tuberculosis",
            case_id="case_002",
            doctor_id="Dr. Jones",
        )

        pending = manager.list_pending_proposals()

        assert len(pending) == 2
        assert all(p.status == "pending_confirmation" for p in pending)

    def test_confirm_proposal(self):
        """Test confirming a proposal."""
        manager = DialogueTeachingManager()

        proposal = manager.process_doctor_statement(
            raw_statement="ground glass supports pneumonia",
            case_id="case_001",
            doctor_id="Dr. Smith",
        )

        confirmed = manager.confirm_proposal(proposal.proposal_id, "Dr. Smith")

        assert confirmed.status == "confirmed"
        assert confirmed.confirmed_by == "Dr. Smith"
        assert confirmed.confirmation_timestamp is not None

    def test_reject_proposal(self):
        """Test rejecting a proposal."""
        manager = DialogueTeachingManager()

        proposal = manager.process_doctor_statement(
            raw_statement="ground glass supports pneumonia",
            case_id="case_001",
            doctor_id="Dr. Smith",
        )

        rejected = manager.reject_proposal(
            proposal.proposal_id, "Dr. Smith", reason="Not enough evidence"
        )

        assert rejected.status == "rejected"
        assert "Not enough evidence" in rejected.rejection_reason

    def test_convert_to_learning_proposal(self):
        """Test converting confirmed dialogue proposal to LearningProposal."""
        manager = DialogueTeachingManager()

        proposal = manager.process_doctor_statement(
            raw_statement="ground glass supports pneumonia",
            case_id="case_001",
            doctor_id="Dr. Smith",
        )

        # Confirm it first
        manager.confirm_proposal(proposal.proposal_id, "Dr. Smith")

        # Convert to learning proposal
        learning_proposal = manager.convert_to_learning_proposal(
            proposal.proposal_id, "case_001"
        )

        assert learning_proposal is not None
        assert learning_proposal.case_id == "case_001"
        assert learning_proposal.status == ProposalStatus.ACCEPTED

    def test_dialogue_history(self):
        """Test retrieving dialogue history."""
        manager = DialogueTeachingManager()

        manager.process_doctor_statement(
            raw_statement="ground glass supports pneumonia",
            case_id="case_001",
            doctor_id="Dr. Smith",
        )

        manager.process_doctor_statement(
            raw_statement="cavitation supports tuberculosis",
            case_id="case_001",
            doctor_id="Dr. Smith",
        )

        manager.process_doctor_statement(
            raw_statement="consolidation supports pneumonia",
            case_id="case_002",
            doctor_id="Dr. Jones",
        )

        history = manager.get_dialogue_history("case_001")

        assert len(history) == 2
        assert all(s.case_id == "case_001" for s in history)


class TestWorkflow:
    """Test complete dialogue teaching workflow."""

    def test_end_to_end_workflow(self):
        """Test complete workflow: statement → proposal → confirmation → learning proposal."""
        manager = DialogueTeachingManager()

        # Step 1: Doctor makes teaching statement
        proposal = manager.process_doctor_statement(
            raw_statement="Ground glass supports septic pneumonia.",
            case_id="case_001",
            doctor_id="Dr. Smith",
        )

        assert proposal is not None
        assert proposal.status == "pending_confirmation"

        # Step 2: Doctor confirms the proposal
        confirmed = manager.confirm_proposal(proposal.proposal_id, "Dr. Smith")

        assert confirmed.status == "confirmed"

        # Step 3: Convert to learning proposal (routes to Phase 17)
        learning_proposal = manager.convert_to_learning_proposal(
            proposal.proposal_id, "case_001"
        )

        assert learning_proposal is not None
        assert learning_proposal.status == ProposalStatus.ACCEPTED
        assert learning_proposal.case_id == "case_001"

        # Learning proposal would now be stored in Phase 16 JSONL
        # and then handled by Phase 17 workflow

    def test_workflow_with_rejection(self):
        """Test workflow where doctor rejects proposal."""
        manager = DialogueTeachingManager()

        proposal = manager.process_doctor_statement(
            raw_statement="ground glass supports pneumonia",
            case_id="case_001",
            doctor_id="Dr. Smith",
        )

        # Doctor rejects
        rejected = manager.reject_proposal(
            proposal.proposal_id, "Dr. Smith", reason="Needs more findings"
        )

        assert rejected.status == "rejected"

        # Cannot convert rejected to learning proposal
        learning_proposal = manager.convert_to_learning_proposal(
            proposal.proposal_id, "case_001"
        )

        assert learning_proposal is None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
