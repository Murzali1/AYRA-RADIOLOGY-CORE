"""
Phase 3B: Concept Effect Preview

Previews the effects of answering a concept-derived check without mutation.
Shows expected concept status changes for YES/NO/UNCERTAIN answers.
Observe-only: generates CheckEffectPreview without modifying state.

Uses standard CheckEffectPreview schema with concept metadata in metadata field.
"""

from typing import Mapping, Sequence, Dict, Tuple, Optional
from src.core.cognitive_layer import (
    ConceptEvaluation,
    ConceptDefinition,
    CheckEffectPreview,
    ExpectedCheckEffect,
    CognitiveCheck,
    EvidenceGroupMode,
)
from src.core.cognitive_layer.concept_check_utils import (
    get_affected_concept_ids,
    get_source_group_ids,
    get_group_mode,
    is_concept_check,
)


class ConceptEffectPreviewer:
    """Preview effects of concept check answers"""

    def preview_concept_check_effect(
        self,
        *,
        check_id: str,
        answer: str,
        confidence: float,
        concept_evaluations: Mapping[str, ConceptEvaluation],
        concept_definitions: Mapping[str, ConceptDefinition],
        check: CognitiveCheck,
    ) -> CheckEffectPreview:
        """Preview what happens if check is answered with given answer"""

        if not is_concept_check(check):
            return CheckEffectPreview(
                check_id=check_id,
                answer=answer,
                answer_confidence=confidence,
            )

        # Extract concept IDs from check metadata
        affected_concept_ids = get_affected_concept_ids(check)
        if not affected_concept_ids:
            return CheckEffectPreview(
                check_id=check_id,
                answer=answer,
                answer_confidence=confidence,
            )

        expected_effects = []
        would_resolve = []
        would_leave_unresolved = []

        for concept_id in affected_concept_ids:
            definition = concept_definitions.get(concept_id)
            evaluation = concept_evaluations.get(concept_id)

            if not definition or not evaluation:
                continue

            # Determine expected effect based on answer
            if answer.upper() == "YES":
                effect = self._preview_yes_answer(
                    concept_id, check, definition, evaluation
                )
            elif answer.upper() == "NO":
                effect = self._preview_no_answer(
                    concept_id, check, definition, evaluation
                )
            else:  # UNCERTAIN
                effect = ExpectedCheckEffect(
                    hypothesis_id=f"concept:{concept_id}",
                    direction="NO_CHANGE",
                    strength=0.0,
                    reason="UNCERTAIN answer provides no new information",
                    metadata={"target_type": "concept"},
                )

            if effect:
                expected_effects.append(effect)

            # Track resolution status
            if effect.direction == "SUPPORT":
                would_resolve.append(concept_id)
            elif effect.direction != "NO_CHANGE":
                would_leave_unresolved.append(concept_id)

        # Determine if re-evaluation needed
        would_trigger_re_eval = any(e.direction != "NO_CHANGE" for e in expected_effects)

        # Build explanation
        explanation = self._build_preview_explanation(
            check, answer, expected_effects, confidence
        )

        return CheckEffectPreview(
            check_id=check_id,
            answer=answer,
            answer_confidence=confidence,
            affected_hypothesis_ids=(),  # Empty; concepts in metadata
            expected_effects=tuple(expected_effects),
            would_resolve_contradiction_ids=(),  # Would be contradiction IDs
            would_leave_unresolved_ids=tuple(would_leave_unresolved),
            would_create_new_checks=would_trigger_re_eval,
            explanation=explanation,
            metadata={
                "reasoning_level": "concept",
                "affected_concept_ids": affected_concept_ids,
                "preview_timestamp": "runtime",
                "mutation_state": "observe_only",
            },
        )

    def _preview_yes_answer(
        self,
        concept_id: str,
        check: CognitiveCheck,
        definition: ConceptDefinition,
        evaluation: ConceptEvaluation,
    ) -> Optional[ExpectedCheckEffect]:
        """Preview effect of YES answer"""

        # Check if evidence from this check was missing
        source_evidence = check.required_evidence_ids or ()
        if not source_evidence or source_evidence[0] not in evaluation.missing_required_evidence:
            # Evidence already known
            return ExpectedCheckEffect(
                hypothesis_id=f"concept:{concept_id}",
                direction="NO_CHANGE",
                strength=0.0,
                reason="Evidence already known",
                metadata={"target_type": "concept"},
            )

        # Find which group this evidence belongs to
        for group in definition.required_groups:
            if source_evidence[0] in (req.source_id for req in group.evidence):
                # Preview satisfying the group
                if group.mode == EvidenceGroupMode.ANY:
                    # ANY: one satisfied = group satisfied
                    return ExpectedCheckEffect(
                        hypothesis_id=f"concept:{concept_id}",
                        direction="SUPPORT",
                        strength=0.6 * evaluation.confidence,
                        reason=f"YES confirms {source_evidence[0]}, satisfies ANY group",
                        metadata={"target_type": "concept", "group_satisfied": True},
                    )
                elif group.mode == EvidenceGroupMode.ALL:
                    # ALL: this evidence is required
                    remaining_missing = [
                        req.source_id
                        for req in group.evidence
                        if req.source_id not in evaluation.matched_required_evidence
                        and req.source_id != source_evidence[0]
                    ]
                    if remaining_missing:
                        return ExpectedCheckEffect(
                            hypothesis_id=f"concept:{concept_id}",
                            direction="SUPPORT",
                            strength=0.3,
                            reason=f"YES confirms {source_evidence[0]}, but {len(remaining_missing)} more required",
                            metadata={"target_type": "concept", "remaining_required": remaining_missing},
                        )
                    else:
                        return ExpectedCheckEffect(
                            hypothesis_id=f"concept:{concept_id}",
                            direction="SUPPORT",
                            strength=0.8,
                            reason=f"YES confirms final required evidence for ALL group",
                            metadata={"target_type": "concept", "group_satisfied": True},
                        )

        # Default: evidence supports concept
        return ExpectedCheckEffect(
            hypothesis_id=f"concept:{concept_id}",
            direction="SUPPORT",
            strength=0.5,
            reason=f"YES confirms required evidence {source_evidence[0] if source_evidence else 'unknown'}",
            metadata={"target_type": "concept"},
        )

    def _preview_no_answer(
        self,
        concept_id: str,
        check: CognitiveCheck,
        definition: ConceptDefinition,
        evaluation: ConceptEvaluation,
    ) -> Optional[ExpectedCheckEffect]:
        """Preview effect of NO answer"""

        # Find which group this evidence belongs to
        source_evidence = check.required_evidence_ids or ()
        if not source_evidence:
            return ExpectedCheckEffect(
                hypothesis_id=f"concept:{concept_id}",
                direction="NO_CHANGE",
                strength=0.0,
                reason="No evidence specified",
                metadata={"target_type": "concept"},
            )

        for group in definition.required_groups:
            if source_evidence[0] in (req.source_id for req in group.evidence):
                # Preview rejecting the evidence
                if group.mode == EvidenceGroupMode.ANY:
                    # ANY: rejecting one doesn't close group if others UNKNOWN
                    other_options = [
                        req.source_id
                        for req in group.evidence
                        if req.source_id != source_evidence[0]
                        and req.source_id not in evaluation.matched_required_evidence
                    ]
                    if other_options:
                        return ExpectedCheckEffect(
                            hypothesis_id=f"concept:{concept_id}",
                            direction="NO_CHANGE",
                            strength=0.0,
                            reason=f"NO eliminates one option, but {len(other_options)} alternatives remain UNKNOWN",
                            metadata={"target_type": "concept", "unresolved_alternatives": other_options},
                        )
                    else:
                        return ExpectedCheckEffect(
                            hypothesis_id=f"concept:{concept_id}",
                            direction="INHIBIT",
                            strength=0.7,
                            reason=f"NO eliminates final ANY alternative, blocks concept",
                            metadata={"target_type": "concept"},
                        )

                elif group.mode == EvidenceGroupMode.ALL:
                    # ALL: rejecting one required element blocks concept
                    return ExpectedCheckEffect(
                        hypothesis_id=f"concept:{concept_id}",
                        direction="INHIBIT",
                        strength=1.0,
                        reason=f"NO rejects required evidence {source_evidence[0]}, blocks ALL group",
                        metadata={"target_type": "concept", "group_blocked": True},
                    )

        # Default: evidence is rejected
        return ExpectedCheckEffect(
            hypothesis_id=f"concept:{concept_id}",
            direction="INHIBIT",
            strength=0.4,
            reason=f"NO rejects evidence {source_evidence[0]}",
            metadata={"target_type": "concept"},
        )

    def _build_preview_explanation(
        self,
        check: CognitiveCheck,
        answer: str,
        effects: Sequence[ExpectedCheckEffect],
        confidence: float,
    ) -> str:
        """Build human-readable explanation of preview"""

        if not effects:
            return "No concept changes expected."

        lines = [
            f"If '{answer}' with {int(confidence * 100)}% confidence:"
        ]

        for effect in effects:
            # Extract concept ID from hypothesis_id
            concept_id = effect.hypothesis_id.replace("concept:", "")

            if effect.direction == "SUPPORT":
                lines.append(f"  ✓ {concept_id}: likely to activate/advance")
            elif effect.direction == "INHIBIT":
                lines.append(f"  ✗ {concept_id}: likely to be blocked/inhibited")
            elif effect.direction == "PARTIAL_SUPPORT":
                lines.append(f"  ◐ {concept_id}: partially supported, more evidence needed")
            else:
                lines.append(f"  — {concept_id}: no change")

            if effect.reason:
                lines.append(f"      ({effect.reason})")

        return "\n".join(lines)
