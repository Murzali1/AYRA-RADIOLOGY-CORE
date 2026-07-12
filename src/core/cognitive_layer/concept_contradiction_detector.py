"""
Phase 3B: Concept Contradiction Detector

Detects logical contradictions within and between concept evaluations.
Observe-only: generates temporary DetectedContradiction records without mutating GraphState.
"""

from dataclasses import dataclass, field
from typing import Mapping, Sequence, Dict, Tuple
from src.core.cognitive_layer import (
    ConceptEvaluation,
    ConceptDefinition,
    ConceptStatus,
    DetectedContradiction,
    ContradictionType,
    ContradictionSeverity,
    NodeActivationState,
    PatternEvaluation,
    PatternStatus,
    ContextFact,
    EvidencePolarity,
)


@dataclass
class ConceptContradictionDetectorConfig:
    """Configuration for concept contradiction detection"""
    critical_group_threshold: float = 0.5
    conflicting_activation_threshold: float = 0.35
    mutually_exclusive_threshold: float = 0.3
    temporal_recency_hours: int = 24
    enable_mutual_exclusion_check: bool = True


class ConceptContradictionDetector:
    """Detect contradictions within and between concept evaluations"""

    def __init__(self, config: ConceptContradictionDetectorConfig = None):
        self.config = config or ConceptContradictionDetectorConfig()

    def detect_concept_contradictions(
        self,
        *,
        concept_evaluations: Mapping[str, ConceptEvaluation],
        concept_definitions: Mapping[str, ConceptDefinition],
        node_states: Mapping[str, NodeActivationState],
        pattern_evaluations: Mapping[str, PatternEvaluation],
        context_facts: Sequence[ContextFact],
        iteration: int,
    ) -> Tuple[DetectedContradiction, ...]:
        """Detect all concept-level contradictions"""
        contradictions = []

        # 1. Within-concept contradictions
        for concept_id, evaluation in concept_evaluations.items():
            definition = concept_definitions.get(concept_id)
            if not definition:
                continue

            # Missing critical required evidence
            contradictions.extend(
                self._detect_missing_critical_evidence(
                    definition, evaluation, iteration
                )
            )

            # Active conflicting groups
            contradictions.extend(
                self._detect_active_conflicting_groups(
                    definition, evaluation, iteration
                )
            )

            # Polarity conflicts
            contradictions.extend(
                self._detect_polarity_conflicts(
                    definition, evaluation, pattern_evaluations, iteration
                )
            )

        # 2. Between-concept contradictions
        if self.config.enable_mutual_exclusion_check:
            contradictions.extend(
                self._detect_mutually_exclusive_concepts(
                    concept_evaluations, concept_definitions, iteration
                )
            )

        # 3. Temporal conflicts
        contradictions.extend(
            self._detect_temporal_conflicts(
                concept_evaluations, context_facts, iteration
            )
        )

        return tuple(contradictions)

    def _detect_missing_critical_evidence(
        self,
        definition: ConceptDefinition,
        evaluation: ConceptEvaluation,
        iteration: int,
    ) -> Sequence[DetectedContradiction]:
        """Detect when critical required evidence is missing"""
        contradictions = []

        # Only report if concept is being considered (not fully inactive)
        if evaluation.status == ConceptStatus.INACTIVE:
            return []

        # Check required groups
        for group in definition.required_groups:
            if group.critical and not self._is_group_satisfied(evaluation, group.id):
                if evaluation.status in (
                    ConceptStatus.INSUFFICIENT_DATA,
                    ConceptStatus.PARTIAL,
                ):
                    contradictions.append(
                        DetectedContradiction(
                            id=f"missing_critical_{definition.id}_{group.id}_{iteration}",
                            contradiction_type=ContradictionType.MISSING_CRITICAL_CONCEPT_EVIDENCE,
                            severity=ContradictionSeverity.HIGH,
                            left_entity_id=definition.id,
                            right_entity_id=group.id,
                            confidence=evaluation.confidence,
                            reason=f"Critical evidence group '{group.id}' not satisfied for {definition.id}",
                            affected_hypothesis_ids=(definition.id,),
                            evidence_ids=evaluation.missing_required_evidence,
                            iteration=iteration,
                            blocks_stable_output=True,
                            first_seen_iteration=iteration,
                            last_seen_iteration=iteration,
                        )
                    )

        return contradictions

    def _detect_active_conflicting_groups(
        self,
        definition: ConceptDefinition,
        evaluation: ConceptEvaluation,
        iteration: int,
    ) -> Sequence[DetectedContradiction]:
        """Detect when conflicting groups are satisfied"""
        contradictions = []

        if not definition.conflicting_evidence:
            return []

        # Extract conflicting group requirements
        # For now, check if matched_conflicting_evidence exceeds threshold
        if (
            len(evaluation.matched_conflicting_evidence)
            > len(evaluation.matched_conflicting_evidence) * 0.3
        ):
            contradictions.append(
                DetectedContradiction(
                    id=f"conflicting_group_{definition.id}_{iteration}",
                    contradiction_type=ContradictionType.CONCEPT_CONFLICTING_GROUP_ACTIVE,
                    severity=ContradictionSeverity.MEDIUM,
                    left_entity_id=definition.id,
                    right_entity_id=None,
                    confidence=0.8,
                    reason=f"Conflicting evidence satisfied for {definition.id}",
                    affected_hypothesis_ids=(definition.id,),
                    evidence_ids=evaluation.matched_conflicting_evidence,
                    iteration=iteration,
                    first_seen_iteration=iteration,
                    last_seen_iteration=iteration,
                )
            )

        return contradictions

    def _detect_polarity_conflicts(
        self,
        definition: ConceptDefinition,
        evaluation: ConceptEvaluation,
        pattern_evaluations: Mapping[str, PatternEvaluation],
        iteration: int,
    ) -> Sequence[DetectedContradiction]:
        """Detect polarity conflicts (PRESENT/ABSENT expectations)"""
        contradictions = []

        for req in definition.required_evidence:
            if req.polarity == EvidencePolarity.ABSENT:
                pattern_eval = pattern_evaluations.get(req.source_id)
                if pattern_eval and pattern_eval.activation > 0.1:
                    contradictions.append(
                        DetectedContradiction(
                            id=f"polarity_conflict_{definition.id}_{req.source_id}_{iteration}",
                            contradiction_type=ContradictionType.CONCEPT_POLARITY_CONFLICT,
                            severity=ContradictionSeverity.MEDIUM,
                            left_entity_id=definition.id,
                            right_entity_id=req.source_id,
                            left_activation=evaluation.activation,
                            right_activation=pattern_eval.activation,
                            confidence=0.9,
                            reason=f"Evidence '{req.source_id}' should be ABSENT but is PRESENT",
                            affected_hypothesis_ids=(definition.id,),
                            evidence_ids=(req.source_id,),
                            iteration=iteration,
                            first_seen_iteration=iteration,
                            last_seen_iteration=iteration,
                        )
                    )

        return contradictions

    def _detect_mutually_exclusive_concepts(
        self,
        concept_evaluations: Mapping[str, ConceptEvaluation],
        concept_definitions: Mapping[str, ConceptDefinition],
        iteration: int,
    ) -> Sequence[DetectedContradiction]:
        """Detect when mutually exclusive concepts are both active"""
        contradictions = []

        # Define mutual exclusion pairs (hardcoded for now; can be moved to config)
        mutually_exclusive_pairs = [
            ("hematogenous_dissemination", "perilymphatic_dissemination"),
            ("fibrosing_interstitial_process", "organizing_inflammatory_process"),
            ("acute_diffuse_lung_injury", "chronic_emphysematous_process"),
        ]

        for concept_a, concept_b in mutually_exclusive_pairs:
            eval_a = concept_evaluations.get(concept_a)
            eval_b = concept_evaluations.get(concept_b)

            if not eval_a or not eval_b:
                continue

            # Both concepts active/probable at significant levels
            if (
                eval_a.activation > self.config.mutually_exclusive_threshold
                and eval_b.activation > self.config.mutually_exclusive_threshold
            ):
                contradictions.append(
                    DetectedContradiction(
                        id=f"concept_mutual_exclusion_{concept_a}_{concept_b}_{iteration}",
                        contradiction_type=ContradictionType.CONCEPT_MUTUAL_EXCLUSION,
                        severity=ContradictionSeverity.MEDIUM,
                        left_entity_id=concept_a,
                        right_entity_id=concept_b,
                        left_activation=eval_a.activation,
                        right_activation=eval_b.activation,
                        confidence=0.8,
                        reason=f"Mutually exclusive concepts '{concept_a}' and '{concept_b}' both active",
                        affected_hypothesis_ids=(concept_a, concept_b),
                        iteration=iteration,
                        blocks_stable_output=False,
                        first_seen_iteration=iteration,
                        last_seen_iteration=iteration,
                    )
                )

        return contradictions

    def _detect_temporal_conflicts(
        self,
        concept_evaluations: Mapping[str, ConceptEvaluation],
        context_facts: Sequence[ContextFact],
        iteration: int,
    ) -> Sequence[DetectedContradiction]:
        """Detect temporal conflicts between concepts and context"""
        contradictions = []

        # Example: ACUTE_DIFFUSE requires acute temporal context
        acute_concept = "acute_diffuse_lung_injury"
        eval_acute = concept_evaluations.get(acute_concept)

        if eval_acute and eval_acute.activation > 0.3:
            # Check for chronic context facts
            chronic_context = [
                f for f in context_facts
                if "chronic" in str(f).lower() or "stable" in str(f).lower()
            ]

            if chronic_context:
                contradictions.append(
                    DetectedContradiction(
                        id=f"temporal_conflict_{acute_concept}_{iteration}",
                        contradiction_type=ContradictionType.CONCEPT_TEMPORAL_CONFLICT,
                        severity=ContradictionSeverity.MEDIUM,
                        left_entity_id=acute_concept,
                        right_entity_id="chronic_context",
                        left_activation=eval_acute.activation,
                        confidence=0.7,
                        reason=f"Acute concept '{acute_concept}' conflicts with chronic context",
                        affected_hypothesis_ids=(acute_concept,),
                        context_ids=tuple(str(f) for f in chronic_context),
                        iteration=iteration,
                        first_seen_iteration=iteration,
                        last_seen_iteration=iteration,
                    )
                )

        return contradictions

    def _is_group_satisfied(
        self, evaluation: ConceptEvaluation, group_id: str
    ) -> bool:
        """Check if a required group is satisfied (heuristic)"""
        # For now: group satisfied if required_ratio > 0.8
        # In full implementation: check actual group evaluation results
        return evaluation.required_ratio > 0.5
