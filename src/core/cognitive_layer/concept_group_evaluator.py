"""
Internal evidence group evaluator for ConceptEngine (Phase 3A-B Extended)

Implements:
- ANY: At least 1 group match required
- ALL: All evidence in group required
- AT_LEAST: At least N matches required
- NESTED/COMPOSITE: Recursive group evaluation

NOT public API — use through ConceptEngine.
"""

from typing import Dict, Mapping, Optional, Set, Tuple
from .types import (
    ConceptEvidenceRequirement,
    ConceptEvidenceGroup,
    ConceptEvidenceGroupEvaluation,
    EvidenceGroupMode,
    EvidencePolarity,
    PatternEvaluation,
    NodeActivationState,
    ContextFact,
)


class ConceptGroupEvaluator:
    """Internal group evaluation engine with nested group support"""

    def __init__(self, pattern_status_multipliers: Optional[Dict[str, float]] = None):
        """Initialize with pattern status multipliers"""
        self.pattern_status_multipliers = pattern_status_multipliers or {
            "ACTIVE": 1.0,
            "PROBABLE": 0.8,
            "PARTIAL": 0.4,
            "CONFLICTED": 0.0,
            "INSUFFICIENT_DATA": 0.0,
            "INACTIVE": 0.0,
        }

    def evaluate_group(
        self,
        group: ConceptEvidenceGroup,
        *,
        pattern_evaluations: Mapping[str, PatternEvaluation],
        node_states: Mapping[str, NodeActivationState],
        context_facts: Mapping[str, ContextFact],
    ) -> ConceptEvidenceGroupEvaluation:
        """
        Evaluate evidence group with optional nesting (Phase 3A-B Extended).

        Handles:
        - Direct evidence requirements
        - Child groups (nested/composite)
        - Recursive evaluation for arbitrary depth
        """
        # Validate group first
        try:
            group.validate(max_depth=5)
        except ValueError as e:
            raise ValueError(f"Invalid group structure: {e}")

        # Track matched and missing items
        matched_evidence_ids = set()
        missing_evidence_ids = set()
        unknown_evidence_ids = set()
        critical_missing_ids = set()

        evidence_scores = {}
        child_group_evals = {}
        matched_count = 0

        # 1. Evaluate direct evidence requirements
        for evidence_req in group.evidence:
            activation = self._get_evidence_activation(
                evidence_req,
                pattern_evaluations,
                node_states,
                context_facts,
            )

            if activation is None:
                unknown_evidence_ids.add(evidence_req.source_id)
                if evidence_req.critical:
                    critical_missing_ids.add(evidence_req.source_id)
                evidence_scores[evidence_req.source_id] = 0.0
                continue

            if not self._check_polarity_match(evidence_req, activation):
                missing_evidence_ids.add(evidence_req.source_id)
                if evidence_req.critical:
                    critical_missing_ids.add(evidence_req.source_id)
                evidence_scores[evidence_req.source_id] = 0.0
                continue

            if activation < evidence_req.minimum_activation:
                missing_evidence_ids.add(evidence_req.source_id)
                if evidence_req.critical:
                    critical_missing_ids.add(evidence_req.source_id)
                evidence_scores[evidence_req.source_id] = 0.0
                continue

            # Evidence matches
            matched_evidence_ids.add(evidence_req.source_id)
            evidence_scores[evidence_req.source_id] = activation
            matched_count += 1

        # 2. Evaluate child groups (recursive for nested/composite)
        for child_group in group.child_groups:
            child_eval = self.evaluate_group(
                child_group,
                pattern_evaluations=pattern_evaluations,
                node_states=node_states,
                context_facts=context_facts,
            )
            child_group_evals[child_group.id] = child_eval

            if child_eval.satisfied:
                matched_count += 1

            if child_eval.blocked_by_critical_missing:
                critical_missing_ids.add(child_group.id)

        # 3. Combine evidence and child groups for mode evaluation
        total_items = len(group.evidence) + len(group.child_groups)

        if total_items == 0:
            raise ValueError(f"Group {group.id}: empty (no evidence, no child groups)")

        # Calculate mode satisfaction
        satisfied, ratio = self._evaluate_mode(
            group.mode,
            matched_count=matched_count,
            total_count=total_items,
            minimum_matches=group.minimum_matches,
        )

        # Calculate group score
        score = self._calculate_group_score_composite(
            group.mode,
            evidence_scores,
            group.evidence,
            child_group_evals,
            group.child_groups,
            matched_count,
        )

        # Confidence: how complete is evidence coverage
        matched_or_unknown = (
            len(matched_evidence_ids) +
            len(unknown_evidence_ids) +
            sum(1 for ce in child_group_evals.values() if ce.satisfied or ce.unknown_evidence_ids)
        )
        confidence = matched_or_unknown / total_items if total_items > 0 else 0

        # Build explanation
        explanation = self._build_explanation(
            group.id,
            group.mode,
            satisfied,
            matched_count,
            total_items,
            group.minimum_matches,
            matched_evidence_ids,
            missing_evidence_ids,
        )

        return ConceptEvidenceGroupEvaluation(
            group_id=group.id,
            mode=group.mode,
            satisfied=satisfied,
            ratio=ratio,
            score=score,
            confidence=confidence,
            matched_evidence_ids=tuple(sorted(matched_evidence_ids)),
            missing_evidence_ids=tuple(sorted(missing_evidence_ids)),
            unknown_evidence_ids=tuple(sorted(unknown_evidence_ids)),
            blocked_by_critical_missing=len(critical_missing_ids) > 0,
            explanation=explanation,
        )

    def _get_evidence_activation(
        self,
        evidence_req: ConceptEvidenceRequirement,
        pattern_evaluations: Mapping[str, PatternEvaluation],
        node_states: Mapping[str, NodeActivationState],
        context_facts: Mapping[str, ContextFact],
    ) -> Optional[float]:
        """Get activation of evidence with pattern status multiplier"""
        if evidence_req.source_type == "PATTERN":
            eval = pattern_evaluations.get(evidence_req.source_id)
            if not eval:
                return None

            status_value = eval.status.value
            multiplier = self.pattern_status_multipliers.get(status_value, 0.0)
            return eval.activation * multiplier

        elif evidence_req.source_type == "FEATURE":
            state = node_states.get(evidence_req.source_id)
            return state.activation if state else None

        elif evidence_req.source_type == "CONTEXT":
            fact = context_facts.get(evidence_req.source_id)
            return fact.confidence if fact else None

        return None

    def _check_polarity_match(
        self,
        evidence_req: ConceptEvidenceRequirement,
        activation: float,
    ) -> bool:
        """Normalize polarity: PRESENT / ABSENT / UNKNOWN"""
        if evidence_req.polarity == EvidencePolarity.PRESENT:
            return activation > 0.0
        elif evidence_req.polarity == EvidencePolarity.ABSENT:
            return activation < 0.1
        else:  # UNKNOWN
            return True

    def _evaluate_mode(
        self,
        mode: EvidenceGroupMode,
        matched_count: int,
        total_count: int,
        minimum_matches: int,
    ) -> Tuple[bool, float]:
        """Evaluate group satisfaction based on mode"""
        if mode == EvidenceGroupMode.ANY:
            satisfied = matched_count >= 1
            ratio = 1.0 if satisfied else 0.0

        elif mode == EvidenceGroupMode.ALL:
            satisfied = matched_count == total_count
            ratio = matched_count / total_count if total_count > 0 else 1.0

        elif mode == EvidenceGroupMode.AT_LEAST:
            satisfied = matched_count >= minimum_matches
            ratio = min(matched_count / minimum_matches, 1.0) if minimum_matches > 0 else 0.0

        else:
            satisfied = False
            ratio = 0.0

        return satisfied, ratio

    def _calculate_group_score_composite(
        self,
        mode: EvidenceGroupMode,
        evidence_scores: Dict[str, float],
        evidence_reqs: Tuple[ConceptEvidenceRequirement, ...],
        child_group_evals: Dict[str, ConceptEvidenceGroupEvaluation],
        child_groups: Tuple[ConceptEvidenceGroup, ...],
        matched_count: int,
    ) -> float:
        """Calculate composite group score from evidence and child groups"""
        if not evidence_reqs and not child_groups:
            return 0.0

        if mode == EvidenceGroupMode.ANY:
            # ANY: use highest score among all matched items
            scores = list(evidence_scores.values()) + [
                ce.score for ce in child_group_evals.values() if ce.satisfied
            ]
            return max(scores) if scores else 0.0

        elif mode == EvidenceGroupMode.ALL or mode == EvidenceGroupMode.AT_LEAST:
            # ALL/AT_LEAST: weighted average
            total_weight = (
                sum(e.weight for e in evidence_reqs) +
                sum(g.weight for g in child_groups)
            )

            matched_weight = (
                sum(e.weight for e in evidence_reqs if evidence_scores.get(e.source_id, 0.0) > 0) +
                sum(g.weight for g in child_groups if child_group_evals.get(g.id, None) and child_group_evals[g.id].satisfied)
            )

            return matched_weight / total_weight if total_weight > 0 else 0.0

        return 0.0

    def _build_explanation(
        self,
        group_id: str,
        mode: EvidenceGroupMode,
        satisfied: bool,
        matched_count: int,
        total_count: int,
        minimum_matches: int,
        matched_ids: Set[str],
        missing_ids: Set[str],
    ) -> str:
        """Build human-readable group evaluation explanation"""
        status = "satisfied" if satisfied else "unsatisfied"
        mode_str = mode.value

        parts = [
            f"Group {group_id} ({mode_str}): {status}",
            f"Matched {matched_count}/{total_count}",
        ]

        if mode == EvidenceGroupMode.AT_LEAST:
            parts.append(f"(minimum: {minimum_matches})")

        if matched_ids:
            parts.append(f"Matched: {', '.join(sorted(matched_ids)[:3])}")

        if missing_ids:
            parts.append(f"Missing: {', '.join(sorted(missing_ids)[:3])}")

        return " | ".join(parts)
