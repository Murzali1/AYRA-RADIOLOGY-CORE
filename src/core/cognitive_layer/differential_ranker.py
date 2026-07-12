"""Differential Ranking Engine (Phase 5A Part 2)

Ranks hypotheses into structured differential diagnosis list based on evaluations.
"""

from typing import Dict, List, Tuple, Optional
from .types import (
    HypothesisEvaluation, HypothesisStatus,
    DifferentialRankingConfig, DifferentialCandidate, DifferentialEvaluation,
)


class DifferentialRanker:
    """Engine for ranking hypotheses into differential"""

    def __init__(self, config: Optional[DifferentialRankingConfig] = None):
        self.config = config or DifferentialRankingConfig()

    def build_differential(
        self,
        hypothesis_evaluations: Dict[str, HypothesisEvaluation],
        active_contradictions: Dict[str, any],
        current_iteration: int,
    ) -> DifferentialEvaluation:
        """
        Build ranked differential from hypothesis evaluations.

        Args:
            hypothesis_evaluations: Dict of hypothesis_id → HypothesisEvaluation
            active_contradictions: Current active contradictions
            current_iteration: Current iteration number

        Returns:
            DifferentialEvaluation with ranked candidates
        """
        if not hypothesis_evaluations:
            raise ValueError("Cannot build differential: hypothesis_evaluations empty")

        # Calculate combined scores
        scored = []
        for hyp_id, eval in hypothesis_evaluations.items():
            combined_score = self._calculate_combined_score(eval, active_contradictions)
            scored.append((hyp_id, eval, combined_score))

        # Filter by thresholds
        filtered = [
            (hid, e, s) for hid, e, s in scored
            if e.activation >= self.config.minimum_candidate_activation
            and e.confidence >= self.config.minimum_candidate_confidence
        ]

        # If filtering removed everything, keep top candidate
        if not filtered and scored:
            filtered = [scored[0]]

        # Sort: combined_score DESC, confidence DESC, activation DESC, id
        sorted_candidates = sorted(
            filtered,
            key=lambda x: (-x[2], -x[1].confidence, -x[1].activation, x[0])
        )

        # Limit to maximum_candidates
        sorted_candidates = sorted_candidates[:self.config.maximum_candidates]

        # Build candidates with arguments
        candidates = []
        for rank, (hyp_id, eval, score) in enumerate(sorted_candidates, 1):
            arguments_for = self._build_arguments_for(eval)
            arguments_against = self._build_arguments_against(eval, active_contradictions)
            uncertainty = self._build_uncertainty_reasons(eval, active_contradictions)

            candidate = DifferentialCandidate(
                hypothesis_id=hyp_id,
                rank=rank,
                activation=eval.activation,
                confidence=eval.confidence,
                status=eval.status,
                combined_score=max(0.0, min(1.0, score)),
                supporting_concept_ids=eval.supporting_concept_ids,
                supporting_pattern_ids=eval.supporting_pattern_ids,
                supporting_feature_ids=eval.supporting_feature_ids,
                supporting_context_ids=eval.supporting_context_ids,
                conflicting_evidence_ids=eval.conflicting_evidence_ids,
                required_evidence_missing=eval.required_evidence_missing,
                active_contradiction_ids=self._get_related_contradictions(hyp_id, active_contradictions),
                arguments_for=arguments_for,
                arguments_against=arguments_against,
                uncertainty_reasons=uncertainty,
                explanation=f"{hyp_id} (rank {rank}): score={score:.3f}",
            )
            candidates.append(candidate)

        # Determine leading hypothesis
        leading_id, competing_ids, is_stable = self._determine_leading(candidates)

        # Determine unresolved contradictions
        unresolved_contradictions = tuple(
            c_id for c_id, c in active_contradictions.items()
        )

        # Determine ready for summary
        ready = self._is_ready_for_summary(leading_id, is_stable, unresolved_contradictions)

        # Build differential evaluation
        differential = DifferentialEvaluation(
            candidates=tuple(candidates),
            leading_hypothesis_id=leading_id,
            competing_hypothesis_ids=competing_ids,
            confidence_in_ranking=self._calculate_ranking_confidence(candidates),
            ranking_is_stable=is_stable,
            unresolved_contradiction_ids=unresolved_contradictions,
            ready_for_summary=ready,
            evaluated_iteration=current_iteration,
            explanation=f"Differential with {len(candidates)} candidates",
        )

        return differential

    def _calculate_combined_score(
        self,
        evaluation: HypothesisEvaluation,
        active_contradictions: Dict[str, any],
    ) -> float:
        """Calculate combined score for a hypothesis."""
        base_score = (
            evaluation.activation * self.config.activation_weight +
            evaluation.confidence * self.config.confidence_weight
        )

        # Apply contradiction penalty
        related_contradictions = [
            c for c_id, c in active_contradictions.items()
        ]
        if related_contradictions:
            base_score *= (1.0 - self.config.contradiction_penalty)

        # Apply missing required penalty
        if evaluation.required_evidence_missing:
            base_score *= (1.0 - self.config.missing_required_penalty)

        return max(0.0, min(1.0, base_score))

    def _build_arguments_for(self, evaluation: HypothesisEvaluation) -> Tuple[str, ...]:
        """Build supporting arguments from evidence."""
        args = []

        for concept_id in evaluation.supporting_concept_ids:
            args.append(f"Поддерживает концепт: {concept_id}")

        for pattern_id in evaluation.supporting_pattern_ids:
            args.append(f"Поддерживает паттерн: {pattern_id}")

        for feature_id in evaluation.supporting_feature_ids:
            args.append(f"Поддерживает признак: {feature_id}")

        for context_id in evaluation.supporting_context_ids:
            args.append(f"Подходит контекст: {context_id}")

        return tuple(args)

    def _build_arguments_against(
        self,
        evaluation: HypothesisEvaluation,
        active_contradictions: Dict[str, any],
    ) -> Tuple[str, ...]:
        """Build contradicting arguments from evidence."""
        args = []

        for evidence_id in evaluation.conflicting_evidence_ids:
            args.append(f"Противоречит признак: {evidence_id}")

        for missing_id in evaluation.required_evidence_missing:
            args.append(f"Отсутствует требуемый: {missing_id}")

        related_contradictions = [
            c_id for c_id, c in active_contradictions.items()
        ]
        for contra_id in related_contradictions:
            args.append(f"Активное противоречие: {contra_id}")

        return tuple(args)

    def _build_uncertainty_reasons(
        self,
        evaluation: HypothesisEvaluation,
        active_contradictions: Dict[str, any],
    ) -> Tuple[str, ...]:
        """Build list of reasons for uncertainty."""
        reasons = []

        if evaluation.confidence < 0.6:
            reasons.append("Низкая уверенность в поддержке")

        if evaluation.required_evidence_missing:
            reasons.append("Отсутствует критический признак")

        related_contradictions = [c_id for c_id, c in active_contradictions.items()]
        if related_contradictions:
            reasons.append("Есть активные противоречия")

        return tuple(reasons)

    def _get_related_contradictions(
        self,
        hypothesis_id: str,
        active_contradictions: Dict[str, any],
    ) -> Tuple[str, ...]:
        """Get contradictions related to this hypothesis."""
        return tuple(
            c_id for c_id, c in active_contradictions.items()
        )

    def _determine_leading(
        self,
        candidates: List[DifferentialCandidate],
    ) -> Tuple[Optional[str], Tuple[str, ...], bool]:
        """Determine leading hypothesis and competition."""
        if not candidates:
            return None, (), False

        top = candidates[0]

        # Check if has sufficient confidence
        if top.confidence < self.config.minimum_leading_confidence:
            return None, (), False

        # Check if second candidate too close
        if len(candidates) > 1:
            second = candidates[1]
            margin = top.combined_score - second.combined_score

            if margin < self.config.leading_margin_threshold:
                # Competition
                return None, (top.hypothesis_id, second.hypothesis_id), False

            # Check stability
            is_stable = margin >= self.config.stable_ranking_margin
            return top.hypothesis_id, (), is_stable

        # Single candidate
        return top.hypothesis_id, (), True

    def _calculate_ranking_confidence(self, candidates: List[DifferentialCandidate]) -> float:
        """Calculate confidence in the ranking."""
        if not candidates:
            return 0.0

        if len(candidates) == 1:
            return candidates[0].confidence

        # Average of top 3 confidences
        top_n = candidates[:min(3, len(candidates))]
        avg_confidence = sum(c.confidence for c in top_n) / len(top_n)

        return max(0.0, min(1.0, avg_confidence))

    def _is_ready_for_summary(
        self,
        leading_id: Optional[str],
        is_stable: bool,
        unresolved_contradictions: Tuple[str, ...],
    ) -> bool:
        """Determine if ranking is ready for summary."""
        # Too many unresolved contradictions
        if len(unresolved_contradictions) > self.config.maximum_unresolved_contradictions_for_summary:
            return False

        # Need either leading with stability or stable ranking
        if leading_id and is_stable:
            return True

        return False
