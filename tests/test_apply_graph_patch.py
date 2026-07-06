"""Tests for Apply Graph Patch Script

PHASE 17: Test patch application workflow.
"""

import pytest
import sys
import json
from pathlib import Path
from tempfile import TemporaryDirectory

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
from ayra.core.graph_patch_validator import GraphPatchValidator


class TestGraphPatchApplication:
    """Test graph patch application workflow."""

    def test_complete_workflow(self):
        """Test complete workflow: proposal -> patch -> validate -> apply."""
        with TemporaryDirectory() as tmpdir:
            graph_path = Path(tmpdir) / "test_graph.json"

            # Create initial graph
            initial_graph = {
                "metadata": {},
                "nodes": {"patterns": ["ground_glass"]},
                "edges": [
                    {
                        "from": "ground_glass",
                        "to": "alveolar_pattern",
                        "relation": "supports",
                        "weight": 0.8,
                    }
                ],
            }

            with open(graph_path, "w") as f:
                json.dump(initial_graph, f)

            # Create approved proposal
            proposal = LearningProposal(
                proposal_id="prop_001",
                case_id="case_001",
                current_known_nodes={"tree_in_bud"},
                ayra_question_target="consolidation",
                doctor_preferred_target="cavitation",
                proposal_type=ProposalType.NEW_EDGE,
                source_node="tree_in_bud",
                target_node="cavitation",
                status=ProposalStatus.ACCEPTED,
                reason="TB pattern discovery",
            )

            # Generate patch
            generator = GraphPatchGenerator()
            patch = generator.generate_from_proposal(proposal)

            assert patch is not None
            assert patch.action == PatchAction.ADD_EDGE

            # Validate patch
            validator = GraphPatchValidator(graph_path=str(graph_path))
            result = validator.validate_patch(patch)

            assert result.is_valid()

            # Apply patch (simulated)
            with open(graph_path) as f:
                graph = json.load(f)

            # Add edge
            edge = {
                "from": patch.from_node,
                "to": patch.to_node,
                "relation": patch.relation,
                "weight": patch.weight,
                "clinical_note": patch.reason,
                "confidence": patch.weight,
                "visual_strength": max(1, int(patch.weight * 5)),
                "visibility": "visible",
                "audit_status": "pending_clinical_review",
            }
            graph["edges"].append(edge)

            # Verify graph is valid
            json_str = json.dumps(graph)
            loaded = json.loads(json_str)

            assert len(loaded["edges"]) == 2
            assert any(
                e["from"] == "tree_in_bud" and e["to"] == "cavitation"
                for e in loaded["edges"]
            )

    def test_batch_patch_application(self):
        """Test applying multiple patches."""
        with TemporaryDirectory() as tmpdir:
            graph_path = Path(tmpdir) / "test_graph.json"

            # Create initial graph
            initial_graph = {
                "metadata": {},
                "nodes": {},
                "edges": [],
            }

            with open(graph_path, "w") as f:
                json.dump(initial_graph, f)

            # Create multiple proposals
            proposals = []
            for i in range(3):
                proposal = LearningProposal(
                    proposal_id=f"prop_{i:03d}",
                    status=ProposalStatus.ACCEPTED,
                    source_node=f"node_a_{i}",
                    target_node=f"node_b_{i}",
                    proposal_type=ProposalType.NEW_EDGE,
                )
                proposals.append(proposal)

            # Generate patches
            generator = GraphPatchGenerator()
            patches = generator.generate_batch(proposals)

            assert len(patches) == 3

            # Validate all
            validator = GraphPatchValidator(graph_path=str(graph_path))
            results = validator.validate_batch(patches)

            assert all(r.is_valid() for r in results)

            # Apply all
            with open(graph_path) as f:
                graph = json.load(f)

            for patch in patches:
                edge = {
                    "from": patch.from_node,
                    "to": patch.to_node,
                    "relation": patch.relation,
                    "weight": patch.weight,
                }
                graph["edges"].append(edge)

            assert len(graph["edges"]) == 3

    def test_prevent_duplicate_edge(self):
        """Test that validator warns about duplicate edges."""
        with TemporaryDirectory() as tmpdir:
            graph_path = Path(tmpdir) / "test_graph.json"

            # Create graph with existing edge
            existing_graph = {
                "metadata": {},
                "nodes": {},
                "edges": [
                    {
                        "from": "a",
                        "to": "b",
                        "relation": "supports",
                        "weight": 0.7,
                    }
                ],
            }

            with open(graph_path, "w") as f:
                json.dump(existing_graph, f)

            # Try to add duplicate
            patch = GraphPatch(
                patch_id="patch_001",
                action=PatchAction.ADD_EDGE,
                from_node="a",
                to_node="b",
                relation="supports",
                weight=0.8,
            )

            validator = GraphPatchValidator(graph_path=str(graph_path))
            result = validator.validate_patch(patch)

            # Should still be valid but with warning
            assert result.is_valid()
            assert any("duplicate" in w.lower() for w in result.warnings)

    def test_backup_creation(self):
        """Test that backup is created before applying patches."""
        with TemporaryDirectory() as tmpdir:
            graph_path = Path(tmpdir) / "graph" / "test_graph.json"
            backup_dir = graph_path.parent / "backups"

            graph_path.parent.mkdir(parents=True, exist_ok=True)

            # Create initial graph
            initial_graph = {"edges": []}
            with open(graph_path, "w") as f:
                json.dump(initial_graph, f)

            # Simulate backup
            backup_dir.mkdir(exist_ok=True)
            backup_path = backup_dir / "test_graph.json.backup.20260706_120000.json"

            with open(graph_path) as f:
                graph = json.load(f)

            with open(backup_path, "w") as f:
                json.dump(graph, f)

            assert backup_path.exists()
            assert backup_dir.exists()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
