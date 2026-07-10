"""
Contradiction Detection Engine for diagnostic reasoning

Identifies logical, contextual, and evidential contradictions
without modifying GraphState (observe-only mode).
"""

from typing import Dict, List, Mapping, Optional, Sequence, Tuple
import uuid
from datetime import datetime

from .types import (
    ContradictionDetectorConfig,
    ContradictionRule,
    DetectedContradiction,
    ContradictionReport,
    ContradictionType,
    ContradictionSeverity,
    ContradictionStatus,
    KnowledgeNode,
    NodeActivationState,
    NodeType,
    ContextFact,
    EvidenceScope,
)


class ContradictionDetector:
    """
    Detects logical and evidential contradictions in diagnostic reasoning.

    Operates in observe-only mode: detects and reports contradictions
    without modifying GraphState or activation values.
    """

    def __init__(self, config: Optional[ContradictionDetectorConfig] = None):
        """Initialize contradiction detector"""
        self.config = config or ContradictionDetectorConfig()
        self.rules: Dict[str, ContradictionRule] = {}
        self.detected_contradictions: List[DetectedContradiction] = []
        self.contradiction_index: Dict[str, DetectedContradiction] = {}
        self.created_at = datetime.now()

    def add_rule(self, rule: ContradictionRule) -> bool:
        """Add a contradiction detection rule"""
        if rule.id in self.rules:
            return False
        self.rules[rule.id] = rule
        return True

    def remove_rule(self, rule_id: str) -> bool:
        """Remove a contradiction rule"""
        if rule_id not in self.rules:
            return False
        del self.rules[rule_id]
        return True

    def get_rules(self) -> List[ContradictionRule]:
        """Get all rules"""
        return list(self.rules.values())

    def detect_all(
        self,
        *,
        node_states: Mapping[str, NodeActivationState],
        nodes: Mapping[str, KnowledgeNode],
        context_facts: Sequence[ContextFact],
        iteration: int,
    ) -> ContradictionReport:
        """
        Detect all types of contradictions.

        Returns sorted ContradictionReport.
        """
        contradictions = []

        # Detect mutual exclusion
        contradictions.extend(
            self.detect_node_conflicts(node_states, nodes, iteration)
        )

        # Detect context conflicts
        contradictions.extend(self.detect_context_conflicts(context_facts, iteration))

        # Detect evidence conflicts
        contradictions.extend(
            self.detect_evidence_conflicts(node_states, nodes, iteration)
        )

        # Sort by severity and type
        contradictions.sort(
            key=lambda c: (
                -self._severity_order(c.severity),
                -c.blocks_stable_output,
                c.contradiction_type.value,
                c.left_entity_id,
                c.right_entity_id or "",
            )
        )

        # Deduplicate if configured
        if self.config.deduplicate:
            contradictions = self._deduplicate(contradictions)

        # Update index
        for contradiction in contradictions:
            self.contradiction_index[contradiction.id] = contradiction

        # Determine highest severity
        highest_severity = None
        if contradictions:
            highest_severity = max(
                (c.severity for c in contradictions),
                key=self._severity_order,
            )

        # Check if blocks stable output
        blocks_output = False
        if self.config.block_on_critical:
            blocks_output = any(
                c.severity == ContradictionSeverity.CRITICAL
                and c.blocks_stable_output
                for c in contradictions
            )
        if self.config.block_on_high and not blocks_output:
            blocks_output = any(
                c.severity == ContradictionSeverity.HIGH
                and c.blocks_stable_output
                for c in contradictions
            )

        # Get affected hypotheses
        affected = set()
        for c in contradictions:
            affected.update(c.affected_hypothesis_ids)

        # Build summary
        summary = self._build_summary(contradictions, highest_severity)

        return ContradictionReport(
            contradictions=tuple(contradictions),
            highest_severity=highest_severity,
            blocks_stable_output=blocks_output,
            affected_hypothesis_ids=tuple(sorted(affected)),
            summary=summary,
        )

    def detect_node_conflicts(
        self,
        node_states: Mapping[str, NodeActivationState],
        nodes: Mapping[str, KnowledgeNode],
        iteration: int,
    ) -> List[DetectedContradiction]:
        """Detect mutual exclusion and node-level conflicts"""
        contradictions = []

        # Build index by mutually_exclusive_group
        groups = {}
        for node_id, node in nodes.items():
            if node.mutually_exclusive_group:
                if node.mutually_exclusive_group not in groups:
                    groups[node.mutually_exclusive_group] = []
                groups[node.mutually_exclusive_group].append(node_id)

        # Check each group for active conflicts
        for group_id, node_ids in groups.items():
            active_nodes = [
                nid
                for nid in node_ids
                if nid in node_states
                and node_states[nid].activation
                >= self.config.min_activation_threshold
            ]

            # Conflict only if 2+ nodes are active
            if len(active_nodes) >= 2:
                for i, left_id in enumerate(active_nodes):
                    for right_id in active_nodes[i + 1 :]:
                        contradiction = DetectedContradiction(
                            id=str(uuid.uuid4()),
                            contradiction_type=ContradictionType.MUTUAL_EXCLUSION,
                            severity=ContradictionSeverity.HIGH,
                            left_entity_id=left_id,
                            right_entity_id=right_id,
                            left_activation=node_states[left_id].activation,
                            right_activation=node_states[right_id].activation,
                            confidence=1.0,
                            reason=f"Nodes in group '{group_id}' are mutually exclusive",
                            blocks_stable_output=True,
                            iteration=iteration,
                            first_seen_iteration=iteration,
                            last_seen_iteration=iteration,
                        )
                        contradictions.append(contradiction)

        return contradictions

    def detect_context_conflicts(
        self,
        context_facts: Sequence[ContextFact],
        iteration: int,
    ) -> List[DetectedContradiction]:
        """Detect conflicting context facts"""
        contradictions = []

        # Check for conflicting context types in same scope
        context_by_type_scope = {}
        for fact in context_facts:
            key = (fact.type, fact.scope or EvidenceScope.UNKNOWN)
            if key not in context_by_type_scope:
                context_by_type_scope[key] = []
            context_by_type_scope[key].append(fact)

        # Detect conflicts
        for (ctx_type, scope), facts in context_by_type_scope.items():
            if len(facts) >= 2:
                # Check for incompatible values
                for i, left in enumerate(facts):
                    for right in facts[i + 1 :]:
                        if left.value != right.value and left.id != right.id:
                            contradiction = DetectedContradiction(
                                id=str(uuid.uuid4()),
                                contradiction_type=ContradictionType.CONTEXT_CONFLICT,
                                severity=ContradictionSeverity.HIGH,
                                left_entity_id=left.id,
                                right_entity_id=right.id,
                                confidence=1.0,
                                reason=f"Context type {ctx_type.value} has conflicting values: {left.value} vs {right.value}",
                                blocks_stable_output=True,
                                iteration=iteration,
                                first_seen_iteration=iteration,
                                last_seen_iteration=iteration,
                                context_ids=(left.id, right.id),
                            )
                            contradictions.append(contradiction)

        return contradictions

    def detect_evidence_conflicts(
        self,
        node_states: Mapping[str, NodeActivationState],
        nodes: Mapping[str, KnowledgeNode],
        iteration: int,
    ) -> List[DetectedContradiction]:
        """Detect required/forbidden evidence conflicts"""
        contradictions = []

        for node_id, node in nodes.items():
            if node_id not in node_states:
                continue

            state = node_states[node_id]

            # Check forbidden evidence
            if node.forbidden_evidence:
                for forbidden_id in node.forbidden_evidence:
                    if forbidden_id in node_states:
                        forbidden_state = node_states[forbidden_id]
                        if (
                            forbidden_state.activation
                            >= self.config.min_activation_threshold
                        ):
                            contradiction = DetectedContradiction(
                                id=str(uuid.uuid4()),
                                contradiction_type=ContradictionType.FORBIDDEN_EVIDENCE_PRESENT,
                                severity=ContradictionSeverity.MEDIUM,
                                left_entity_id=node_id,
                                right_entity_id=forbidden_id,
                                left_activation=state.activation,
                                right_activation=forbidden_state.activation,
                                confidence=1.0,
                                reason=f"Node {node_id} forbids evidence {forbidden_id}",
                                iteration=iteration,
                                first_seen_iteration=iteration,
                                last_seen_iteration=iteration,
                            )
                            contradictions.append(contradiction)

            # Check required evidence
            if node.required_evidence and state.activation >= self.config.min_activation_threshold:
                missing = []
                for required_id in node.required_evidence:
                    if required_id not in node_states:
                        missing.append(required_id)
                    elif (
                        node_states[required_id].activation
                        < self.config.min_activation_threshold
                    ):
                        missing.append(required_id)

                if missing:
                    contradiction = DetectedContradiction(
                        id=str(uuid.uuid4()),
                        contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                        severity=ContradictionSeverity.MEDIUM,
                        left_entity_id=node_id,
                        confidence=1.0,
                        reason=f"Node {node_id} is active but missing required evidence: {missing}",
                        iteration=iteration,
                        first_seen_iteration=iteration,
                        last_seen_iteration=iteration,
                    )
                    contradictions.append(contradiction)

        return contradictions

    def explain(self, contradiction_id: str) -> Optional[DetectedContradiction]:
        """Get details of a specific contradiction"""
        return self.contradiction_index.get(contradiction_id)

    def get_active_contradictions(self) -> List[DetectedContradiction]:
        """Get all active contradictions"""
        return [
            c
            for c in self.detected_contradictions
            if c.status == ContradictionStatus.ACTIVE
        ]

    def resolve_contradiction(self, contradiction_id: str) -> bool:
        """Mark a contradiction as resolved"""
        if contradiction_id not in self.contradiction_index:
            return False

        original = self.contradiction_index[contradiction_id]
        resolved = DetectedContradiction(
            id=original.id,
            contradiction_type=original.contradiction_type,
            severity=original.severity,
            left_entity_id=original.left_entity_id,
            right_entity_id=original.right_entity_id,
            rule_id=original.rule_id,
            left_activation=original.left_activation,
            right_activation=original.right_activation,
            confidence=original.confidence,
            reason=original.reason,
            affected_hypothesis_ids=original.affected_hypothesis_ids,
            context_ids=original.context_ids,
            evidence_ids=original.evidence_ids,
            iteration=original.iteration,
            blocks_stable_output=original.blocks_stable_output,
            status=ContradictionStatus.RESOLVED,
            first_seen_iteration=original.first_seen_iteration,
            last_seen_iteration=original.last_seen_iteration,
            occurrence_count=original.occurrence_count,
        )

        self.contradiction_index[contradiction_id] = resolved
        return True

    def clear(self) -> None:
        """Clear detected contradictions"""
        if not self.config.retain_resolved:
            self.detected_contradictions.clear()
            self.contradiction_index.clear()
        else:
            # Keep only resolved/suppressed/invalidated
            self.detected_contradictions = [
                c
                for c in self.detected_contradictions
                if c.status != ContradictionStatus.ACTIVE
            ]

    def _deduplicate(
        self, contradictions: List[DetectedContradiction]
    ) -> List[DetectedContradiction]:
        """Deduplicate identical contradictions"""
        seen = {}
        result = []

        for contradiction in contradictions:
            key = (
                contradiction.contradiction_type,
                frozenset(
                    [
                        contradiction.left_entity_id,
                        contradiction.right_entity_id or "",
                    ]
                ),
                contradiction.rule_id or "",
            )

            if key in seen:
                # Update existing
                existing = seen[key]
                updated = DetectedContradiction(
                    id=existing.id,
                    contradiction_type=existing.contradiction_type,
                    severity=existing.severity,
                    left_entity_id=existing.left_entity_id,
                    right_entity_id=existing.right_entity_id,
                    rule_id=existing.rule_id,
                    left_activation=contradiction.left_activation,
                    right_activation=contradiction.right_activation,
                    confidence=max(existing.confidence, contradiction.confidence),
                    reason=existing.reason,
                    affected_hypothesis_ids=existing.affected_hypothesis_ids,
                    context_ids=existing.context_ids,
                    evidence_ids=existing.evidence_ids,
                    iteration=contradiction.iteration,
                    blocks_stable_output=existing.blocks_stable_output,
                    status=existing.status,
                    first_seen_iteration=existing.first_seen_iteration,
                    last_seen_iteration=contradiction.iteration,
                    occurrence_count=existing.occurrence_count + 1,
                )
                seen[key] = updated
            else:
                seen[key] = contradiction
                result.append(contradiction)

        return result

    def _severity_order(self, severity: ContradictionSeverity) -> int:
        """Get numeric order for severity (higher = more severe)"""
        order = {
            ContradictionSeverity.INFO: 0,
            ContradictionSeverity.LOW: 1,
            ContradictionSeverity.MEDIUM: 2,
            ContradictionSeverity.HIGH: 3,
            ContradictionSeverity.CRITICAL: 4,
        }
        return order.get(severity, 0)

    def _build_summary(
        self,
        contradictions: List[DetectedContradiction],
        highest_severity: Optional[ContradictionSeverity],
    ) -> str:
        """Build human-readable summary"""
        if not contradictions:
            return "No contradictions detected"

        count = len(contradictions)
        severity_str = highest_severity.value if highest_severity else "unknown"
        critical_count = sum(
            1 for c in contradictions if c.severity == ContradictionSeverity.CRITICAL
        )
        high_count = sum(
            1 for c in contradictions if c.severity == ContradictionSeverity.HIGH
        )

        summary = f"Detected {count} contradiction(s)"
        if critical_count > 0:
            summary += f" ({critical_count} critical)"
        if high_count > 0:
            summary += f" ({high_count} high)"
        summary += f", highest severity: {severity_str}"

        return summary

    def get_stats(self) -> Dict:
        """Get statistics about detector state"""
        active = self.get_active_contradictions()
        return {
            "total_rules": len(self.rules),
            "active_contradictions": len(active),
            "all_contradictions": len(self.contradiction_index),
        }

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "rules_count": len(self.rules),
            "contradictions": {
                cid: c.to_dict() for cid, c in self.contradiction_index.items()
            },
            "stats": self.get_stats(),
        }
