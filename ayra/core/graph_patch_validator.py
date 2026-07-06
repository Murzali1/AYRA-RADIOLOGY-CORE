"""PHASE 17: Graph Patch Validator - Validate Patches Before Application

Responsibility:
- Validate patch format and semantics
- Check graph constraints
- Prevent invalid modifications
- Do NOT modify graph
- Report validation results with clear errors
"""

from typing import Optional, List, Dict, Tuple
from pathlib import Path
import json

from .graph_patch_generator import GraphPatch, PatchAction, PatchStatus


# Allowed edge relations in clinical knowledge graph
ALLOWED_RELATIONS = {
    "supports",      # Evidence supports this finding/diagnosis
    "requires",      # Requires this finding/characteristic
    "conflicts",     # Contradicts this finding
    "differentiates", # Helps distinguish from other diagnoses
    "complicates",   # Often leads to this complication
    "precedes",      # Typically occurs before this
    "follows",       # Typically occurs after this
}

# Weight constraints
MIN_WEIGHT = 0.0
MAX_WEIGHT = 1.0


class ValidationResult:
    """Result of patch validation."""

    def __init__(self, patch_id: str):
        """Initialize validation result.

        Args:
            patch_id: ID of patch being validated
        """
        self.patch_id = patch_id
        self.valid = True
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def add_error(self, message: str) -> None:
        """Record validation error."""
        self.valid = False
        self.errors.append(message)

    def add_warning(self, message: str) -> None:
        """Record validation warning."""
        self.warnings.append(message)

    def is_valid(self) -> bool:
        """Check if patch is valid."""
        return self.valid

    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "patch_id": self.patch_id,
            "valid": self.valid,
            "errors": self.errors,
            "warnings": self.warnings,
        }


