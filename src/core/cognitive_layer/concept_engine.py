"""
Concept Engine for semantic concept evaluation (Phase 3A-B Core)

Evaluates diagnostic concepts from pattern evaluations, feature activations, and context.
Supports evidence groups (ANY/ALL/AT_LEAST) for logical grouping of requirements.
Does not modify GraphState or CognitiveSession state (observe-only).
"""

from typing import Dict, List, Mapping, Optional, Sequence, Set, Tuple
from datetime import datetime

from .types import (
    ConceptEngineConfig,
    ConceptDefinition,
    ConceptEvaluation,
    ConceptStatus,
    ConceptEvidenceRequirement,
    ConceptEvidenceGroup,
    ConceptEvidenceGroupEvaluation,
    EvidencePolarity,
    EvidenceGroupMode,
    PatternEvaluation,
    NodeActivationState,
    ContextFact,
)
from .concept_group_evaluator import ConceptGroupEvaluator


class ConceptEngine:
    """
    Evaluates diagnostic concepts from patterns, features, and context.

    Architecture:
    - Reads: PatternEvaluation[], NodeActivationState[], ContextFact[]
    - Computes: ConceptEvaluation[]
    - Mutates: nothing (observe-only)
    - Stores: concept registry only

    Supports:
    - Evidence groups with ANY/ALL/AT_LEAST modes
    - Backward compatibility with flat evidence lists
    - Pattern status multipliers (ACTIVE/PROBABLE/PARTIAL)
    - Activation vs confidence separation
    """

    def __init__(self, config: Optional[ConceptEngineConfig] = None):
        """Initialize concept engine"""
        self.config = config or ConceptEngineConfig()
        self.concepts: Dict[str, ConceptDefinition] = {}
        self.group_evaluator = ConceptGroupEvaluator(self.config.pattern_status_multipliers)
        self.created_at = datetime.now()
        self.last_evaluation: Optional[List[ConceptEvaluation]] = None
        self.evaluation_count = 0

    def add_concept(self, concept: ConceptDefinition) -> bool:
        """Register a concept definition"""
        if concept.id in self.concepts:
            return False

        self.concepts[concept.id] = concept
        return True

    def remove_concept(self, concept_id: str) -> bool:
        """Unregister a concept"""
        if concept_id not in self.concepts:
            return False

        del self.concepts[concept_id]
        return True

    def get_concept(self, concept_id: str) -> Optional[ConceptDefinition]:
        """Get concept definition by ID"""
        return self.concepts.get(concept_id)

    def list_concepts(self) -> List[ConceptDefinition]:
        """Get all concepts"""
        return list(self.concepts.values())

    def evaluate_concept(
        self,
        concept_id: str,
        *,
        pattern_evaluations: Mapping[str, PatternEvaluation],
        node_states: Mapping[str, NodeActivationState],
        context_facts: Sequence[ContextFact],
    ) -> Optional[ConceptEvaluation]:
        """Evaluate a single concept"""
        concept = self.concepts.get(concept_id)
        if not concept:
            return None

        return self._evaluate(concept, pattern_evaluations, node_states, context_facts)

    def evaluate_all(
        self,
        *,
        pattern_evaluations: Mapping[str, PatternEvaluation],
        node_states: Mapping[str, NodeActivationState],
        context_facts: Sequence[ContextFact],
    ) -> List[ConceptEvaluation]:
        """Evaluate all concepts"""
        evaluations = []

        for concept in self.concepts.values():
            evaluation = self._evaluate(concept, pattern_evaluations, node_states, context_facts)
            evaluations.append(evaluation)

        # Sort deterministically
        if self.config.deterministic_sorting:
            evaluations.sort(
                key=lambda e: (
                    -self._status_priority(e.status),
                    -e.activation,
                    -e.confidence,
                    e.concept_id,
                )
            )

        self.last_evaluation = evaluations
        self.evaluation_count += 1

        return evaluations

    def get_active_concepts(
        self, minimum_status: Optional[ConceptStatus] = None
    ) -> List[ConceptEvaluation]:
        """Get active/probable concepts"""
        if not self.last_evaluation:
            return []

        if minimum_status is None:
            minimum_status = ConceptStatus.PROBABLE

        threshold = self._status_priority(minimum_status)

        return [
            e
            for e in self.last_evaluation
            if self._status_priority(e.status) >= threshold
        ]

    def explain_concept(self, concept_id: str) -> Optional[ConceptEvaluation]:
        """Get latest evaluation for a concept"""
        if not self.last_evaluation:
            return None

        for eval in self.last_evaluation:
            if eval.concept_id == concept_id:
                return eval

        return None

    def clear_session_state(self) -> None:
        """Clear evaluation history"""
        self.last_evaluation = None
        self.evaluation_count = 0

    # ===== Private Methods =====

    def _evaluate(
        self,
        concept: ConceptDefinition,
        pattern_evaluations: Mapping[str, PatternEvaluation],
        node_states: Mapping[str, NodeActivationState],
        context_facts: Sequence[ContextFact],
    ) -> ConceptEvaluation:
        """Evaluate a concept against current state"""

        # Convert context_facts to dict for group evaluator
        context_dict = {f.id: f for f in context_facts}

        # Determine whether to use groups or legacy evidence
        use_groups = bool(
            concept.required_groups or concept.supporting_groups or concept.conflicting_groups
        )

        if use_groups:
            # Phase 3A-B Core: Use group-based evaluation
            evaluation = self._evaluate_with_groups(
                concept, pattern_evaluations, node_states, context_dict
            )
        else:
            # Backward compatibility: Use legacy flat evidence
            evaluation = self._evaluate_legacy(
                concept, pattern_evaluations, node_states, context_dict
            )

        return evaluation

    def _evaluate_with_groups(
        self,
        concept: ConceptDefinition,
        pattern_evaluations: Mapping[str, PatternEvaluation],
        node_states: Mapping[str, NodeActivationState],
        context_facts: Mapping[str, ContextFact],
    ) -> ConceptEvaluation:
        """Evaluate concept using evidence groups (Phase 3A-B)"""

        # Evaluate required groups
        required_group_evals: List[ConceptEvidenceGroupEvaluation] = []
        required_score = 0.0
        required_ratio = 1.0
        critical_missing_reqs = set()

        if concept.required_groups:
            for group in concept.required_groups:
                group_eval = self.group_evaluator.evaluate_group(
                    group,
                    pattern_evaluations=pattern_evaluations,
                    node_states=node_states,
                    context_facts=context_facts,
                )
                required_group_evals.append(group_eval)

                if group_eval.blocked_by_critical_missing:
                    critical_missing_reqs.add(group.id)

            # Calculate required_score from groups
            total_group_weight = sum(g.weight for g in concept.required_groups)
            matched_group_weight = sum(
                g.weight for g in concept.required_groups
                if any(ge.satisfied for ge in required_group_evals if ge.group_id == g.id)
            )
            required_score = (
                matched_group_weight / total_group_weight
                if total_group_weight > 0
                else 0.0
            )

            # Calculate required_ratio: how many groups are satisfied
            satisfied_count = sum(1 for ge in required_group_evals if ge.satisfied)
            total_count = len(required_group_evals)
            required_ratio = satisfied_count / total_count if total_count > 0 else 1.0

        elif concept.required_evidence:
            # Fallback: auto-convert legacy evidence to ALL group
            required_score, _, _, critical_missing_reqs = (
                self._evaluate_evidence_group(
                    concept.required_evidence,
                    pattern_evaluations,
                    node_states,
                    context_facts,
                )
            )
            if concept.required_evidence:
                total_weight = sum(e.weight for e in concept.required_evidence)
                required_ratio = required_score
            else:
                required_ratio = 1.0

        # Evaluate supporting groups
        supporting_score = 0.0
        if concept.supporting_groups:
            supporting_group_evals = [
                self.group_evaluator.evaluate_group(
                    g,
                    pattern_evaluations=pattern_evaluations,
                    node_states=node_states,
                    context_facts=context_facts,
                )
                for g in concept.supporting_groups
            ]
            total_group_weight = sum(g.weight for g in concept.supporting_groups)
            matched_group_weight = sum(
                g.weight for g in concept.supporting_groups
                if any(ge.satisfied for ge in supporting_group_evals if ge.group_id == g.id)
            )
            supporting_score = (
                matched_group_weight / total_group_weight
                if total_group_weight > 0
                else 0.0
            )
        elif concept.supporting_evidence:
            supporting_score, _, _, _ = self._evaluate_evidence_group(
                concept.supporting_evidence,
                pattern_evaluations,
                node_states,
                context_facts,
            )

        # Evaluate conflicting groups
        conflict_score = 0.0
        critical_conflict = set()
        if concept.conflicting_groups:
            conflicting_group_evals = [
                self.group_evaluator.evaluate_group(
                    g,
                    pattern_evaluations=pattern_evaluations,
                    node_states=node_states,
                    context_facts=context_facts,
                )
                for g in concept.conflicting_groups
            ]
            total_group_weight = sum(g.weight for g in concept.conflicting_groups)
            matched_group_weight = sum(
                g.weight for g in concept.conflicting_groups
                if any(ge.satisfied for ge in conflicting_group_evals if ge.group_id == g.id)
            )
            conflict_score = (
                matched_group_weight / total_group_weight
                if total_group_weight > 0
                else 0.0
            )
            critical_conflict = {
                g.id for g in concept.conflicting_groups if g.critical
                for ge in conflicting_group_evals if ge.group_id == g.id and ge.satisfied
            }
        elif concept.conflicting_evidence:
            conflict_score, _, _, critical_conflict = self._evaluate_evidence_group(
                concept.conflicting_evidence,
                pattern_evaluations,
                node_states,
                context_facts,
            )

        # Context score
        context_score = self._evaluate_context(list(context_facts.values()))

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
            concept,
            activation,
            required_ratio,
            critical_missing_reqs,
            critical_conflict,
            len(required_group_evals) if required_group_evals else 0,
        )

        # Build explanation
        explanation = self._build_explanation_groups(
            concept, status, activation, required_ratio, required_group_evals
        )

        # Confidence: completeness of evidence
        # High confidence: all groups satisfied + good activation
        confidence = self._calculate_confidence_groups(
            required_group_evals, supporting_group_evals if concept.supporting_groups else []
        )

        # Extract source IDs
        all_matched = self._extract_matched_sources(required_group_evals)
        source_patterns = self._extract_source_patterns(all_matched, pattern_evaluations)
        source_features = self._extract_source_features(all_matched, node_states)

        return ConceptEvaluation(
            concept_id=concept.id,
            status=status,
            activation=activation,
            confidence=confidence,
            required_score=required_score,
            supporting_score=supporting_score,
            context_score=context_score,
            conflict_penalty=conflict_penalty,
            required_ratio=required_ratio,
            matched_required_evidence=tuple(all_matched),
            missing_required_evidence=tuple(),  # Tracked in groups now
            matched_supporting_evidence=tuple(),
            matched_conflicting_evidence=tuple(),
            source_pattern_ids=source_patterns,
            source_feature_ids=source_features,
            source_context_ids=tuple(context_facts.keys()),
            blocked_by_critical_missing=tuple(sorted(critical_missing_reqs)),
            blocked_by_critical_conflict=tuple(sorted(critical_conflict)),
            explanation=explanation,
        )

    def _evaluate_legacy(
        self,
        concept: ConceptDefinition,
        pattern_evaluations: Mapping[str, PatternEvaluation],
        node_states: Mapping[str, NodeActivationState],
        context_facts: Mapping[str, ContextFact],
    ) -> ConceptEvaluation:
        """Evaluate concept using legacy flat evidence (backward compatibility)"""

        # Evaluate required evidence
        required_score, matched_required, missing_required, critical_missing = (
            self._evaluate_evidence_group(
                concept.required_evidence,
                pattern_evaluations,
                node_states,
                context_facts,
            )
        )

        # Evaluate supporting evidence
        supporting_score, matched_supporting, _, _ = self._evaluate_evidence_group(
            concept.supporting_evidence,
            pattern_evaluations,
            node_states,
            context_facts,
        )

        # Evaluate conflicting evidence
        conflict_score, matched_conflicting, _, critical_conflict = (
            self._evaluate_evidence_group(
                concept.conflicting_evidence,
                pattern_evaluations,
                node_states,
                context_facts,
            )
        )

        # Context score
        context_score = self._evaluate_context(list(context_facts.values()))

        # Calculate required ratio
        if concept.required_evidence:
            total_required_weight = sum(e.weight for e in concept.required_evidence)
            required_weight_sum = sum(
                e.weight
                for e in concept.required_evidence
                if e.source_id in matched_required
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
            concept,
            activation,
            required_ratio,
            critical_missing,
            critical_conflict,
            len(concept.required_evidence) if concept.required_evidence else 0,
        )

        # Build explanation
        explanation = self._build_explanation(
            concept,
            status,
            activation,
            required_ratio,
            matched_required,
            missing_required,
            matched_supporting,
            matched_conflicting,
        )

        # Confidence
        total_evidence = (
            len(concept.required_evidence)
            + len(concept.supporting_evidence)
            + len(concept.conflicting_evidence)
        )
        matched_evidence = (
            len(matched_required) + len(matched_supporting) + len(matched_conflicting)
        )
        confidence = matched_evidence / total_evidence if total_evidence > 0 else 0

        # Extract source IDs
        source_patterns = self._extract_source_patterns(matched_required, pattern_evaluations)
        source_features = self._extract_source_features(matched_required, node_states)

        return ConceptEvaluation(
            concept_id=concept.id,
            status=status,
            activation=activation,
            confidence=confidence,
            required_score=required_score,
            supporting_score=supporting_score,
            context_score=context_score,
            conflict_penalty=conflict_penalty,
            required_ratio=required_ratio,
            matched_required_evidence=tuple(sorted(matched_required)),
            missing_required_evidence=tuple(sorted(missing_required)),
            matched_supporting_evidence=tuple(sorted(matched_supporting)),
            matched_conflicting_evidence=tuple(sorted(matched_conflicting)),
            source_pattern_ids=source_patterns,
            source_feature_ids=source_features,
            source_context_ids=tuple(context_facts.keys()),
            blocked_by_critical_missing=tuple(sorted(critical_missing)),
            blocked_by_critical_conflict=tuple(sorted(critical_conflict)),
            explanation=explanation,
        )

    def _evaluate_evidence_group(
        self,
        evidence_reqs: Tuple[ConceptEvidenceRequirement, ...],
        pattern_evaluations: Mapping[str, PatternEvaluation],
        node_states: Mapping[str, NodeActivationState],
        context_facts: Mapping[str, ContextFact],
    ) -> Tuple[float, Set[str], Set[str], Set[str]]:
        """
        Evaluate a flat group of evidence requirements (legacy).

        Returns: (score, matched_set, missing_set, critical_missing_set)
        """
        matched = set()
        missing = set()
        critical_missing = set()

        total_weight = 0
        matched_weight = 0

        for evidence_req in evidence_reqs:
            total_weight += evidence_req.weight
            activation = self._get_evidence_activation(
                evidence_req,
                pattern_evaluations,
                node_states,
                context_facts,
            )

            if activation is None:
                missing.add(evidence_req.source_id)
                if evidence_req.critical:
                    critical_missing.add(evidence_req.source_id)
                continue

            if not self._check_polarity_match(evidence_req, activation):
                missing.add(evidence_req.source_id)
                if evidence_req.critical:
                    critical_missing.add(evidence_req.source_id)
                continue

            if activation < evidence_req.minimum_activation:
                missing.add(evidence_req.source_id)
                if evidence_req.critical:
                    critical_missing.add(evidence_req.source_id)
                continue

            matched.add(evidence_req.source_id)
            matched_weight += evidence_req.weight

        score = matched_weight / total_weight if total_weight > 0 else 0

        return score, matched, missing, critical_missing

    def _get_evidence_activation(
        self,
        evidence_req: ConceptEvidenceRequirement,
        pattern_evaluations: Mapping[str, PatternEvaluation],
        node_states: Mapping[str, NodeActivationState],
        context_facts: Mapping[str, ContextFact],
    ) -> Optional[float]:
        """Get activation of evidence from source"""
        if evidence_req.source_type == "PATTERN":
            eval = pattern_evaluations.get(evidence_req.source_id)
            if not eval:
                return None

            status_value = eval.status.value
            multiplier = self.config.pattern_status_multipliers.get(status_value, 0.0)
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

    def _evaluate_context(self, context_facts: Sequence[ContextFact]) -> float:
        """Evaluate context contribution"""
        if not context_facts:
            return 1.0

        total_confidence = sum(f.confidence for f in context_facts)
        return min(1.0, total_confidence / len(context_facts)) if context_facts else 1.0

    def _determine_status(
        self,
        concept: ConceptDefinition,
        activation: float,
        required_ratio: float,
        critical_missing: Set[str],
        critical_conflict: Set[str],
        total_required_items: int,
    ) -> ConceptStatus:
        """Determine concept status from evaluation"""

        # Activation thresholds first
        if activation >= concept.minimum_active_score:
            status = ConceptStatus.ACTIVE
        elif activation >= concept.minimum_probable_score:
            status = ConceptStatus.PROBABLE
        elif activation > 0:
            status = ConceptStatus.PARTIAL
        else:
            status = ConceptStatus.INACTIVE

        # Critical blocks override if applicable
        if status != ConceptStatus.INACTIVE:
            if critical_conflict:
                return ConceptStatus.CONFLICTED
            if critical_missing and required_ratio < concept.minimum_required_ratio:
                return ConceptStatus.INSUFFICIENT_DATA

        return status

    def _build_explanation(
        self,
        concept: ConceptDefinition,
        status: ConceptStatus,
        activation: float,
        required_ratio: float,
        matched_required: Set[str],
        missing_required: Set[str],
        matched_supporting: Set[str],
        matched_conflicting: Set[str],
    ) -> str:
        """Build human-readable explanation"""
        parts = [
            f"Concept: {concept.label}",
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

    def _build_explanation_groups(
        self,
        concept: ConceptDefinition,
        status: ConceptStatus,
        activation: float,
        required_ratio: float,
        group_evals: List[ConceptEvidenceGroupEvaluation],
    ) -> str:
        """Build explanation for group-based evaluation"""
        parts = [
            f"Concept: {concept.label}",
            f"Status: {status.value}",
            f"Activation: {activation:.2f}",
            f"Required ratio: {required_ratio:.2f}",
        ]

        if group_evals:
            satisfied = sum(1 for g in group_evals if g.satisfied)
            parts.append(f"Required groups: {satisfied}/{len(group_evals)} satisfied")

        return " | ".join(parts)

    def _calculate_confidence_groups(
        self,
        required_group_evals: List[ConceptEvidenceGroupEvaluation],
        supporting_group_evals: List[ConceptEvidenceGroupEvaluation],
    ) -> float:
        """Calculate confidence for group-based evaluation"""
        if not required_group_evals and not supporting_group_evals:
            return 0.0

        total_groups = len(required_group_evals) + len(supporting_group_evals)
        satisfied_groups = sum(
            1 for g in required_group_evals if g.satisfied
        ) + sum(1 for g in supporting_group_evals if g.satisfied)

        return satisfied_groups / total_groups if total_groups > 0 else 0.0

    def _extract_matched_sources(
        self, group_evals: List[ConceptEvidenceGroupEvaluation]
    ) -> Set[str]:
        """Extract all matched evidence IDs from group evaluations"""
        matched = set()
        for group_eval in group_evals:
            matched.update(group_eval.matched_evidence_ids)
        return matched

    def _status_priority(self, status: ConceptStatus) -> int:
        """Priority for sorting (higher = more important)"""
        priorities = {
            ConceptStatus.ACTIVE: 5,
            ConceptStatus.PROBABLE: 4,
            ConceptStatus.PARTIAL: 3,
            ConceptStatus.CONFLICTED: 2,
            ConceptStatus.INSUFFICIENT_DATA: 1,
            ConceptStatus.INACTIVE: 0,
        }
        return priorities.get(status, 0)

    def _extract_source_patterns(
        self,
        matched_evidence: Set[str],
        pattern_evaluations: Mapping[str, PatternEvaluation],
    ) -> Tuple[str, ...]:
        """Extract pattern IDs from matched evidence"""
        patterns = set()
        for pattern_id in pattern_evaluations.keys():
            if pattern_id in matched_evidence:
                patterns.add(pattern_id)
        return tuple(sorted(patterns))

    def _extract_source_features(
        self,
        matched_evidence: Set[str],
        node_states: Mapping[str, NodeActivationState],
    ) -> Tuple[str, ...]:
        """Extract feature IDs from matched evidence"""
        features = set()
        for feature_id in node_states.keys():
            if feature_id in matched_evidence:
                features.add(feature_id)
        return tuple(sorted(features))

    def get_stats(self) -> Dict:
        """Get statistics"""
        return {
            "total_concepts": len(self.concepts),
            "evaluation_count": self.evaluation_count,
            "last_evaluation_size": len(self.last_evaluation) if self.last_evaluation else 0,
        }

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "concepts_count": len(self.concepts),
            "stats": self.get_stats(),
        }
