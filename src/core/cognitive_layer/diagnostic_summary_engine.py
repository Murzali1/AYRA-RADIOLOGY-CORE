"""Diagnostic Reasoning Summary Engine (Phase 5A Part 3)

Builds structured diagnostic readiness summary from DifferentialEvaluation.
Does NOT create final diagnosis - only summarizes evidence readiness state.
"""

from typing import Dict, List, Optional, Tuple
from .types import (
    DiagnosticSummaryStatus,
    DiagnosticRecommendedAction,
    DiagnosticSummaryConfig,
    DiagnosticReasoningSummary,
    DifferentialEvaluation,
    ReasoningDecision,
    ReasoningDecisionType,
    ContradictionStatus,
)


class DiagnosticSummaryEngine:
    """Engine for building structured diagnostic reasoning summary"""

    def __init__(self, config: Optional[DiagnosticSummaryConfig] = None):
        self.config = config or DiagnosticSummaryConfig()

    def build_summary(
        self,
        differential_evaluation: DifferentialEvaluation,
        reasoning_decision: Optional[ReasoningDecision],
        active_contradictions: Dict[str, any],
        current_focus_check_id: Optional[str],
        current_iteration: int,
    ) -> DiagnosticReasoningSummary:
        """
        Build diagnostic reasoning summary from current evidence state.

        Args:
            differential_evaluation: Ranked differential diagnosis
            reasoning_decision: Decision gate evaluation (or None)
            active_contradictions: Current active contradictions
            current_focus_check_id: Currently selected check ID (or None)
            current_iteration: Current iteration number

        Returns:
            DiagnosticReasoningSummary with readiness state
        """
        if not differential_evaluation or not differential_evaluation.candidates:
            raise ValueError("Cannot build summary: differential_evaluation empty or has no candidates")

        # Determine summary status
        status = self._determine_status(
            differential_evaluation,
            reasoning_decision,
            active_contradictions,
        )

        # Determine recommended action
        action = self._determine_recommended_action(
            status,
            current_focus_check_id,
        )

        # Extract key evidence from top candidate
        top_candidate = differential_evaluation.candidates[0]
        key_supporting_evidence = self._aggregate_supporting_evidence(top_candidate)
        key_conflicting_evidence = self._aggregate_conflicting_evidence(top_candidate)
        missing_critical_evidence = top_candidate.required_evidence_missing

        # Build residual uncertainty from all candidates
        residual_uncertainty = self._build_residual_uncertainty(
            differential_evaluation,
            active_contradictions,
        )

        # Extract alternatives
        alternative_ids = self._extract_alternatives(
            differential_evaluation,
            self.config.maximum_alternatives,
        )

        # Determine leading confidence
        leading_confidence = (
            top_candidate.confidence
            if differential_evaluation.leading_hypothesis_id
            else 0.0
        )

        # Determine recommended next check
        recommended_next_check = self._determine_next_check(
            action,
            current_focus_check_id,
        )

        # Build explanation
        explanation = self._build_explanation(
            status,
            differential_evaluation,
        )

        # Create immutable summary
        summary = DiagnosticReasoningSummary(
            summary_status=status,
            recommended_action=action,
            leading_hypothesis_id=differential_evaluation.leading_hypothesis_id,
            alternative_hypothesis_ids=alternative_ids,
            competing_hypothesis_ids=differential_evaluation.competing_hypothesis_ids,
            leading_confidence=leading_confidence,
            ranking_confidence=differential_evaluation.confidence_in_ranking,
            ranking_is_stable=differential_evaluation.ranking_is_stable,
            key_supporting_evidence=key_supporting_evidence,
            key_conflicting_evidence=key_conflicting_evidence,
            missing_critical_evidence=missing_critical_evidence,
            unresolved_contradiction_ids=tuple(
                c_id for c_id in active_contradictions.keys()
            ),
            residual_uncertainty=residual_uncertainty,
            recommended_next_check_id=recommended_next_check,
            evaluated_iteration=current_iteration,
            explanation=explanation,
            metadata={
                "status": status.value,
                "action": action.value,
                "leading_hypothesis_id": differential_evaluation.leading_hypothesis_id,
                "competing_count": len(differential_evaluation.competing_hypothesis_ids),
                "candidate_count": len(differential_evaluation.candidates),
                "unresolved_contradictions": len(active_contradictions),
                "reasoning_level": "diagnostic_summary",
            },
        )

        return summary

    def _determine_status(
        self,
        differential_evaluation: DifferentialEvaluation,
        reasoning_decision: Optional[ReasoningDecision],
        active_contradictions: Dict[str, any],
    ) -> DiagnosticSummaryStatus:
        """Determine diagnostic summary status."""
        # Check if blocked by active critical contradiction
        blocking_severities = set(self.config.blocking_contradiction_severities)
        for c_id, c in active_contradictions.items():
            severity = c.get("severity", "medium")
            if severity in blocking_severities:
                return DiagnosticSummaryStatus.BLOCKED_BY_CONTRADICTION

        # Check if leading hypothesis available and stable
        if (
            differential_evaluation.leading_hypothesis_id
            and differential_evaluation.ranking_is_stable
            and differential_evaluation.ready_for_summary
            and differential_evaluation.confidence_in_ranking >= self.config.minimum_ranking_confidence
        ):
            return DiagnosticSummaryStatus.LEADING_HYPOTHESIS_AVAILABLE

        # Check if competing hypotheses
        if differential_evaluation.competing_hypothesis_ids:
            return DiagnosticSummaryStatus.COMPETING_HYPOTHESES

        # Check if insufficient data
        if (
            reasoning_decision
            and reasoning_decision.decision == ReasoningDecisionType.INSUFFICIENT_DATA
        ):
            return DiagnosticSummaryStatus.INSUFFICIENT_DATA

        if differential_evaluation.confidence_in_ranking < self.config.minimum_ranking_confidence:
            return DiagnosticSummaryStatus.INSUFFICIENT_DATA

        # Check if too many unresolved contradictions
        if (
            len(active_contradictions)
            > self.config.maximum_unresolved_contradictions
        ):
            return DiagnosticSummaryStatus.INSUFFICIENT_DATA

        # Default: differential only (multiple candidates, no single leader)
        return DiagnosticSummaryStatus.DIFFERENTIAL_ONLY

    def _determine_recommended_action(
        self,
        status: DiagnosticSummaryStatus,
        current_focus_check_id: Optional[str],
    ) -> DiagnosticRecommendedAction:
        """Determine recommended action based on status."""
        if status == DiagnosticSummaryStatus.LEADING_HYPOTHESIS_AVAILABLE:
            return DiagnosticRecommendedAction.PRESENT_LEADING_HYPOTHESIS

        if status == DiagnosticSummaryStatus.DIFFERENTIAL_ONLY:
            return DiagnosticRecommendedAction.PRESENT_DIFFERENTIAL

        if status == DiagnosticSummaryStatus.COMPETING_HYPOTHESES:
            # If we have a focused check, continue questioning
            if current_focus_check_id:
                return DiagnosticRecommendedAction.ASK_NEXT_QUESTION
            return DiagnosticRecommendedAction.REQUEST_ADDITIONAL_DATA

        if status == DiagnosticSummaryStatus.INSUFFICIENT_DATA:
            return DiagnosticRecommendedAction.REQUEST_ADDITIONAL_DATA

        if status == DiagnosticSummaryStatus.BLOCKED_BY_CONTRADICTION:
            return DiagnosticRecommendedAction.REVIEW_CONTRADICTION

        return DiagnosticRecommendedAction.REQUEST_ADDITIONAL_DATA

    def _aggregate_supporting_evidence(self, top_candidate) -> Tuple[str, ...]:
        """Aggregate all supporting evidence from top candidate."""
        evidence = []

        # Supporting concepts
        for cid in top_candidate.supporting_concept_ids:
            evidence.append(f"Концепт: {cid}")

        # Supporting patterns
        for pid in top_candidate.supporting_pattern_ids:
            evidence.append(f"Паттерн: {pid}")

        # Supporting features
        for fid in top_candidate.supporting_feature_ids:
            evidence.append(f"Признак: {fid}")

        # Supporting context
        for ctx_id in top_candidate.supporting_context_ids:
            evidence.append(f"Контекст: {ctx_id}")

        return tuple(evidence)

    def _aggregate_conflicting_evidence(self, top_candidate) -> Tuple[str, ...]:
        """Aggregate conflicting evidence from top candidate."""
        evidence = []

        # Conflicting evidence
        for eid in top_candidate.conflicting_evidence_ids:
            evidence.append(f"Противоречит: {eid}")

        # Contradictions
        for cid in top_candidate.active_contradiction_ids:
            evidence.append(f"Противоречие: {cid}")

        return tuple(evidence)

    def _build_residual_uncertainty(
        self,
        differential_evaluation: DifferentialEvaluation,
        active_contradictions: Dict[str, any],
    ) -> Tuple[str, ...]:
        """Build list of reasons for residual uncertainty."""
        reasons = []

        # Low ranking confidence
        if differential_evaluation.confidence_in_ranking < 0.7:
            reasons.append(f"Низкая уверенность в ранжировании ({differential_evaluation.confidence_in_ranking:.2f})")

        # Unstable ranking
        if not differential_evaluation.ranking_is_stable:
            reasons.append("Неустойчивое ранжирование - близкие кандидаты")

        # Competing hypotheses
        if differential_evaluation.competing_hypothesis_ids:
            reasons.append(
                f"Конкурирующие гипотезы: {', '.join(differential_evaluation.competing_hypothesis_ids)}"
            )

        # Active contradictions
        if active_contradictions:
            reasons.append(f"Активные противоречия ({len(active_contradictions)})")

        # Missing evidence
        if differential_evaluation.missing_critical_evidence_ids:
            reasons.append(
                f"Отсутствует критический признак ({len(differential_evaluation.missing_critical_evidence_ids)})"
            )

        # Unresolved contradictions
        if differential_evaluation.unresolved_contradiction_ids:
            reasons.append(
                f"Нерешённые противоречия ({len(differential_evaluation.unresolved_contradiction_ids)})"
            )

        return tuple(reasons)

    def _extract_alternatives(
        self,
        differential_evaluation: DifferentialEvaluation,
        max_alternatives: int,
    ) -> Tuple[str, ...]:
        """Extract alternative hypothesis IDs after top candidate."""
        if not differential_evaluation.candidates or len(differential_evaluation.candidates) < 2:
            return ()

        # Get all candidates after first
        remaining = [
            c.hypothesis_id
            for c in differential_evaluation.candidates[1:]
            if c.combined_score >= self.config.minimum_candidate_score
        ]

        # Limit to maximum_alternatives
        return tuple(remaining[:max_alternatives])

    def _determine_next_check(
        self,
        action: DiagnosticRecommendedAction,
        current_focus_check_id: Optional[str],
    ) -> Optional[str]:
        """Determine recommended next check ID.

        Only takes from current focus - does NOT select new checks.
        """
        if action == DiagnosticRecommendedAction.ASK_NEXT_QUESTION:
            # Return current focus check if available
            return current_focus_check_id

        return None

    def _build_explanation(
        self,
        status: DiagnosticSummaryStatus,
        differential_evaluation: DifferentialEvaluation,
    ) -> str:
        """Build deterministic explanation."""
        if status == DiagnosticSummaryStatus.LEADING_HYPOTHESIS_AVAILABLE:
            return (
                f"Stable leading hypothesis available: "
                f"{differential_evaluation.leading_hypothesis_id}. "
                f"Ranking confidence={differential_evaluation.confidence_in_ranking:.2f}."
            )

        if status == DiagnosticSummaryStatus.DIFFERENTIAL_ONLY:
            return (
                f"{len(differential_evaluation.candidates)} probable diagnoses. "
                f"Additional evidence required."
            )

        if status == DiagnosticSummaryStatus.COMPETING_HYPOTHESES:
            competing = ", ".join(differential_evaluation.competing_hypothesis_ids)
            return (
                f"Two competing hypotheses remain: {competing}. "
                f"Additional evidence is required."
            )

        if status == DiagnosticSummaryStatus.INSUFFICIENT_DATA:
            return (
                f"Insufficient data. "
                f"Ranking confidence={differential_evaluation.confidence_in_ranking:.2f}. "
                f"Need more investigation."
            )

        if status == DiagnosticSummaryStatus.BLOCKED_BY_CONTRADICTION:
            return (
                f"Diagnostic reasoning blocked by active contradiction. "
                f"Must resolve before proceeding."
            )

        return "Unknown diagnostic status."
