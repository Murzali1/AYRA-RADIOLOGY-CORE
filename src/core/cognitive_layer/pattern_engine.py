"""
Pattern Engine for diagnostic pattern evaluation (Phase B: PATTERN Layer)

Evaluates morphological patterns from FEATURE activations in observe-only mode.
Generates checks for missing/conflicting features.
Does not modify GraphState or CognitiveSession state.
"""

from typing import Dict, List, Mapping, Optional, Sequence, Set, Tuple
from datetime import datetime

from .types import (
    PatternEngineConfig,
    PatternDefinition,
    PatternEvaluation,
    PatternStatus,
    PatternFeatureRequirement,
    PatternCheckEffectPreview,
    ExpectedPatternEffect,
    NodeActivationState,
    ContextFact,
    CheckOption,
    CognitiveCheck,
    CheckType,
    CheckStatus,
    CheckSource,
    ContradictionSeverity,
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

    # ===== Check Generation =====

    def generate_checks_for_pattern(
        self, evaluation: PatternEvaluation, pattern: PatternDefinition
    ) -> List[CognitiveCheck]:
        """Generate checks for a single pattern evaluation"""
        checks = []

        # Missing critical required features
        if evaluation.blocked_by_critical_missing:
            for feature_id in evaluation.blocked_by_critical_missing:
                check = self._create_check_for_missing_feature(
                    feature_id, evaluation, pattern
                )
                if check:
                    checks.append(check)

        # Conflicting features
        if evaluation.matched_conflicting_features:
            for feature_id in evaluation.matched_conflicting_features:
                check = self._create_check_for_conflicting_feature(
                    feature_id, evaluation, pattern
                )
                if check:
                    checks.append(check)

        # Unknown scope/distribution for matching features
        for feature_id in evaluation.matched_required_features:
            check = self._create_check_for_unverified_scope(
                feature_id, evaluation, pattern
            )
            if check:
                checks.append(check)

        return checks

    def generate_checks_for_all_patterns(
        self, evaluations: List[PatternEvaluation], patterns: Optional[Dict[str, PatternDefinition]] = None
    ) -> List[CognitiveCheck]:
        """Generate checks for all pattern evaluations"""
        if patterns is None:
            patterns = self.patterns

        all_checks = []

        for evaluation in evaluations:
            pattern = patterns.get(evaluation.pattern_id)
            if pattern:
                checks = self.generate_checks_for_pattern(evaluation, pattern)
                all_checks.extend(checks)

        # Find competing patterns
        active_patterns = [e for e in evaluations if e.status in (
            PatternStatus.ACTIVE, PatternStatus.PROBABLE
        )]
        if len(active_patterns) > 1:
            competing_check = self._create_competing_patterns_check(
                active_patterns, patterns
            )
            if competing_check:
                all_checks.append(competing_check)

        return all_checks

    def preview_check_effect(
        self,
        check_id: str,
        answer: str,
        answer_confidence: float,
        evaluations: List[PatternEvaluation],
        patterns: Optional[Dict[str, PatternDefinition]] = None,
    ) -> Optional[PatternCheckEffectPreview]:
        """Preview effect of answering a check on patterns"""
        if patterns is None:
            patterns = self.patterns

        affected_patterns = set()
        expected_effects = []
        would_resolve_conflicts = []
        would_leave_unresolved = []

        # Determine which patterns would be affected by this answer
        for evaluation in evaluations:
            affected = False

            # Check if this check relates to pattern
            if any(check_id.startswith(f"check_{evaluation.pattern_id}") for _ in [1]):
                affected = True
                affected_patterns.add(evaluation.pattern_id)

                # Predict effect based on answer and pattern state
                if "missing" in check_id:
                    direction = "SUPPORT" if answer == "yes" else "INHIBIT"
                    strength = 0.7 * answer_confidence
                    reason = f"Presence confirmed for critical feature"
                elif "conflict" in check_id:
                    direction = "INHIBIT" if answer == "yes" else "NO_CHANGE"
                    strength = 0.8 * answer_confidence
                    reason = f"Conflict resolved by clarification"
                else:
                    direction = "NO_CHANGE"
                    strength = 0.0
                    reason = "Effect on pattern unclear"

                effect = ExpectedPatternEffect(
                    pattern_id=evaluation.pattern_id,
                    direction=direction,
                    strength=strength,
                    reason=reason,
                )
                expected_effects.append(effect)

                # Track conflicts
                if evaluation.status == PatternStatus.CONFLICTED:
                    if answer == "no":
                        would_resolve_conflicts.append(evaluation.pattern_id)
                    else:
                        would_leave_unresolved.append(evaluation.pattern_id)

        return PatternCheckEffectPreview(
            check_id=check_id,
            answer=answer,
            answer_confidence=answer_confidence,
            affected_pattern_ids=tuple(sorted(affected_patterns)),
            expected_pattern_effects=tuple(expected_effects),
            would_resolve_pattern_conflicts=tuple(sorted(would_resolve_conflicts)),
            would_leave_unresolved=tuple(sorted(would_leave_unresolved)),
            would_trigger_re_evaluation=len(affected_patterns) > 0,
            explanation=f"Answer would affect {len(affected_patterns)} pattern(s)",
        )

    # ===== Private Methods =====

    def _create_check_for_missing_feature(
        self,
        feature_id: str,
        evaluation: PatternEvaluation,
        pattern: PatternDefinition,
    ) -> Optional[CognitiveCheck]:
        """Create a check for a missing required feature"""
        check_id = f"check_{evaluation.pattern_id}_missing_{feature_id}"

        # Find feature requirement
        feature_req = None
        for req in pattern.required_features:
            if req.feature_id == feature_id:
                feature_req = req
                break

        if not feature_req:
            return None

        check = CognitiveCheck(
            id=check_id,
            check_type=CheckType.CONFIRM_PRESENCE,
            status=CheckStatus.PROPOSED,
            title=f"Confirm {feature_id}",
            question=f"Verify presence of {feature_id} for {pattern.label}",
            reason=f"Critical feature missing: {feature_req.reason}",
            priority=0.9,
            severity=ContradictionSeverity.HIGH,
            source_contradiction_ids=(),
            affected_hypothesis_ids=(evaluation.pattern_id,),
            target_node_id=feature_id,
            answer_options=(
                CheckOption(value="yes", label="Present", effect="SUPPORT"),
                CheckOption(value="no", label="Absent", effect="INHIBIT"),
                CheckOption(value="unclear", label="Unclear", effect="REQUEST_MORE_DATA"),
            ),
            recommended_source=CheckSource.IMAGE,
            expected_information_gain=0.8,
            would_block_output=True,
            metadata={"pattern_id": evaluation.pattern_id, "feature_id": feature_id},
        )

        return check

    def _create_check_for_conflicting_feature(
        self,
        feature_id: str,
        evaluation: PatternEvaluation,
        pattern: PatternDefinition,
    ) -> Optional[CognitiveCheck]:
        """Create a check for a conflicting feature"""
        check_id = f"check_{evaluation.pattern_id}_conflict_{feature_id}"

        check = CognitiveCheck(
            id=check_id,
            check_type=CheckType.RESOLVE_CONTRADICTION,
            status=CheckStatus.PROPOSED,
            title=f"Resolve {feature_id} conflict",
            question=f"Verify {feature_id} finding that conflicts with {pattern.label}",
            reason="Conflicting feature contradicts pattern",
            priority=0.8,
            severity=ContradictionSeverity.MEDIUM,
            source_contradiction_ids=(),
            affected_hypothesis_ids=(evaluation.pattern_id,),
            target_node_id=feature_id,
            answer_options=(
                CheckOption(value="yes", label="Confirmed", effect="INHIBIT_PATTERN"),
                CheckOption(value="no", label="Incorrect", effect="SUPPORT_PATTERN"),
                CheckOption(value="unclear", label="Unclear", effect="REQUEST_MORE_DATA"),
            ),
            recommended_source=CheckSource.IMAGE,
            expected_information_gain=0.7,
            would_block_output=False,
            metadata={"pattern_id": evaluation.pattern_id, "feature_id": feature_id},
        )

        return check

    def _create_check_for_unverified_scope(
        self,
        feature_id: str,
        evaluation: PatternEvaluation,
        pattern: PatternDefinition,
    ) -> Optional[CognitiveCheck]:
        """Create a check for verifying scope/distribution of a feature"""
        # Only create if feature has scope/location/distribution requirement
        has_scope_requirement = False
        for req in pattern.required_features + pattern.supporting_features:
            if req.feature_id == feature_id:
                if (
                    req.required_scope
                    or req.required_location
                    or req.required_distribution
                ):
                    has_scope_requirement = True
                break

        if not has_scope_requirement:
            return None

        check_id = f"check_{evaluation.pattern_id}_scope_{feature_id}"

        check = CognitiveCheck(
            id=check_id,
            check_type=CheckType.VERIFY_SCOPE,
            status=CheckStatus.PROPOSED,
            title=f"Verify scope of {feature_id}",
            question=f"Confirm scope/distribution of {feature_id}",
            reason="Scope/distribution must match pattern requirements",
            priority=0.6,
            severity=ContradictionSeverity.LOW,
            source_contradiction_ids=(),
            affected_hypothesis_ids=(evaluation.pattern_id,),
            target_node_id=feature_id,
            answer_options=(
                CheckOption(value="matches", label="Matches requirement", effect="SUPPORT"),
                CheckOption(value="mismatch", label="Does not match", effect="INHIBIT"),
                CheckOption(value="unclear", label="Unclear", effect="REQUEST_MORE_DATA"),
            ),
            recommended_source=CheckSource.IMAGE,
            expected_information_gain=0.5,
            would_block_output=False,
            metadata={"pattern_id": evaluation.pattern_id, "feature_id": feature_id},
        )

        return check

    def _create_competing_patterns_check(
        self,
        active_patterns: List[PatternEvaluation],
        patterns: Dict[str, PatternDefinition],
    ) -> Optional[CognitiveCheck]:
        """Create a discriminating check for competing patterns"""
        if len(active_patterns) < 2:
            return None

        pattern_ids = [e.pattern_id for e in active_patterns]
        check_id = f"check_discriminate_{'_'.join(sorted(pattern_ids))}"

        check = CognitiveCheck(
            id=check_id,
            check_type=CheckType.DISCRIMINATE_PATTERNS,
            status=CheckStatus.PROPOSED,
            title="Discriminate between patterns",
            question="What key features distinguish these patterns?",
            reason="Multiple patterns are active; clarification needed",
            priority=0.85,
            severity=ContradictionSeverity.MEDIUM,
            source_contradiction_ids=(),
            affected_hypothesis_ids=tuple(pattern_ids),
            answer_options=(
                CheckOption(value="pattern_1", label=patterns[pattern_ids[0]].label, effect="SUPPORT_PATTERN_1"),
                CheckOption(value="pattern_2", label=patterns[pattern_ids[1]].label if len(pattern_ids) > 1 else "Other", effect="SUPPORT_PATTERN_2"),
                CheckOption(value="both", label="Both present", effect="SUPPORT_BOTH"),
            ),
            recommended_source=CheckSource.IMAGE,
            expected_information_gain=0.8,
            would_block_output=False,
            metadata={"competing_patterns": pattern_ids},
        )

        return check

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
