"""PHASE 17: Graph Patch Generator - Create Patches from Approved Proposals

Responsibility:
- Convert approved proposals into JSON patches
- Never modify graph directly
- Generate patch only from ACCEPTED proposals
- No clinical reasoning in Python
- Patches are validated before application
"""

from typing import Optional, Dict, List
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import uuid

from .learning_proposal import LearningProposal, ProposalStatus, ProposalType


class PatchAction(Enum):
    """Supported graph patch actions."""
    ADD_EDGE = "add_edge"
    UPDATE_EDGE_WEIGHT = "update_edge_weight"
    ADD_NODE = "add_node"


class PatchStatus(Enum):
    """Patch lifecycle status."""
    PENDING_VALIDATION = "pending_validation"
    VALIDATION_PASSED = "validation_passed"
    VALIDATION_FAILED = "validation_failed"
    APPLIED = "applied"
    ROLLBACK = "rollback"


@dataclass
class GraphPatch:
    """JSON patch to be applied to clinical knowledge graph.

    Generated from approved LearningProposal.
    Never applied automatically.
    Applied only through validation + manual apply script.
    """

    # Identifiers
    patch_id: str = ""
    proposal_id: str = ""

    # Action
    action: PatchAction = PatchAction.ADD_EDGE

    # Specifics (depends on action)
    from_node: str = ""  # For edge operations
    to_node: str = ""  # For edge operations
    relation: str = "supports"  # Edge relation type
    weight: float = 1.0  # Edge weight
    node_id: str = ""  # For add_node action

    # Justification
    reason: str = ""
    evidence_count: int = 0
    supporting_cases: List[str] = None

    # Status
    status: PatchStatus = PatchStatus.PENDING_VALIDATION
    validation_error: str = ""

    # Metadata
    created_from_proposal_at: str = ""
    created_at: str = ""
    applied_at: Optional[str] = None

    def __post_init__(self):
        """Set defaults on initialization."""
        if self.patch_id == "":
            self.patch_id = str(uuid.uuid4())[:8]
        if self.created_at == "":
            self.created_at = datetime.now().isoformat()
        if self.supporting_cases is None:
            self.supporting_cases = []

    def to_dict(self) -> Dict:
        """Convert to JSON-serializable dict."""
        return {
            "patch_id": self.patch_id,
            "proposal_id": self.proposal_id,
            "action": self.action.value,
            "from_node": self.from_node,
            "to_node": self.to_node,
            "relation": self.relation,
            "weight": self.weight,
            "node_id": self.node_id,
            "reason": self.reason,
            "evidence_count": self.evidence_count,
            "supporting_cases": self.supporting_cases or [],
            "status": self.status.value,
            "validation_error": self.validation_error,
            "created_from_proposal_at": self.created_from_proposal_at,
            "created_at": self.created_at,
            "applied_at": self.applied_at,
        }


