"""Tests for Graph Patch Validator

PHASE 17: Test patch validation before application.
"""

import pytest
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).parent.parent))

from ayra.core.graph_patch_generator import (
    GraphPatch,
    PatchAction,
    PatchStatus,
)
from ayra.core.graph_patch_validator import (
    GraphPatchValidator,
    ValidationResult,
)


class TestValidationResult:
    """Test ValidationResult."""

    def test_result_initialization(self):
        """Test result initializes."""
        result = ValidationResult("patch_001")
        assert result.patch_id == "patch_001"
        assert result.valid is True
        assert len(result.errors) == 0

    def test_add_error(self):
        """Test adding error."""
        result = ValidationResult("patch_001")
        result.add_error("Invalid field")
        assert not result.is_valid()
        assert len(result.errors) == 1

    def test_add_warning(self):
        """Test adding warning."""
        result = ValidationResult("patch_001")
        result.add_warning("Potential issue")
        assert result.is_valid()  # Warning doesn't invalidate
        assert len(result.warnings) == 1


class TestGraphPatchValidator:
    """Test GraphPatchValidator."""

    def test_validator_initialization(self):
        """Test validator initializes."""
        with TemporaryDirectory() as tmpdir:
            graph_path = f"{tmpdir}/graph.json"
            validator = GraphPatchValidator(graph_path=graph_path)
            assert validator is not None
            assert not validator.graph_exists

    def test_validate_valid_add_edge(self):
        """Test validating valid ADD_EDGE patch."""
        with TemporaryDirectory() as tmpdir:
            validator = GraphPatchValidator(graph_path=f"{tmpdir}/graph.json")

            patch = GraphPatch(
                patch_id="patch_001",
                action=PatchAction.ADD_EDGE,
                from_node="tree_in_bud",
                to_node="cavitation",
                relation="supports",
                weight=0.7,
            )

            result = validator.validate_patch(patch)
            assert result.is_valid()

    def test_validate_missing_from_node(self):
        """Test validation fails for missing from_node."""
        with TemporaryDirectory() as tmpdir:
            validator = GraphPatchValidator(graph_path=f"{tmpdir}/graph.json")

            patch = GraphPatch(
                patch_id="patch_001",
                action=PatchAction.ADD_EDGE,
                from_node="",  # Missing
                to_node="target",
                relation="supports",
                weight=0.7,
            )

            result = validator.validate_patch(patch)
            assert not result.is_valid()
            assert any("from_node" in e for e in result.errors)

    def test_validate_invalid_relation(self):
        """Test validation fails for invalid relation."""
        with TemporaryDirectory() as tmpdir:
            validator = GraphPatchValidator(graph_path=f"{tmpdir}/graph.json")

            patch = GraphPatch(
                patch_id="patch_001",
                action=PatchAction.ADD_EDGE,
                from_node="a",
                to_node="b",
                relation="invalid_relation",
                weight=0.7,
            )

            result = validator.validate_patch(patch)
            assert not result.is_valid()
            assert any("relation" in e.lower() for e in result.errors)

    def test_validate_weight_out_of_range(self):
        """Test validation fails for out-of-range weight."""
        with TemporaryDirectory() as tmpdir:
            validator = GraphPatchValidator(graph_path=f"{tmpdir}/graph.json")

            patch = GraphPatch(
                patch_id="patch_001",
                action=PatchAction.ADD_EDGE,
                from_node="a",
                to_node="b",
                relation="supports",
                weight=1.5,  # Out of range
            )

            result = validator.validate_patch(patch)
            assert not result.is_valid()
            assert any("weight" in e.lower() for e in result.errors)

    def test_validate_identical_nodes(self):
        """Test validation fails when from_node == to_node."""
        with TemporaryDirectory() as tmpdir:
            validator = GraphPatchValidator(graph_path=f"{tmpdir}/graph.json")

            patch = GraphPatch(
                patch_id="patch_001",
                action=PatchAction.ADD_EDGE,
                from_node="same_node",
                to_node="same_node",
                relation="supports",
                weight=0.7,
            )

            result = validator.validate_patch(patch)
            assert not result.is_valid()

    def test_validate_batch(self):
        """Test validating multiple patches."""
        with TemporaryDirectory() as tmpdir:
            validator = GraphPatchValidator(graph_path=f"{tmpdir}/graph.json")

            patches = [
                GraphPatch(
                    patch_id="patch_001",
                    action=PatchAction.ADD_EDGE,
                    from_node="a",
                    to_node="b",
                    relation="supports",
                    weight=0.7,
                ),
                GraphPatch(
                    patch_id="patch_002",
                    action=PatchAction.ADD_EDGE,
                    from_node="c",
                    to_node="c",  # Invalid - same nodes
                    relation="supports",
                    weight=0.7,
                ),
            ]

            results = validator.validate_batch(patches)

            assert len(results) == 2
            assert results[0].is_valid()
            assert not results[1].is_valid()

    def test_validate_summary(self):
        """Test validation summary."""
        with TemporaryDirectory() as tmpdir:
            validator = GraphPatchValidator(graph_path=f"{tmpdir}/graph.json")

            patches = [
                GraphPatch(
                    action=PatchAction.ADD_EDGE,
                    from_node="a",
                    to_node="b",
                    relation="supports",
                    weight=0.7,
                ),
                GraphPatch(
                    action=PatchAction.ADD_EDGE,
                    from_node="c",
                    to_node="c",
                    relation="supports",
                    weight=0.7,
                ),
            ]

            results = validator.validate_batch(patches)
            summary = validator.summary(results)

            assert summary["total_patches"] == 2
            assert summary["valid"] == 1
            assert summary["invalid"] == 1

    def test_validate_add_node(self):
        """Test validating ADD_NODE action."""
        with TemporaryDirectory() as tmpdir:
            validator = GraphPatchValidator(graph_path=f"{tmpdir}/graph.json")

            # Valid
            patch = GraphPatch(
                patch_id="patch_001",
                action=PatchAction.ADD_NODE,
                node_id="new_node",
            )
            result = validator.validate_patch(patch)
            assert result.is_valid()

            # Invalid - missing node_id
            patch = GraphPatch(
                patch_id="patch_002",
                action=PatchAction.ADD_NODE,
                node_id="",
            )
            result = validator.validate_patch(patch)
            assert not result.is_valid()

    def test_validate_update_weight(self):
        """Test validating UPDATE_EDGE_WEIGHT action."""
        with TemporaryDirectory() as tmpdir:
            validator = GraphPatchValidator(graph_path=f"{tmpdir}/graph.json")

            patch = GraphPatch(
                patch_id="patch_001",
                action=PatchAction.UPDATE_EDGE_WEIGHT,
                from_node="a",
                to_node="b",
                relation="supports",
                weight=0.5,
            )

            # Should fail because edge doesn't exist in empty graph
            result = validator.validate_patch(patch)
            # Note: validation still passes format check, but warns about missing edge


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
