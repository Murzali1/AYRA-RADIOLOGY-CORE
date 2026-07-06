"""Tests for Graph Patch Generator

PHASE 17: Test patch generation from approved proposals.
"""

import pytest
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from ayra.core.learning_proposal import (
    LearningProposal,
    ProposalStatus,
    ProposalType,
)
from ayra.core.graph_patch_generator import (
    GraphPatchGenerator,
    GraphPatch,
    PatchAction,
)


class TestGraphPatchGenerator:
    """Test GraphPatchGenerator."""

    def test_generator_initialization(self):
        """Test generator initializes."""
        generator = GraphPatchGenerator()
        assert generator is not None

    def test_generate_add_edge_patch(self):
        """Test generating ADD_EDGE patch."""
        generator = GraphPatchGenerator()

        proposal = LearningProposal(
            proposal_id="prop_001",
            case_id="case_001",
            finding_id="f_001",
            current_known_nodes={"tree_in_bud"},
            ayra_question_target="consolidation",
            doctor_preferred_target="cavitation",
            proposal_type=ProposalType.NEW_EDGE,
            source_node="tree_in_bud",
            target_node="cavitation",
            status=ProposalStatus.ACCEPTED,
            reason="TB pattern discovery",
        )

        patch = generator.generate_from_proposal(proposal)

        assert patch is not None
        assert patch.proposal_id == "prop_001"
        assert patch.action == PatchAction.ADD_EDGE
        assert patch.from_node == "tree_in_bud"
        assert patch.to_node == "cavitation"
        assert patch.relation == "supports"

    def test_generate_update_weight_patch(self):
        """Test generating UPDATE_EDGE_WEIGHT patch."""
        generator = GraphPatchGenerator()

        proposal = LearningProposal(
            proposal_id="prop_002",
            case_id="case_002",
            current_known_nodes={"reticulation"},
            ayra_question_target="tree_in_bud",
            doctor_preferred_target="honeycombing",
            proposal_type=ProposalType.EDGE_WEIGHT_INCREASE,
            source_node="reticulation",
            target_node="UIP",
            status=ProposalStatus.ACCEPTED,
            proposed_weight_change=0.2,
            current_edge_weight=0.5,
            reason="UIP pattern strengthened",
        )

        patch = generator.generate_from_proposal(proposal)

        assert patch is not None
        assert patch.action == PatchAction.UPDATE_EDGE_WEIGHT
        assert patch.from_node == "reticulation"
        assert patch.to_node == "UIP"
        assert patch.weight == 0.7  # 0.5 + 0.2

    def test_generate_not_accepted_fails(self):
        """Test that non-ACCEPTED proposals don't generate patches."""
        generator = GraphPatchGenerator()

        proposal = LearningProposal(
            status=ProposalStatus.PENDING,
            current_known_nodes={"pattern"},
            source_node="node_a",
            target_node="node_b",
        )

        patch = generator.generate_from_proposal(proposal)
        assert patch is None

    def test_generate_batch(self):
        """Test generating patches from multiple proposals."""
        generator = GraphPatchGenerator()

        proposals = []
        for i in range(3):
            proposal = LearningProposal(
                proposal_id=f"prop_{i:03d}",
                case_id=f"case_{i:03d}",
                current_known_nodes={"pattern"},
                ayra_question_target="target_a",
                doctor_preferred_target="target_b",
                proposal_type=ProposalType.NEW_EDGE,
                source_node=f"node_{i}_from",
                target_node=f"node_{i}_to",
                status=ProposalStatus.ACCEPTED,
            )
            proposals.append(proposal)

        patches = generator.generate_batch(proposals)

        assert len(patches) == 3
        assert all(p.action == PatchAction.ADD_EDGE for p in patches)

    def test_batch_skips_non_accepted(self):
        """Test batch generation skips non-ACCEPTED proposals."""
        generator = GraphPatchGenerator()

        proposals = [
            LearningProposal(
                status=ProposalStatus.ACCEPTED,
                source_node="a",
                target_node="b",
                proposal_type=ProposalType.NEW_EDGE,
            ),
            LearningProposal(
                status=ProposalStatus.PENDING,
                source_node="c",
                target_node="d",
                proposal_type=ProposalType.NEW_EDGE,
            ),
            LearningProposal(
                status=ProposalStatus.ACCEPTED,
                source_node="e",
                target_node="f",
                proposal_type=ProposalType.NEW_EDGE,
            ),
        ]

        patches = generator.generate_batch(proposals, skip_non_accepted=True)

        assert len(patches) == 2

    def test_patch_to_dict(self):
        """Test patch serialization."""
        generator = GraphPatchGenerator()

        proposal = LearningProposal(
            proposal_id="prop_001",
            status=ProposalStatus.ACCEPTED,
            source_node="from",
            target_node="to",
            proposal_type=ProposalType.NEW_EDGE,
        )

        patch = generator.generate_from_proposal(proposal)
        data = patch.to_dict()

        assert isinstance(data, dict)
        assert data["patch_id"] == patch.patch_id
        assert data["action"] == "add_edge"
        assert data["from_node"] == "from"
        assert data["to_node"] == "to"

    def test_patch_to_jsonl(self):
        """Test JSONL serialization."""
        generator = GraphPatchGenerator()

        patches = []
        for i in range(2):
            proposal = LearningProposal(
                status=ProposalStatus.ACCEPTED,
                source_node=f"node_{i}_from",
                target_node=f"node_{i}_to",
                proposal_type=ProposalType.NEW_EDGE,
            )
            patch = generator.generate_from_proposal(proposal)
            patches.append(patch)

        jsonl = generator.patches_to_jsonl(patches)

        lines = jsonl.strip().split("\n")
        assert len(lines) == 2

        # Verify each line is valid JSON
        for line in lines:
            data = json.loads(line)
            assert "patch_id" in data
            assert "action" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