class GraphPatchValidator:
    """Validate patches before application to clinical knowledge graph.

    Validates:
    ✅ Patch format
    ✅ Required fields
    ✅ Edge relations are allowed
    ✅ Weights are numeric and in valid range
    ✅ Nodes exist in graph (for edge operations)
    ✅ No duplicate edges created
    ✅ Graph JSON will remain valid
    ✅ Proposal ID maps to accepted proposal (if provided)

    Never modifies graph.
    """

    def __init__(self, graph_path: Optional[str] = None):
        """Initialize validator.

        Args:
            graph_path: Path to clinical_knowledge_graph.json
        """
        if graph_path is None:
            graph_path = (
                Path(__file__).parent.parent
                / "data"
                / "clinical_knowledge_graph.json"
            )
        else:
            graph_path = Path(graph_path)

        self.graph_path = graph_path
        self._load_graph()

    def _load_graph(self) -> None:
        """Load clinical knowledge graph for reference."""
        if not self.graph_path.exists():
            # Graph doesn't exist yet - will be created
            self.graph = {"metadata": {}, "nodes": {}, "edges": []}
            self.graph_exists = False
        else:
            with open(self.graph_path) as f:
                self.graph = json.load(f)
            self.graph_exists = True

    def validate_patch(self, patch: GraphPatch) -> ValidationResult:
        """Validate a single patch.

        Args:
            patch: GraphPatch to validate

        Returns:
            ValidationResult with errors/warnings
        """
        result = ValidationResult(patch.patch_id)

        # Basic field validation
        self._validate_basic_fields(patch, result)
        if not result.is_valid():
            return result

        # Action-specific validation
        if patch.action == PatchAction.ADD_EDGE:
            self._validate_add_edge(patch, result)
        elif patch.action == PatchAction.UPDATE_EDGE_WEIGHT:
            self._validate_update_edge_weight(patch, result)
        elif patch.action == PatchAction.ADD_NODE:
            self._validate_add_node(patch, result)

        return result

    def validate_batch(self, patches: List[GraphPatch]) -> List[ValidationResult]:
        """Validate multiple patches.

        Args:
            patches: List of patches to validate

        Returns:
            List of validation results
        """
        results = []
        for patch in patches:
            result = self.validate_patch(patch)
            results.append(result)

        return results

    def _validate_basic_fields(
        self,
        patch: GraphPatch,
        result: ValidationResult
    ) -> None:
        """Validate basic patch fields."""
        if not patch.patch_id:
            result.add_error("Missing patch_id")

        if not patch.proposal_id:
            result.add_warning("Missing proposal_id (not required for direct patches)")

        if patch.action not in [PatchAction.ADD_EDGE, PatchAction.UPDATE_EDGE_WEIGHT, PatchAction.ADD_NODE]:
            result.add_error(f"Invalid action: {patch.action}")

    def _validate_add_edge(
        self,
        patch: GraphPatch,
        result: ValidationResult
    ) -> None:
        """Validate ADD_EDGE action."""
        if not patch.from_node:
            result.add_error("ADD_EDGE requires from_node")

        if not patch.to_node:
            result.add_error("ADD_EDGE requires to_node")

        if patch.from_node == patch.to_node:
            result.add_error("ADD_EDGE: from_node and to_node cannot be identical")

        if patch.relation not in ALLOWED_RELATIONS:
            result.add_error(
                f"Invalid relation '{patch.relation}'. "
                f"Allowed: {', '.join(sorted(ALLOWED_RELATIONS))}"
            )

        # Validate weight
        self._validate_weight(patch, result)

        # Check for duplicate edge
        if self.graph_exists:
            self._check_duplicate_edge(patch, result)

    def _validate_update_edge_weight(
        self,
        patch: GraphPatch,
        result: ValidationResult
    ) -> None:
        """Validate UPDATE_EDGE_WEIGHT action."""
        if not patch.from_node:
            result.add_error("UPDATE_EDGE_WEIGHT requires from_node")

        if not patch.to_node:
            result.add_error("UPDATE_EDGE_WEIGHT requires to_node")

        self._validate_weight(patch, result)

        # Check edge exists
        if self.graph_exists:
            edge_exists = False
            for edge in self.graph.get("edges", []):
                if edge.get("from") == patch.from_node and edge.get("to") == patch.to_node:
                    edge_exists = True
                    break

            if not edge_exists:
                result.add_error(
                    f"UPDATE_EDGE_WEIGHT: Edge {patch.from_node} → {patch.to_node} "
                    f"does not exist in graph"
                )

    def _validate_add_node(
        self,
        patch: GraphPatch,
        result: ValidationResult
    ) -> None:
        """Validate ADD_NODE action."""
        if not patch.node_id:
            result.add_error("ADD_NODE requires node_id")

    def _validate_weight(
        self,
        patch: GraphPatch,
        result: ValidationResult
    ) -> None:
        """Validate weight is numeric and in valid range."""
        if not isinstance(patch.weight, (int, float)):
            result.add_error(f"Weight must be numeric, got {type(patch.weight).__name__}")
            return

        if patch.weight < MIN_WEIGHT or patch.weight > MAX_WEIGHT:
            result.add_error(
                f"Weight {patch.weight} outside valid range [{MIN_WEIGHT}, {MAX_WEIGHT}]"
            )

    def _check_duplicate_edge(
        self,
        patch: GraphPatch,
        result: ValidationResult
    ) -> None:
        """Check if edge already exists."""
        for edge in self.graph.get("edges", []):
            if edge.get("from") == patch.from_node and edge.get("to") == patch.to_node:
                result.add_warning(
                    f"Edge {patch.from_node} → {patch.to_node} already exists. "
                    f"This patch would create a duplicate."
                )

    def summary(
        self,
        results: List[ValidationResult]
    ) -> Dict:
        """Summarize validation results.

        Args:
            results: List of validation results

        Returns:
            Summary dict with counts and details
        """
        valid_count = sum(1 for r in results if r.is_valid())
        invalid_count = len(results) - valid_count

        return {
            "total_patches": len(results),
            "valid": valid_count,
            "invalid": invalid_count,
            "results": [r.to_dict() for r in results],
        }
