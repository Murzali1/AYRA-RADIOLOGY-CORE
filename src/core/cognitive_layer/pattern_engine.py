"""
Pattern Engine for diagnostic pattern evaluation (Phase B: PATTERN Layer)

Evaluates morphological patterns from FEATURE activations in observe-only mode.
Does not modify GraphState or CognitiveSession state.
"""

from typing import Dict, List, Mapping, Optional, Sequence
from datetime import datetime

from .types import (
    PatternEngineConfig,
    PatternDefinition,
    PatternEvaluation,
    PatternStatus,
    PatternFeatureRequirement,
    NodeActivationState,
    ContextFact,
)


class PatternEngine:
    """
    Evaluates diagnostic patterns from feature activations.

    Architecture:
    - Reads: NodeActivationState[], ContextFact[]
    - Computes: PatternEvaluation[]
    - Mutates: nothing (observe-only)
    - Stores: pattern registry only
    """

    def __init__(self, config: Optional[PatternEngineConfig] = None):
        """Initialize pattern engine"""
        self.config = config or PatternEngineConfig()
        self.patterns: Dict[str, PatternDefinition] = {}
        self.created_at = datetime.now()
        self.last_evaluation: Optional[List[PatternEvaluation]] = None
        self.evaluation_count = 0

    def add_pattern(self, pattern: PatternDefinition) -> bool:
        """Register a pattern definition"""
        if pattern.id in self.patterns:
            return False

        self.patterns[pattern.id] = pattern
        return True

    def remove_pattern(self, pattern_id: str) -> bool:
        """Unregister a pattern"""
        if pattern_id not in self.patterns:
            return False

        del self.patterns[pattern_id]
        return True

    def get_pattern(self, pattern_id: str) -> Optional[PatternDefinition]:
        """Get pattern definition by ID"""
        return self.patterns.get(pattern_id)

    def list_patterns(self) -> List[PatternDefinition]:
        """Get all patterns"""
        return list(self.patterns.values())

    def evaluate_pattern(
        self,
        pattern_id: str,
        *,
        node_states: Mapping[str, NodeActivationState],
        context_facts: Sequence[ContextFact],
    ) -> Optional[PatternEvaluation]:
        """Evaluate a single pattern"""
        pattern = self.patterns.get(pattern_id)
        if not pattern:
            return None

        return self._evaluate(pattern, node_states, context_facts)

    def evaluate_all(
        self,
        *,
        node_states: Mapping[str, NodeActivationState],
        context_facts: Sequence[ContextFact],
    ) -> List[PatternEvaluation]:
        """Evaluate all patterns"""
        evaluations = []

        for pattern in self.patterns.values():
            evaluation = self._evaluate(pattern, node_states, context_facts)
            evaluations.append(evaluation)

        # Sort deterministically
        if self.config.deterministic_sorting:
            evaluations.sort(
                key=lambda e: (
                    -self._status_priority(e.status),
                    -e.activation,
                    -e.confidence,
                    e.pattern_id,
                )
            )

        self.last_evaluation = evaluations
        self.evaluation_count += 1

        return evaluations

    def get_active_patterns(
        self, minimum_status: Optional[PatternStatus] = None
    ) -> List[PatternEvaluation]:
        """Get active/probable patterns"""
        if not self.last_evaluation:
            return []

        if minimum_status is None:
            minimum_status = PatternStatus.PROBABLE

        threshold = self._status_priority(minimum_status)

        return [
            e
            for e in self.last_evaluation
            if self._status_priority(e.status) >= threshold
        ]

    def explain_pattern(self, pattern_id: str) -> Optional[PatternEvaluation]:
        """Get latest evaluation for a pattern"""
        if not self.last_evaluation:
            return None

        for eval in self.last_evaluation:
            if eval.pattern_id == pattern_id:
                return eval

        return None

    def clear_session_state(self) -> None:
        """Clear evaluation history"""
        self.last_evaluation = None
        self.evaluation_count = 0

    # ===== Private Methods =====

    def _evaluate(
        self,
        pattern: PatternDefinition,
        node_states: Mapping[str, NodeActivationState],
        context_facts: Sequence[ContextFact],
    ) -> PatternEvaluation:
        """Evaluate a pattern against current state"""

        # Evaluate required features
        required_score, matched_required, missing_required, critical_missing = (
            self._evaluate_feature_group(
                pattern.required_features, node_states, context_facts
            )
        )

        # Evaluate supporting features
        supporting_score, matched_supporting, _, _ = self._evaluate_feature_group(
            pattern.supporting_features, node_states, context_facts
        )

        # Evaluate conflicting features
        conflict_score, matched_conflicting, _, critical_conflict = (
            self._evaluate_feature_group(
                pattern.conflicting_features, node_states, context_facts
            )
        )

        # Context score (simplified: 0 or 1)
        context_score = self._evaluate_context(context_facts)

        # Calculate required ratio
        if pattern.required_features:
            total_required_weight = sum(f.weight for f in pattern.required_features)
            required_weight_sum = sum(
                f.weight
                for f in pattern.required_features
                if f.feature_id in matched_required
            )
            required_ratio = (
                required_weight_sum / total_required_weight if total_required_weight > 0 else 0
            )
        else:
            required_ratio = 1.0

        # Apply conflict penalty
        conflict_penalty = (
            self.config.critical_conflict_penalty
            if critical_conflict
            else self.config.default_conflict_penalty * conflict_score
        )

        # Calculate activation
        activation = (
            self.config.required_weight * required_score
            + self.config.supporting_weight * supporting_score
            + self.config.context_weight * context_score
            - conflict_penalty
        )
        activation = max(self.config.clamp_min, min(self.config.clamp_max, activation))

        # Determine status
        status = self._determine_status(
            pattern,
            activation,
            required_ratio,
            critical_missing,
            critical_conflict,
            matched_required,
        )

        # Build explanation
        explanation = self._build_explanation(
            pattern,
            status,
            activation,
            required_ratio,
            matched_required,
            missing_required,
            matched_supporting,
            matched_conflicting,
        )

        # Confidence: how well does evidence match requirements
        total_features = (
            len(pattern.required_features)
            + len(pattern.supporting_features)
            + len(pattern.conflicting_features)
        )
        matched_features = (
            len(matched_required) + len(matched_supporting) + len(matched_conflicting)
        )
        confidence = matched_features / total_features if total_features > 0 else 0

        return PatternEvaluation(
            pattern_id=pattern.id,
            status=status,
            activation=activation,
            confidence=confidence,
            required_score=required_score,
            supporting_score=supporting_score,
            context_score=context_score,
            conflict_penalty=conflict_penalty,
            required_ratio=required_ratio,
            matched_required_features=tuple(sorted(matched_required)),
            missing_required_features=tuple(sorted(missing_required)),
            matched_supporting_features=tuple(sorted(matched_supporting)),
            matched_conflicting_features=tuple(sorted(matched_conflicting)),
            blocked_by_critical_missing=tuple(sorted(critical_missing)),
            blocked_by_critical_conflict=tuple(sorted(critical_conflict)),
            explanation=explanation,
        )

    def _evaluate_feature_group(
        self,
        features: tuple[PatternFeatureRequirement, ...],
        node_states: Mapping[str, NodeActivationState],
        context_facts: Sequence[ContextFact],
    ) -> tuple[float, set[str], set[str], set[str]]:
        """
        Evaluate a group of features.

        Returns: (score, matched_set, missing_set, critical_missing_set)
        """
        matched = set()
        missing = set()
        critical_missing = set()

        total_weight = 0
        matched_weight = 0

        for feature_req in features:
            total_weight += feature_req.weight
            node_state = node_states.get(feature_req.feature_id)

            if not node_state:
                missing.add(feature_req.feature_id)
                if feature_req.critical:
                    critical_missing.add(feature_req.feature_id)
                continue

            # Check minimum activation
            if node_state.activation < feature_req.minimum_activation:
                missing.add(feature_req.feature_id)
                if feature_req.critical:
                    critical_missing.add(feature_req.feature_id)
                continue

            # Check scope/location/distribution if specified
            if not self._check_feature_properties(
                feature_req, node_state, context_facts
            ):
                missing.add(feature_req.feature_id)
                if feature_req.critical:
                    critical_missing.add(feature_req.feature_id)
                continue

            # Feature matches
            matched.add(feature_req.feature_id)
            matched_weight += feature_req.weight

        # Calculate group score
        score = matched_weight / total_weight if total_weight > 0 else 0

        return score, matched, missing, critical_missing

    def _check_feature_properties(
        self,
        feature_req: PatternFeatureRequirement,
        node_state: NodeActivationState,
        context_facts: Sequence[ContextFact],
    ) -> bool:
        """Check if feature properties match requirements"""
        # On Phase B3: simplified - just check activation
        # In future: check scope, location, distribution from context_facts

        return True

    def _evaluate_context(self, context_facts: Sequence[ContextFact]) -> float:
        """Evaluate context contribution"""
        # Phase B3: simplified - return 1.0 or 0.0 based on confidence
        if not context_facts:
            return 1.0

        total_confidence = sum(f.confidence for f in context_facts)
        return min(1.0, total_confidence / len(context_facts)) if context_facts else 1.0

    def _determine_status(
        self,
        pattern: PatternDefinition,
        activation: float,
        required_ratio: float,
        critical_missing: set[str],
        critical_conflict: set[str],
        matched_required: set[str],
    ) -> PatternStatus:
        """Determine pattern status from evaluation"""

        # Activation thresholds first
        if activation >= pattern.minimum_active_score:
            status = PatternStatus.ACTIVE
        elif activation >= pattern.minimum_probable_score:
            status = PatternStatus.PROBABLE
        elif matched_required or (activation > 0):
            status = PatternStatus.PARTIAL
        else:
            status = PatternStatus.INACTIVE

        # Critical blocks override if applicable
        if status != PatternStatus.INACTIVE:
            if critical_conflict:
                return PatternStatus.CONFLICTED
            if critical_missing and required_ratio < pattern.minimum_required_ratio:
                return PatternStatus.INSUFFICIENT_DATA

        return status

    def _build_explanation(
        self,
        pattern: PatternDefinition,
        status: PatternStatus,
        activation: float,
        required_ratio: float,
        matched_required: set[str],
        missing_required: set[str],
        matched_supporting: set[str],
        matched_conflicting: set[str],
    ) -> str:
        """Build human-readable explanation"""
        parts = [
            f"Pattern: {pattern.label}",
            f"Status: {status.value}",
            f"Activation: {activation:.2f}",
            f"Required ratio: {required_ratio:.2f}",
        ]

        if matched_required:
            parts.append(f"Matched required: {', '.join(sorted(matched_required))}")

        if missing_required:
            parts.append(f"Missing required: {', '.join(sorted(missing_required))}")

        if matched_supporting:
            parts.append(f"Matched supporting: {', '.join(sorted(matched_supporting))}")

        if matched_conflicting:
            parts.append(f"Conflicting present: {', '.join(sorted(matched_conflicting))}")

        return " | ".join(parts)

    def _status_priority(self, status: PatternStatus) -> int:
        """Priority for sorting (higher = more important)"""
        priorities = {
            PatternStatus.ACTIVE: 5,
            PatternStatus.PROBABLE: 4,
            PatternStatus.PARTIAL: 3,
            PatternStatus.CONFLICTED: 2,
            PatternStatus.INSUFFICIENT_DATA: 1,
            PatternStatus.INACTIVE: 0,
        }
        return priorities.get(status, 0)

    def get_stats(self) -> Dict:
        """Get statistics"""
        return {
            "total_patterns": len(self.patterns),
            "evaluation_count": self.evaluation_count,
            "last_evaluation_size": len(self.last_evaluation) if self.last_evaluation else 0,
        }

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "patterns_count": len(self.patterns),
            "stats": self.get_stats(),
        }
