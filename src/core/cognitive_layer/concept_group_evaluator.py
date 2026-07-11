"""
Internal evidence group evaluator for ConceptEngine (Phase 3A-B Core)

Implements:
- ANY: At least 1 group match required
- ALL: All evidence in group required
- AT_LEAST: At least N matches required (configurable)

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
    """Internal group evaluation engine"""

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
        Evaluate an evidence group with logical operation.

        Returns: ConceptEvidenceGroupEvaluation with satisfaction status and scores
        """
        matched_ids = set()
        missing_ids = set()
        unknown_ids = set()
        critical_missing_ids = set()

        evidence_scores = {}

        for evidence_req in group.evidence:
            activation = self._get_evidence_activation(
                evidence_req,
                pattern_evaluations,
                node_states,
                context_facts,
            )

            if activation is None:
                # Evidence not found
                unknown_ids.add(evidence_req.source_id)
                if evidence_req.critical:
                    critical_missing_ids.add(evidence_req.source_id)
                evidence_scores[evidence_req.source_id] = 0.0
                continue

            # Check polarity match
            if not self._check_polarity_match(evidence_req, activation):
                missing_ids.add(evidence_req.source_id)
                if evidence_req.critical:
                    critical_missing_ids.add(evidence_req.source_id)
                evidence_scores[evidence_req.source_id] = 0.0
                continue

            # Check minimum activation
            if activation < evidence_req.minimum_activation:
                missing_ids.add(evidence_req.source_id)
                if evidence_req.critical:
                    critical_missing_ids.add(evidence_req.source_id)
                evidence_scores[evidence_req.source_id] = 0.0
                continue

            # Evidence matches
            matched_ids.add(evidence_req.source_id)
            evidence_scores[evidence_req.source_id] = activation

        # Evaluate group satisfaction based on mode
        satisfied, ratio = self._evaluate_mode(
            group.mode,
            matched_count=len(matched_ids),
            total_count=len(group.evidence),
            minimum_matches=group.minimum_matches,
        )

        # Calculate group score
        score = self._calculate_group_score(
            group.mode,
            evidence_scores,
            group.evidence,
            matched_ids,
        )

        # Confidence: how complete is evidence coverage
        total_evidence = len(group.evidence)
        matched_or_unknown = len(matched_ids) + len(unknown_ids)
        confidence = matched_or_unknown / total_evidence if total_evidence > 0 else 0

        # Build explanation
        explanation = self._build_explanation(
            group.id,
            group.mode,
            satisfied,
            len(matched_ids),
            len(group.evidence),
            group.minimum_matches,
            matched_ids,
            missing_ids,
        )

        return ConceptEvidenceGroupEvaluation(
            group_id=group.id,
            mode=group.mode,
            satisfied=satisfied,
            ratio=ratio,
            score=score,
            confidence=confidence,
            matched_evidence_ids=tuple(sorted(matched_ids)),
            missing_evidence_ids=tuple(sorted(missing_ids)),
            unknown_evidence_ids=tuple(sorted(unknown_ids)),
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
        """Get activation of evidence from source with pattern status multiplier"""
        if evidence_req.source_type == "PATTERN":
            eval = pattern_evaluations.get(evidence_req.source_id)
            if not eval:
                return None

            # Apply pattern status multiplier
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
        """Check if evidence polarity matches requirement"""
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
        """
        Evaluate group satisfaction based on mode.

        Returns: (satisfied: bool, ratio: float)

        Ratio semantics:
        - ANY: 1.0 if any match, 0.0 if none
        - ALL: matched/total
        - AT_LEAST: matched/minimum (clamped to [0, 1])
        """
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

    def _calculate_group_score(
        self,
        mode: EvidenceGroupMode,
        evidence_scores: Dict[str, float],
        evidence_reqs: Tuple[ConceptEvidenceRequirement, ...],
        matched_ids: Set[str],
    ) -> float:
        """Calculate group score from matched evidence"""
        if not evidence_reqs:
            return 1.0

        if mode == EvidenceGroupMode.ANY:
            # ANY: use highest matched score
            if matched_ids:
                return max(
                    evidence_scores.get(eid, 0.0)
                    for eid in matched_ids
                )
            return 0.0

        elif mode == EvidenceGroupMode.ALL:
            # ALL: average matched evidence scores
            total_weight = sum(e.weight for e in evidence_reqs)
            matched_weight = sum(
                e.weight
                for e in evidence_reqs
                if e.source_id in matched_ids
            )
            return matched_weight / total_weight if total_weight > 0 else 0.0

        elif mode == EvidenceGroupMode.AT_LEAST:
            # AT_LEAST: weighted average of top N matches
            total_weight = sum(e.weight for e in evidence_reqs)
            matched_weight = sum(
                e.weight
                for e in evidence_reqs
                if e.source_id in matched_ids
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
        """Build human-readable explanation for group evaluation"""
        status = "satisfied" if satisfied else "unsatisfied"
        mode_str = mode.value

        parts = [
            f"Group {group_id} ({mode_str}): {status}",
            f"Matched {matched_count}/{total_count}",
        ]

        if mode == EvidenceGroupMode.AT_LEAST:
            parts.append(f"(minimum: {minimum_matches})")

        if matched_ids:
            parts.append(f"Matched: {', '.join(sorted(matched_ids))}")

        if missing_ids:
            parts.append(f"Missing: {', '.join(sorted(missing_ids))}")

        return " | ".join(parts)
