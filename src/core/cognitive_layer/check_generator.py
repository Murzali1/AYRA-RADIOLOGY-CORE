"""
Check Generator for resolving diagnostic uncertainty

Transforms contradictions and missing evidence into structured checks.
"""

from typing import Dict, List, Mapping, Optional, Sequence, Tuple
import uuid
from datetime import datetime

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
)


class CheckGenerator:
    """
    Generates structured checks to resolve diagnostic uncertainty.

    Transforms:
    - Contradictions → resolution checks
    - Missing evidence → confirmation checks
    - Competing hypotheses → discriminating checks
    - Ambiguous context → scope/source verification
    """

    def __init__(self, config: Optional[CheckGeneratorConfig] = None):
        """Initialize check generator"""
        self.config = config or CheckGeneratorConfig()
        self.checks: Dict[str, CognitiveCheck] = {}
        self.check_index: List[CognitiveCheck] = []
        self.created_at = datetime.now()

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

        # Find the missing evidence
        missing_evidence_ids = (
            left_node.required_evidence if left_node.required_evidence else []
        )

        checks = []
        for evidence_id in missing_evidence_ids[:1]:  # Top 1 missing evidence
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
                    CheckOption(value="YES", label="Yes", effect=f"Supports {left_node.label}"),
                    CheckOption(value="NO", label="No", effect=f"Weakens {left_node.label}"),
                    CheckOption(value="UNCERTAIN", label="Uncertain", effect="Inconclusive"),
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
                CheckOption(value="YES", label="Yes", effect="Confirms conflict"),
                CheckOption(value="NO", label="No", effect="Resolves conflict"),
                CheckOption(value="UNCERTAIN", label="Uncertain", effect="Requires further review"),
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
                CheckOption(value="NONCONTRAST", label="Noncontrast", effect="Affects interpretation"),
                CheckOption(value="ARTERIAL", label="Arterial", effect="Affects interpretation"),
                CheckOption(value="VENOUS", label="Venous", effect="Affects interpretation"),
                CheckOption(value="DELAYED", label="Delayed", effect="Affects interpretation"),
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
            question=f"Is the change LOCAL (around lesion) or BACKGROUND (diffuse)?",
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
                CheckOption(value="LOCAL", label="Local to lesion", effect="Supports focal diagnosis"),
                CheckOption(value="BACKGROUND", label="Background/diffuse", effect="Does not support focal diagnosis"),
                CheckOption(value="UNCERTAIN", label="Uncertain", effect="Requires additional imaging"),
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
                CheckOption(value=contradiction.left_entity_id, label=left_node.label, effect=f"Supports {left_node.label}"),
                CheckOption(value=contradiction.right_entity_id, label=right_node.label, effect=f"Supports {right_node.label}"),
                CheckOption(value="UNCERTAIN", label="Uncertain", effect="Requires consultation"),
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
        """Deduplicate checks by stable key"""
        seen = {}
        result = []

        for check in checks:
            key = (
                check.check_type,
                check.target_node_id or "",
                check.target_scope or "",
                check.target_series_id or "",
            )

            if key in seen:
                # Merge with existing
                existing = seen[key]
                # Keep higher priority and combine contradictions
                if check.priority > existing.priority:
                    result[result.index(existing)] = check
                    seen[key] = check
            else:
                seen[key] = check
                result.append(check)

        return result

    def _calculate_priority(
        self,
        information_gain: float,
        severity: ContradictionSeverity,
        would_block: bool,
        num_affected: int,
    ) -> float:
        """Calculate priority score"""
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
        """Convert severity to score"""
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

    def answer_check(
        self,
        check_id: str,
        answer: str,
        confidence: float,
        iteration: int,
    ) -> Optional[CognitiveCheck]:
        """Record answer to a check"""
        if check_id not in self.checks:
            return None

        original = self.checks[check_id]
        answered = CognitiveCheck(
            id=original.id,
            check_type=original.check_type,
            status=CheckStatus.ANSWERED,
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
        )

        self.checks[check_id] = answered
        return answered

    def resolve_check(self, check_id: str, iteration: int) -> Optional[CognitiveCheck]:
        """Mark check as resolved"""
        if check_id not in self.checks:
            return None

        original = self.checks[check_id]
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
        )

        self.checks[check_id] = resolved
        return resolved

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

    def clear(self) -> None:
        """Clear all checks"""
        self.checks.clear()
        self.check_index.clear()

    def get_stats(self) -> Dict:
        """Get statistics"""
        return {
            "total_checks": len(self.checks),
            "pending": len(self.get_pending_checks()),
            "answered": sum(
                1 for c in self.checks.values() if c.status == CheckStatus.ANSWERED
            ),
            "resolved": sum(
                1 for c in self.checks.values() if c.status == CheckStatus.RESOLVED
            ),
        }

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "checks_count": len(self.checks),
            "stats": self.get_stats(),
        }