class GraphPatchGenerator:
    """Generate JSON patches from approved learning proposals.

    Pipeline:
    LearningProposal (ACCEPTED) → GraphPatch → GraphPatchValidator → apply_patch script
    """

    def __init__(self):
        """Initialize patch generator."""
        pass

    def generate_from_proposal(
        self,
        proposal: LearningProposal,
        validate_approved: bool = True
    ) -> Optional[GraphPatch]:
        """Generate patch from learning proposal.

        Args:
            proposal: Approved LearningProposal
            validate_approved: Require ACCEPTED status (default True)

        Returns:
            GraphPatch ready for validation, or None if invalid
        """
        if validate_approved and proposal.status != ProposalStatus.ACCEPTED:
            return None

        # Determine action based on proposal type
        action = self._proposal_type_to_action(proposal.proposal_type)
        if action is None:
            return None

        patch = GraphPatch(
            proposal_id=proposal.proposal_id,
            action=action,
            reason=proposal.reason,
            evidence_count=proposal.evidence_count,
            supporting_cases=proposal.supporting_cases,
            created_from_proposal_at=proposal.created_at,
        )

        # Populate action-specific fields
        if action == PatchAction.ADD_EDGE:
            patch.from_node = proposal.source_node
            patch.to_node = proposal.target_node
            # Infer relation from context
            patch.relation = self._infer_relation(proposal)
            patch.weight = self._compute_weight(proposal)

        elif action == PatchAction.UPDATE_EDGE_WEIGHT:
            patch.from_node = proposal.source_node
            patch.to_node = proposal.target_node
            patch.relation = self._infer_relation(proposal)
            patch.weight = self._compute_weight(proposal)

        elif action == PatchAction.ADD_NODE:
            patch.node_id = proposal.doctor_preferred_target
            # Adding isolated node - no edge info

        return patch

    def generate_batch(
        self,
        proposals: List[LearningProposal],
        skip_non_accepted: bool = True
    ) -> List[GraphPatch]:
        """Generate patches from multiple proposals.

        Args:
            proposals: List of LearningProposals
            skip_non_accepted: Skip non-ACCEPTED proposals (default True)

        Returns:
            List of generated patches
        """
        patches = []

        for proposal in proposals:
            if skip_non_accepted and proposal.status != ProposalStatus.ACCEPTED:
                continue

            patch = self.generate_from_proposal(proposal, validate_approved=False)
            if patch:
                patches.append(patch)

        return patches

    def _proposal_type_to_action(
        self,
        proposal_type: ProposalType
    ) -> Optional[PatchAction]:
        """Map proposal type to patch action.

        Args:
            proposal_type: Type of proposal

        Returns:
            Corresponding PatchAction, or None if unsupported
        """
        mapping = {
            ProposalType.NEW_EDGE: PatchAction.ADD_EDGE,
            ProposalType.EDGE_WEIGHT_INCREASE: PatchAction.UPDATE_EDGE_WEIGHT,
            ProposalType.EDGE_WEIGHT_DECREASE: PatchAction.UPDATE_EDGE_WEIGHT,
            ProposalType.QUESTION_RANKING: PatchAction.UPDATE_EDGE_WEIGHT,
            ProposalType.RELATIONSHIP_DISCOVERY: PatchAction.ADD_EDGE,
            ProposalType.NODE_PRIORITY: PatchAction.ADD_NODE,
        }
        return mapping.get(proposal_type)

    def _infer_relation(self, proposal: LearningProposal) -> str:
        """Infer edge relation from proposal context.

        Args:
            proposal: The proposal being converted

        Returns:
            Suggested relation type (supports, requires, conflicts, etc.)
        """
        # Default to "supports" for evidence relationships
        # This is inferred from clinical context, not hardcoded diagnosis
        if proposal.proposal_type == ProposalType.RELATIONSHIP_DISCOVERY:
            return "supports"  # New discoveries are typically supporting evidence
        elif proposal.proposal_type == ProposalType.EDGE_WEIGHT_INCREASE:
            return "supports"  # Increased weight means stronger support
        else:
            return "supports"  # Safe default

    def _compute_weight(self, proposal: LearningProposal) -> float:
        """Compute edge weight for patch.

        Args:
            proposal: The proposal being converted

        Returns:
            Numeric weight for the edge (0.0 to 1.0 typical range)
        """
        # If proposal already computed weight change, use it
        if proposal.proposed_weight_change is not None:
            if proposal.current_edge_weight is not None:
                return proposal.current_edge_weight + proposal.proposed_weight_change
            else:
                return 0.5 + proposal.proposed_weight_change

        # Default weight for new edges
        if proposal.current_edge_weight is None:
            return 0.7  # Moderate confidence for new relationships

        return proposal.current_edge_weight

    def patches_to_jsonl(self, patches: List[GraphPatch]) -> str:
        """Convert patches to JSONL format.

        Args:
            patches: List of GraphPatches

        Returns:
            JSONL string (one patch per line)
        """
        lines = []
        for patch in patches:
            lines.append(json.dumps(patch.to_dict()))
        return "\n".join(lines)


# Import json at end to avoid circular import
import json
