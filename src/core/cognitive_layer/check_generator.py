"""
Check Generator for resolving diagnostic uncertainty (Phase 2C)

Transforms contradictions and missing evidence into structured checks.
Implements full lifecycle, deduplication, discriminating checks, and preview.
"""

from typing import Dict, List, Mapping, Optional, Sequence, Tuple, Set
import uuid
from datetime import datetime
from dataclasses import replace

from .types import (
    CheckGeneratorConfig,
    CognitiveCheck,
    CheckGenerationReport,
    CheckType,
    CheckStatus,
    CheckSource,
    CheckOption,
    ContradictionType,
    ContradictionSeverity,
    DetectedContradiction,
    KnowledgeNode,
    NodeActivationState,
    NodeType,
    ContextFact,
    EvidenceScope,
    ExpectedCheckEffect,
    CheckEffectPreview,
)


class LifecycleError(Exception):
    """Raised when invalid check status transition attempted"""
    pass


class CheckGenerator:
    """
    Generates structured checks to resolve diagnostic uncertainty.

    Features:
    - Multiple check types for different contradiction scenarios
    - Deduplication with contradiction/hypothesis merging
    - Discriminating checks for competing hypotheses
    - Effect preview (observe-only, no mutation)
    - Full lifecycle with validation
    - ActivationHistory integration
    """

    VALID_TRANSITIONS = {
        CheckStatus.PROPOSED: [CheckStatus.PENDING, CheckStatus.SKIPPED],
        CheckStatus.PENDING: [
            CheckStatus.ANSWERED,
            CheckStatus.UNRESOLVED,
            CheckStatus.INVALIDATED,
        ],
        CheckStatus.ANSWERED: [CheckStatus.RESOLVED, CheckStatus.UNRESOLVED],
        CheckStatus.RESOLVED: [],
        CheckStatus.UNRESOLVED: [],
        CheckStatus.SKIPPED: [],
        CheckStatus.INVALIDATED: [],
    }

    def __init__(self, config: Optional[CheckGeneratorConfig] = None):
        """Initialize check generator"""
        self.config = config or CheckGeneratorConfig()
        self.checks: Dict[str, CognitiveCheck] = {}
        self.check_index: List[CognitiveCheck] = []
        self.created_at = datetime.now()
        self.lifecycle_history: Dict[str, List[Tuple[CheckStatus, int]]] = {}

    def generate_discriminating_checks(
        self,
        competing_hypotheses: Sequence[str],
        nodes: Mapping[str, KnowledgeNode],
        node_states: Mapping[str, NodeActivationState],
        iteration: int,
    ) -> List[CognitiveCheck]:
        """
        Generate discriminating checks for competing hypotheses.

        Finds evidence that would differentiate between competing diagnoses.
        """
        if len(competing_hypotheses) < 2:
            return []

        checks = []

        # Collect required/forbidden evidence for each hypothesis
        hyp_evidence: Dict[str, Dict[str, Set[str]]] = {}
        for hyp_id in competing_hypotheses:
            hyp_node = nodes.get(hyp_id)
            if not hyp_node:
                continue

            hyp_evidence[hyp_id] = {
                "required": set(hyp_node.required_evidence or []),
                "forbidden": set(hyp_node.forbidden_evidence or []),
            }

        # Find discriminating evidence
        for hyp_a in competing_hypotheses:
            if hyp_a not in hyp_evidence:
                continue

            for hyp_b in competing_hypotheses:
                if hyp_b <= hyp_a or hyp_b not in hyp_evidence:
                    continue

                # Find evidence that supports one but not the other
                a_required = hyp_evidence[hyp_a]["required"]
                b_required = hyp_evidence[hyp_b]["required"]
                a_forbidden = hyp_evidence[hyp_a]["forbidden"]
                b_forbidden = hyp_evidence[hyp_b]["forbidden"]

                # Evidence supporting A but not B (or vice versa)
                discriminating_for_a = (a_required - b_required) | (b_forbidden - a_forbidden)
                discriminating_for_b = (b_required - a_required) | (a_forbidden - b_forbidden)

                discriminating = discriminating_for_a | discriminating_for_b
                if not discriminating:
                    continue

                # Create discriminating check
                node_a = nodes.get(hyp_a)
                node_b = nodes.get(hyp_b)
                if not node_a or not node_b:
                    continue

                # Pick top discriminating feature
                best_feature = None
                for feat_id in discriminating:
                    feat_node = nodes.get(feat_id)
                    if feat_node:
                        best_feature = feat_id
                        break

                if not best_feature:
                    continue

                feat_node = nodes[best_feature]

                check = CognitiveCheck(
                    id=str(uuid.uuid4()),
                    check_type=CheckType.DISCRIMINATE_HYPOTHESES,
                    status=CheckStatus.PROPOSED,
                    title=f"Discriminate: {node_a.label} vs {node_b.label}",
                    question=f"Is {feat_node.label} present? This helps distinguish between {node_a.label} and {node_b.label}.",
                    reason=f"This finding distinguishes {node_a.label} from {node_b.label}",
                    priority=self._calculate_priority(
                        information_gain=0.8,
                        severity=ContradictionSeverity.HIGH,
                        would_block=False,
                        num_affected=2,
                    ),
                    severity=ContradictionSeverity.HIGH,
                    affected_hypothesis_ids=(hyp_a, hyp_b),
                    target_node_id=best_feature,
                    answer_options=(
                        CheckOption(
                            value="YES",
                            label="Yes, present",
                            effect=f"Supports {node_a.label}",
                            expected_direction="SUPPORT",
                        ),
                        CheckOption(
                            value="NO",
                            label="No, absent",
                            effect=f"Supports {node_b.label}",
                            expected_direction="SUPPORT",
                        ),
                        CheckOption(
                            value="UNCERTAIN",
                            label="Uncertain",
                            effect="Requires further review",
                            expected_direction="NO_CHANGE",
                        ),
                    ),
                    recommended_source=CheckSource.IMAGE,
                    expected_information_gain=0.8,
                    would_block_output=False,
                    created_iteration=iteration,
                )

                checks.append(check)

        return checks

    def generate_all(
        self,
        *,
        contradiction_report: "ContradictionReport",
        nodes: Mapping[str, KnowledgeNode],
        node_states: Mapping[str, NodeActivationState],
        context_facts: Sequence[ContextFact],
        iteration: int,
    ) -> CheckGenerationReport:
        """Generate all checks from contradiction report"""
        from .contradiction_detector import ContradictionReport

        all_checks = []

        # Generate from each contradiction
        for contradiction in contradiction_report.contradictions:
            checks = self.generate_from_contradiction(
                contradiction,
                nodes=nodes,
                node_states=node_states,
                context_facts=context_facts,
                iteration=iteration,
            )
            all_checks.extend(checks)

        # Deduplicate if configured
        if self.config.deduplicate:
            all_checks = self._deduplicate(all_checks)

        # Sort by priority
        all_checks.sort(key=lambda c: (-c.priority, c.check_type.value))

        # Cap at max_checks
        if len(all_checks) > self.config.max_checks:
            all_checks = all_checks[: self.config.max_checks]

        # Store checks
        for check in all_checks:
            self.checks[check.id] = check
            self.check_index.append(check)
            self.lifecycle_history[check.id] = [(check.status, iteration)]

        # Find blocking checks
        blocking = [c.id for c in all_checks if c.would_block_output]

        # Highest priority
        highest_priority_id = all_checks[0].id if all_checks else None

        # Build summary
        summary = self._build_summary(
            all_checks,
            blocking,
            contradiction_report.unresolved_contradiction_ids,
        )

        return CheckGenerationReport(
            checks=tuple(all_checks),
            blocking_checks=tuple(blocking),
            highest_priority_check_id=highest_priority_id,
            unresolved_contradiction_ids=contradiction_report.unresolved_contradiction_ids,
            summary=summary,
        )

    def generate_from_contradiction(
        self,
        contradiction: DetectedContradiction,
        *,
        nodes: Mapping[str, KnowledgeNode],
        node_states: Mapping[str, NodeActivationState],
        context_facts: Sequence[ContextFact],
        iteration: int,
    ) -> List[CognitiveCheck]:
        """Generate checks to resolve a specific contradiction"""
        checks = []

        if contradiction.contradiction_type == ContradictionType.REQUIRED_EVIDENCE_MISSING:
            checks = self._generate_for_missing_evidence(
                contradiction, nodes, node_states, iteration
            )
        elif contradiction.contradiction_type == ContradictionType.FORBIDDEN_EVIDENCE_PRESENT:
            checks = self._generate_for_forbidden_evidence(
                contradiction, nodes, node_states, iteration
            )
        elif contradiction.contradiction_type == ContradictionType.CONTEXT_CONFLICT:
            checks = self._generate_for_context_conflict(
                contradiction, context_facts, iteration
            )
        elif contradiction.contradiction_type == ContradictionType.SCOPE_CONFLICT:
            checks = self._generate_for_scope_conflict(
                contradiction, nodes, context_facts, iteration
            )
        elif contradiction.contradiction_type == ContradictionType.MUTUAL_EXCLUSION:
            checks = self._generate_for_mutual_exclusion(
                contradiction, nodes, node_states, iteration
            )
        else:
            checks = self._generate_generic_check(contradiction, iteration)

        # Add contradiction linkage
        for check in checks:
            check.source_contradiction_ids = (contradiction.id,) + check.source_contradiction_ids

        return checks

    def _generate_for_missing_evidence(
        self,
        contradiction: DetectedContradiction,
        nodes: Mapping[str, KnowledgeNode],
        node_states: Mapping[str, NodeActivationState],
        iteration: int,
    ) -> List[CognitiveCheck]:
        """Generate CONFIRM_PRESENCE check for missing required evidence"""
        left_node = nodes.get(contradiction.left_entity_id)
        if not left_node:
            return []

        missing_evidence_ids = (
            left_node.required_evidence if left_node.required_evidence else []
        )

        checks = []
        for evidence_id in missing_evidence_ids[:1]:
            evidence_node = nodes.get(evidence_id)
            if not evidence_node:
                continue

            check = CognitiveCheck(
                id=str(uuid.uuid4()),
                check_type=CheckType.CONFIRM_PRESENCE,
                status=CheckStatus.PROPOSED,
                title=f"Confirm presence of {evidence_node.label}",
                question=f"Is {evidence_node.label} present?",
                reason=f"{left_node.label} requires {evidence_node.label}",
                priority=self._calculate_priority(
                    information_gain=0.7,
                    severity=contradiction.severity,
                    would_block=True,
                    num_affected=len(contradiction.affected_hypothesis_ids),
                ),
                severity=contradiction.severity,
                affected_hypothesis_ids=contradiction.affected_hypothesis_ids,
                required_evidence_ids=(evidence_id,),
                answer_options=(
                    CheckOption(
                        value="YES",
                        label="Yes",
                        effect=f"Supports {left_node.label}",
                        expected_direction="SUPPORT",
                    ),
                    CheckOption(
                        value="NO",
                        label="No",
                        effect=f"Weakens {left_node.label}",
                        expected_direction="INHIBIT",
                    ),
                    CheckOption(
                        value="UNCERTAIN",
                        label="Uncertain",
                        effect="Inconclusive",
                        expected_direction="NO_CHANGE",
                    ),
                ),
                recommended_source=CheckSource.IMAGE,
                expected_information_gain=0.7,
                would_block_output=True,
                created_iteration=iteration,
            )
            checks.append(check)

        return checks

    def _generate_for_forbidden_evidence(
        self,
        contradiction: DetectedContradiction,
        nodes: Mapping[str, KnowledgeNode],
        node_states: Mapping[str, NodeActivationState],
        iteration: int,
    ) -> List[CognitiveCheck]:
        """Generate VERIFY_INPUT check for forbidden evidence"""
        right_node = nodes.get(contradiction.right_entity_id)
        if not right_node:
            return []

        check = CognitiveCheck(
            id=str(uuid.uuid4()),
            check_type=CheckType.VERIFY_INPUT,
            status=CheckStatus.PROPOSED,
            title=f"Verify {right_node.label}",
            question=f"Is {right_node.label} really present?",
            reason="This finding is incompatible with the active hypothesis",
            priority=self._calculate_priority(
                information_gain=0.6,
                severity=contradiction.severity,
                would_block=False,
                num_affected=len(contradiction.affected_hypothesis_ids),
            ),
            severity=contradiction.severity,
            affected_hypothesis_ids=contradiction.affected_hypothesis_ids,
            target_node_id=contradiction.right_entity_id,
            answer_options=(
                CheckOption(
                    value="YES",
                    label="Yes",
                    effect="Confirms conflict",
                    expected_direction="NO_CHANGE",
                ),
                CheckOption(
                    value="NO",
                    label="No",
                    effect="Resolves conflict",
                    expected_direction="INHIBIT",
                ),
                CheckOption(
                    value="UNCERTAIN",
                    label="Uncertain",
                    effect="Requires further review",
                    expected_direction="NO_CHANGE",
                ),
            ),
            recommended_source=CheckSource.IMAGE,
            expected_information_gain=0.6,
            would_block_output=False,
            created_iteration=iteration,
        )

        return [check]

    def _generate_for_context_conflict(
        self,
        contradiction: DetectedContradiction,
        context_facts: Sequence[ContextFact],
        iteration: int,
    ) -> List[CognitiveCheck]:
        """Generate metadata/series check for context conflict"""
        check = CognitiveCheck(
            id=str(uuid.uuid4()),
            check_type=CheckType.CHECK_METADATA,
            status=CheckStatus.PROPOSED,
            title="Clarify imaging protocol",
            question="What is the correct imaging phase/protocol for this series?",
            reason=f"Conflicting protocol information for {contradiction.left_entity_id}",
            priority=self._calculate_priority(
                information_gain=0.8,
                severity=contradiction.severity,
                would_block=True,
                num_affected=len(contradiction.affected_hypothesis_ids),
            ),
            severity=contradiction.severity,
            affected_hypothesis_ids=contradiction.affected_hypothesis_ids,
            answer_options=(
                CheckOption(
                    value="NONCONTRAST",
                    label="Noncontrast",
                    effect="Affects interpretation",
                ),
                CheckOption(
                    value="ARTERIAL",
                    label="Arterial",
                    effect="Affects interpretation",
                ),
                CheckOption(
                    value="VENOUS",
                    label="Venous",
                    effect="Affects interpretation",
                ),
                CheckOption(
                    value="DELAYED",
                    label="Delayed",
                    effect="Affects interpretation",
                ),
            ),
            recommended_source=CheckSource.DICOM_METADATA,
            expected_information_gain=0.8,
            would_block_output=True,
            created_iteration=iteration,
        )

        return [check]

    def _generate_for_scope_conflict(
        self,
        contradiction: DetectedContradiction,
        nodes: Mapping[str, KnowledgeNode],
        context_facts: Sequence[ContextFact],
        iteration: int,
    ) -> List[CognitiveCheck]:
        """Generate VERIFY_SCOPE check for LOCAL/BACKGROUND conflict"""
        check = CognitiveCheck(
            id=str(uuid.uuid4()),
            check_type=CheckType.VERIFY_SCOPE,
            status=CheckStatus.PROPOSED,
            title="Clarify evidence scope",
            question="Is the change LOCAL (around lesion) or BACKGROUND (diffuse)?",
            reason="Scope affects whether evidence supports the hypothesis",
            priority=self._calculate_priority(
                information_gain=0.75,
                severity=contradiction.severity,
                would_block=True,
                num_affected=len(contradiction.affected_hypothesis_ids),
            ),
            severity=contradiction.severity,
            affected_hypothesis_ids=contradiction.affected_hypothesis_ids,
            target_scope=EvidenceScope.LOCAL.value,
            answer_options=(
                CheckOption(
                    value="LOCAL",
                    label="Local to lesion",
                    effect="Supports focal diagnosis",
                    expected_direction="SUPPORT",
                ),
                CheckOption(
                    value="BACKGROUND",
                    label="Background/diffuse",
                    effect="Does not support focal diagnosis",
                    expected_direction="INHIBIT",
                ),
                CheckOption(
                    value="UNCERTAIN",
                    label="Uncertain",
                    effect="Requires additional imaging",
                    expected_direction="NO_CHANGE",
                ),
            ),
            recommended_source=CheckSource.IMAGE,
            expected_information_gain=0.75,
            would_block_output=True,
            created_iteration=iteration,
        )

        return [check]

    def _generate_for_mutual_exclusion(
        self,
        contradiction: DetectedContradiction,
        nodes: Mapping[str, KnowledgeNode],
        node_states: Mapping[str, NodeActivationState],
        iteration: int,
    ) -> List[CognitiveCheck]:
        """Generate discriminating check for mutual exclusion"""
        left_node = nodes.get(contradiction.left_entity_id)
        right_node = nodes.get(contradiction.right_entity_id)

        if not left_node or not right_node:
            return []

        check = CognitiveCheck(
            id=str(uuid.uuid4()),
            check_type=CheckType.INSPECT_IMAGE,
            status=CheckStatus.PROPOSED,
            title=f"Discriminate: {left_node.label} vs {right_node.label}",
            question=f"Looking carefully at the image, is this {left_node.label} or {right_node.label}?",
            reason="These findings are mutually exclusive and must be distinguished",
            priority=self._calculate_priority(
                information_gain=0.85,
                severity=contradiction.severity,
                would_block=True,
                num_affected=len(contradiction.affected_hypothesis_ids),
            ),
            severity=contradiction.severity,
            affected_hypothesis_ids=contradiction.affected_hypothesis_ids,
            answer_options=(
                CheckOption(
                    value=contradiction.left_entity_id,
                    label=left_node.label,
                    effect=f"Supports {left_node.label}",
                    expected_direction="SUPPORT",
                ),
                CheckOption(
                    value=contradiction.right_entity_id,
                    label=right_node.label,
                    effect=f"Supports {right_node.label}",
                    expected_direction="SUPPORT",
                ),
                CheckOption(
                    value="UNCERTAIN",
                    label="Uncertain",
                    effect="Requires consultation",
                    expected_direction="NO_CHANGE",
                ),
            ),
            recommended_source=CheckSource.IMAGE,
            expected_information_gain=0.85,
            would_block_output=True,
            created_iteration=iteration,
        )

        return [check]

    def _generate_generic_check(
        self,
        contradiction: DetectedContradiction,
        iteration: int,
    ) -> List[CognitiveCheck]:
        """Generate generic check for unhandled contradiction type"""
        check = CognitiveCheck(
            id=str(uuid.uuid4()),
            check_type=CheckType.ASK_USER,
            status=CheckStatus.PROPOSED,
            title=f"Resolve {contradiction.contradiction_type.value}",
            question=contradiction.reason,
            reason=contradiction.reason,
            priority=self._calculate_priority(
                information_gain=0.5,
                severity=contradiction.severity,
                would_block=contradiction.blocks_stable_output,
                num_affected=len(contradiction.affected_hypothesis_ids),
            ),
            severity=contradiction.severity,
            affected_hypothesis_ids=contradiction.affected_hypothesis_ids,
            recommended_source=CheckSource.USER,
            expected_information_gain=0.5,
            would_block_output=contradiction.blocks_stable_output,
            created_iteration=iteration,
        )

        return [check]

    def _deduplicate(self, checks: List[CognitiveCheck]) -> List[CognitiveCheck]:
        """
        Deduplicate checks by stable key.

        When merging identical checks from different contradictions,
        combine source_contradiction_ids and affected_hypothesis_ids.
        """
        seen: Dict[Tuple, CognitiveCheck] = {}
        result = []

        for check in checks:
            key = (
                check.check_type,
                check.target_node_id or "",
                check.target_scope or "",
                check.target_series_id or "",
            )

            if key in seen:
                existing = seen[key]
                if check.priority > existing.priority:
                    merged = self._merge_checks(existing, check)
                    idx = result.index(existing)
                    result[idx] = merged
                    seen[key] = merged
                else:
                    merged = self._merge_checks(check, existing)
                    idx = result.index(existing)
                    result[idx] = merged
                    seen[key] = merged
            else:
                seen[key] = check
                result.append(check)

        return result

    def _merge_checks(self, check1: CognitiveCheck, check2: CognitiveCheck) -> CognitiveCheck:
        """Merge two identical checks from different contradictions"""
        merged_contradictions = set(check1.source_contradiction_ids or ())
        merged_contradictions.update(check2.source_contradiction_ids or ())

        merged_hypotheses = set(check1.affected_hypothesis_ids or ())
        merged_hypotheses.update(check2.affected_hypothesis_ids or ())

        new_priority = max(check1.priority, check2.priority)

        return CognitiveCheck(
            id=check1.id,
            check_type=check1.check_type,
            status=check1.status,
            title=check1.title,
            question=check1.question,
            reason=check1.reason,
            priority=new_priority,
            severity=check1.severity,
            source_contradiction_ids=tuple(sorted(merged_contradictions)),
            affected_hypothesis_ids=tuple(sorted(merged_hypotheses)),
            required_evidence_ids=check1.required_evidence_ids,
            target_scope=check1.target_scope,
            target_series_id=check1.target_series_id,
            target_node_id=check1.target_node_id,
            answer_options=check1.answer_options,
            recommended_source=check1.recommended_source,
            expected_information_gain=check1.expected_information_gain,
            would_block_output=check1.would_block_output,
            created_iteration=check1.created_iteration,
            answered_iteration=check1.answered_iteration,
            answer=check1.answer,
            answer_confidence=check1.answer_confidence,
            metadata=check1.metadata,
        )

    def _calculate_priority(
        self,
        information_gain: float,
        severity: ContradictionSeverity,
        would_block: bool,
        num_affected: int,
    ) -> float:
        """Calculate priority using weighted sum formula"""
        severity_score = self._severity_to_score(severity)
        output_blocking_score = 1.0 if would_block else 0.5
        affected_hypotheses_score = min(num_affected / 5.0, 1.0)

        priority = (
            self.config.weight_information_gain * information_gain
            + self.config.weight_severity * severity_score
            + self.config.weight_output_blocking * output_blocking_score
            + self.config.weight_affected_hypotheses * affected_hypotheses_score
        )

        return max(self.config.min_priority, min(1.0, priority))

    def _severity_to_score(self, severity: ContradictionSeverity) -> float:
        """Convert severity to normalized score (0–1)"""
        scores = {
            ContradictionSeverity.INFO: 0.1,
            ContradictionSeverity.LOW: 0.3,
            ContradictionSeverity.MEDIUM: 0.6,
            ContradictionSeverity.HIGH: 0.8,
            ContradictionSeverity.CRITICAL: 1.0,
        }
        return scores.get(severity, 0.5)

    def _build_summary(
        self,
        checks: List[CognitiveCheck],
        blocking_checks: Sequence[str],
        unresolved_contradictions: Sequence[str],
    ) -> str:
        """Build human-readable summary"""
        if not checks:
            return "No checks generated"

        summary = f"Generated {len(checks)} check(s)"
        if blocking_checks:
            summary += f" ({len(blocking_checks)} blocking)"
        if unresolved_contradictions:
            summary += f"; {len(unresolved_contradictions)} unresolved contradiction(s)"

        return summary

    def preview_answer(
        self,
        check_id: str,
        answer: str,
        confidence: float,
    ) -> Optional[CheckEffectPreview]:
        """
        Preview what answering a check would do (observe-only, no mutation).

        Returns CheckEffectPreview describing effects without modifying state.
        """
        if check_id not in self.checks:
            return None

        check = self.checks[check_id]

        effects: List[ExpectedCheckEffect] = []
        would_resolve: Set[str] = set()
        would_leave_unresolved: Set[str] = set(check.source_contradiction_ids or ())

        for hyp_id in check.affected_hypothesis_ids:
            for option in check.answer_options:
                if option.value == answer:
                    direction = option.expected_direction or "NO_CHANGE"
                    strength = confidence if direction in ["SUPPORT", "INHIBIT"] else 0.0

                    effect = ExpectedCheckEffect(
                        hypothesis_id=hyp_id,
                        direction=direction,
                        strength=strength,
                        reason=option.effect,
                    )
                    effects.append(effect)

                    if direction != "NO_CHANGE":
                        would_leave_unresolved.discard(hyp_id)

        if answer != "UNCERTAIN":
            would_resolve = set(check.source_contradiction_ids or ())
            would_leave_unresolved.clear()

        explanation = f"Answering '{answer}' to '{check.question}' would "
        if direction == "SUPPORT":
            explanation += "support the diagnosis"
        elif direction == "INHIBIT":
            explanation += "weaken the diagnosis"
        else:
            explanation += "leave the question unresolved"

        return CheckEffectPreview(
            check_id=check_id,
            answer=answer,
            answer_confidence=confidence,
            affected_hypothesis_ids=check.affected_hypothesis_ids,
            expected_effects=tuple(effects),
            would_resolve_contradiction_ids=tuple(sorted(would_resolve)),
            would_leave_unresolved_ids=tuple(sorted(would_leave_unresolved)),
            would_create_new_checks=False,
            explanation=explanation,
        )

    def _validate_transition(self, check_id: str, new_status: CheckStatus) -> bool:
        """Validate that status transition is allowed"""
        if check_id not in self.checks:
            return False

        current = self.checks[check_id].status
        allowed = self.VALID_TRANSITIONS.get(current, [])

        return new_status in allowed

    def _transition_check(
        self, check_id: str, new_status: CheckStatus, iteration: int
    ) -> Optional[CognitiveCheck]:
        """Internal method to transition check status"""
        if check_id not in self.checks:
            return None

        original = self.checks[check_id]

        if not self._validate_transition(check_id, new_status):
            raise LifecycleError(
                f"Cannot transition {original.status.value} → {new_status.value} for check {check_id}"
            )

        transitioned = CognitiveCheck(
            id=original.id,
            check_type=original.check_type,
            status=new_status,
            title=original.title,
            question=original.question,
            reason=original.reason,
            priority=original.priority,
            severity=original.severity,
            source_contradiction_ids=original.source_contradiction_ids,
            affected_hypothesis_ids=original.affected_hypothesis_ids,
            required_evidence_ids=original.required_evidence_ids,
            target_scope=original.target_scope,
            target_series_id=original.target_series_id,
            target_node_id=original.target_node_id,
            answer_options=original.answer_options,
            recommended_source=original.recommended_source,
            expected_information_gain=original.expected_information_gain,
            would_block_output=original.would_block_output,
            created_iteration=original.created_iteration,
            answered_iteration=original.answered_iteration,
            answer=original.answer,
            answer_confidence=original.answer_confidence,
            metadata=original.metadata,
        )

        self.checks[check_id] = transitioned
        if check_id in self.lifecycle_history:
            self.lifecycle_history[check_id].append((new_status, iteration))

        return transitioned

    def answer_check(
        self,
        check_id: str,
        answer: str,
        confidence: float,
        iteration: int,
    ) -> Optional[CognitiveCheck]:
        """
        Record answer to a check.

        UNCERTAIN answers result in UNRESOLVED status.
        Auto-transitions PROPOSED → PENDING → ANSWERED/UNRESOLVED.
        """
        if check_id not in self.checks:
            return None

        original = self.checks[check_id]

        new_status = CheckStatus.ANSWERED
        if answer == "UNCERTAIN":
            new_status = CheckStatus.UNRESOLVED

        if original.status == CheckStatus.PROPOSED:
            self._transition_check(check_id, CheckStatus.PENDING, iteration)
            original = self.checks[check_id]

        if not self._validate_transition(check_id, new_status):
            raise LifecycleError(
                f"Cannot transition {original.status.value} → {new_status.value} for check {check_id}"
            )

        answered = CognitiveCheck(
            id=original.id,
            check_type=original.check_type,
            status=new_status,
            title=original.title,
            question=original.question,
            reason=original.reason,
            priority=original.priority,
            severity=original.severity,
            source_contradiction_ids=original.source_contradiction_ids,
            affected_hypothesis_ids=original.affected_hypothesis_ids,
            required_evidence_ids=original.required_evidence_ids,
            target_scope=original.target_scope,
            target_series_id=original.target_series_id,
            target_node_id=original.target_node_id,
            answer_options=original.answer_options,
            recommended_source=original.recommended_source,
            expected_information_gain=original.expected_information_gain,
            would_block_output=original.would_block_output,
            created_iteration=original.created_iteration,
            answered_iteration=iteration,
            answer=answer,
            answer_confidence=confidence,
            metadata=original.metadata,
        )

        self.checks[check_id] = answered
        if check_id in self.lifecycle_history:
            self.lifecycle_history[check_id].append((new_status, iteration))

        return answered

    def resolve_check(self, check_id: str, iteration: int) -> Optional[CognitiveCheck]:
        """Mark check as resolved"""
        if check_id not in self.checks:
            return None

        original = self.checks[check_id]

        if not self._validate_transition(check_id, CheckStatus.RESOLVED):
            raise LifecycleError(
                f"Cannot transition {original.status.value} → RESOLVED for check {check_id}"
            )

        resolved = CognitiveCheck(
            id=original.id,
            check_type=original.check_type,
            status=CheckStatus.RESOLVED,
            title=original.title,
            question=original.question,
            reason=original.reason,
            priority=original.priority,
            severity=original.severity,
            source_contradiction_ids=original.source_contradiction_ids,
            affected_hypothesis_ids=original.affected_hypothesis_ids,
            required_evidence_ids=original.required_evidence_ids,
            target_scope=original.target_scope,
            target_series_id=original.target_series_id,
            target_node_id=original.target_node_id,
            answer_options=original.answer_options,
            recommended_source=original.recommended_source,
            expected_information_gain=original.expected_information_gain,
            would_block_output=original.would_block_output,
            created_iteration=original.created_iteration,
            answered_iteration=original.answered_iteration,
            answer=original.answer,
            answer_confidence=original.answer_confidence,
            metadata=original.metadata,
        )

        self.checks[check_id] = resolved
        if check_id in self.lifecycle_history:
            self.lifecycle_history[check_id].append((CheckStatus.RESOLVED, iteration))

        return resolved

    def skip_check(self, check_id: str, iteration: int) -> Optional[CognitiveCheck]:
        """Mark check as skipped"""
        if check_id not in self.checks:
            return None

        original = self.checks[check_id]

        if not self._validate_transition(check_id, CheckStatus.SKIPPED):
            raise LifecycleError(
                f"Cannot transition {original.status.value} → SKIPPED for check {check_id}"
            )

        skipped = CognitiveCheck(
            id=original.id,
            check_type=original.check_type,
            status=CheckStatus.SKIPPED,
            title=original.title,
            question=original.question,
            reason=original.reason,
            priority=original.priority,
            severity=original.severity,
            source_contradiction_ids=original.source_contradiction_ids,
            affected_hypothesis_ids=original.affected_hypothesis_ids,
            required_evidence_ids=original.required_evidence_ids,
            target_scope=original.target_scope,
            target_series_id=original.target_series_id,
            target_node_id=original.target_node_id,
            answer_options=original.answer_options,
            recommended_source=original.recommended_source,
            expected_information_gain=original.expected_information_gain,
            would_block_output=original.would_block_output,
            created_iteration=original.created_iteration,
            answered_iteration=original.answered_iteration,
            answer=original.answer,
            answer_confidence=original.answer_confidence,
            metadata=original.metadata,
        )

        self.checks[check_id] = skipped
        if check_id in self.lifecycle_history:
            self.lifecycle_history[check_id].append((CheckStatus.SKIPPED, iteration))

        return skipped

    def invalidate_check(self, check_id: str, iteration: int) -> Optional[CognitiveCheck]:
        """Mark check as invalidated"""
        if check_id not in self.checks:
            return None

        original = self.checks[check_id]

        if not self._validate_transition(check_id, CheckStatus.INVALIDATED):
            raise LifecycleError(
                f"Cannot transition {original.status.value} → INVALIDATED for check {check_id}"
            )

        invalidated = CognitiveCheck(
            id=original.id,
            check_type=original.check_type,
            status=CheckStatus.INVALIDATED,
            title=original.title,
            question=original.question,
            reason=original.reason,
            priority=original.priority,
            severity=original.severity,
            source_contradiction_ids=original.source_contradiction_ids,
            affected_hypothesis_ids=original.affected_hypothesis_ids,
            required_evidence_ids=original.required_evidence_ids,
            target_scope=original.target_scope,
            target_series_id=original.target_series_id,
            target_node_id=original.target_node_id,
            answer_options=original.answer_options,
            recommended_source=original.recommended_source,
            expected_information_gain=original.expected_information_gain,
            would_block_output=original.would_block_output,
            created_iteration=original.created_iteration,
            answered_iteration=original.answered_iteration,
            answer=original.answer,
            answer_confidence=original.answer_confidence,
            metadata=original.metadata,
        )

        self.checks[check_id] = invalidated
        if check_id in self.lifecycle_history:
            self.lifecycle_history[check_id].append((CheckStatus.INVALIDATED, iteration))

        return invalidated

    def get_checks(self) -> List[CognitiveCheck]:
        """Get all checks"""
        return list(self.checks.values())

    def get_pending_checks(self) -> List[CognitiveCheck]:
        """Get checks awaiting answer"""
        return [
            c
            for c in self.checks.values()
            if c.status in (CheckStatus.PROPOSED, CheckStatus.PENDING)
        ]

    def get_check_by_id(self, check_id: str) -> Optional[CognitiveCheck]:
        """Get a check by ID"""
        return self.checks.get(check_id)

    def clear(self) -> None:
        """Clear all checks"""
        self.checks.clear()
        self.check_index.clear()
        self.lifecycle_history.clear()

    def get_stats(self) -> Dict:
        """Get statistics"""
        return {
            "total_checks": len(self.checks),
            "pending": len(self.get_pending_checks()),
            "proposed": sum(
                1 for c in self.checks.values() if c.status == CheckStatus.PROPOSED
            ),
            "pending_count": sum(
                1 for c in self.checks.values() if c.status == CheckStatus.PENDING
            ),
            "answered": sum(
                1 for c in self.checks.values() if c.status == CheckStatus.ANSWERED
            ),
            "resolved": sum(
                1 for c in self.checks.values() if c.status == CheckStatus.RESOLVED
            ),
            "unresolved": sum(
                1 for c in self.checks.values() if c.status == CheckStatus.UNRESOLVED
            ),
            "skipped": sum(
                1 for c in self.checks.values() if c.status == CheckStatus.SKIPPED
            ),
            "invalidated": sum(
                1 for c in self.checks.values() if c.status == CheckStatus.INVALIDATED
            ),
        }

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "checks_count": len(self.checks),
            "stats": self.get_stats(),
        }
