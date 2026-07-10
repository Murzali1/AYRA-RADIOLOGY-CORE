"""
Context Engine for diagnostic reasoning

Modulates edge weights based on contextual facts without modifying the graph.
Implements confidence-weighted multipliers and rule priority resolution.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from .types import (
    ContextFact,
    ContextRule,
    ContextModification,
    ContextEngineConfig,
    ContextType,
    EvidenceScope,
    KnowledgeEdge,
    KnowledgeNode,
    EdgeType,
    NodeType,
)


class ContextEngine:
    """
    Context-based weight modulation engine.

    Maintains set of contextual facts and rules, calculates effective edge weights
    by multiplying base weight by context-derived multipliers, but never modifies
    the permanent knowledge graph.

    Key principles:
    - Base weights never change
    - Effective weights = base_weight × multiplier1 × multiplier2 × ...
    - Low-confidence contexts have reduced influence
    - Rule priority determines order of application
    """

    def __init__(self, config: Optional[ContextEngineConfig] = None):
        """Initialize context engine"""
        self.config = config or ContextEngineConfig()
        self.context_facts: Dict[str, ContextFact] = {}
        self.context_rules: Dict[str, ContextRule] = {}
        self.modifications_history: List[ContextModification] = []
        self.created_at = None
        self.last_modified = None

    def add_context(self, fact: ContextFact) -> bool:
        """
        Add a contextual fact.

        Args:
            fact: ContextFact to add

        Returns:
            True if added, False if already exists
        """
        if fact.id in self.context_facts:
            return False

        self.context_facts[fact.id] = fact
        return True

    def remove_context(self, context_id: str) -> bool:
        """
        Remove a contextual fact.

        Args:
            context_id: ID of context to remove

        Returns:
            True if removed, False if not found
        """
        if context_id not in self.context_facts:
            return False

        del self.context_facts[context_id]
        return True

    def get_active_context(self) -> List[ContextFact]:
        """Get all active contextual facts, sorted by confidence"""
        facts = list(self.context_facts.values())
        return sorted(facts, key=lambda f: f.confidence, reverse=True)

    def add_rule(self, rule: ContextRule) -> bool:
        """
        Add a context rule.

        Args:
            rule: ContextRule to add

        Returns:
            True if added, False if already exists
        """
        if rule.id in self.context_rules:
            return False

        self.context_rules[rule.id] = rule
        return True

    def calculate_effective_weight(
        self,
        edge: KnowledgeEdge,
        source_node: Optional[KnowledgeNode] = None,
        target_node: Optional[KnowledgeNode] = None,
    ) -> float:
        """
        Calculate effective weight with all applicable context multipliers.

        Args:
            edge: KnowledgeEdge to evaluate
            source_node: Source node of edge (optional)
            target_node: Target node of edge (optional)

        Returns:
            Effective weight (clamped to valid range)
        """
        base_weight = edge.weight
        multiplier = self._calculate_combined_multiplier(edge, source_node, target_node)
        effective_weight = base_weight * multiplier

        # Clamp to valid range
        effective_weight = max(
            self.config.min_effective_weight,
            min(self.config.max_effective_weight, effective_weight),
        )

        return effective_weight

    def explain_weight(
        self,
        edge: KnowledgeEdge,
        source_node: Optional[KnowledgeNode] = None,
        target_node: Optional[KnowledgeNode] = None,
    ) -> List[ContextModification]:
        """
        Explain why an edge weight was modified.

        Args:
            edge: KnowledgeEdge to explain
            source_node: Source node (optional)
            target_node: Target node (optional)

        Returns:
            List of ContextModification objects showing each applied rule
        """
        modifications = []
        base_weight = edge.weight

        # Get all matching rules, sorted by priority
        matching_rules = self._get_matching_rules(edge, source_node, target_node)

        # Calculate cumulative effect
        current_weight = base_weight

        for rule in matching_rules:
            # Find matching context facts
            for fact in self.context_facts.values():
                if fact.type == rule.context_type and fact.value == rule.context_value:
                    # Check if context meets confidence threshold
                    if fact.confidence < self.config.require_context_confidence:
                        continue

                    # Calculate applied multiplier (confidence-weighted)
                    applied_multiplier = 1.0 + (rule.multiplier - 1.0) * fact.confidence

                    # Apply multiplier
                    effective_weight = current_weight * applied_multiplier

                    # Create modification record
                    mod = ContextModification(
                        rule_id=rule.id,
                        edge_id=edge.id,
                        original_weight=base_weight,
                        effective_weight=effective_weight,
                        multiplier=applied_multiplier,
                        context_fact_id=fact.id,
                        context_fact_value=fact.value,
                        confidence=fact.confidence,
                        reason=rule.reason,
                    )
                    modifications.append(mod)
                    self.modifications_history.append(mod)

                    # Update current weight for next iteration
                    current_weight = effective_weight

        return modifications

    def _calculate_combined_multiplier(
        self,
        edge: KnowledgeEdge,
        source_node: Optional[KnowledgeNode] = None,
        target_node: Optional[KnowledgeNode] = None,
    ) -> float:
        """
        Calculate combined multiplier from all applicable rules.

        Applies rules in priority order, multiplying effects.
        """
        multiplier = 1.0

        # Get matching rules sorted by priority
        matching_rules = self._get_matching_rules(edge, source_node, target_node)

        for rule in matching_rules:
            # Find matching context facts
            for fact in self.context_facts.values():
                if fact.type == rule.context_type and fact.value == rule.context_value:
                    # Skip if below confidence threshold
                    if fact.confidence < self.config.require_context_confidence:
                        continue

                    # Apply confidence-weighted multiplier
                    applied_multiplier = 1.0 + (rule.multiplier - 1.0) * fact.confidence
                    multiplier *= applied_multiplier

                    # Clamp multiplier
                    multiplier = max(
                        self.config.min_combined_multiplier,
                        min(self.config.max_combined_multiplier, multiplier),
                    )

        return multiplier

    def _get_matching_rules(
        self,
        edge: KnowledgeEdge,
        source_node: Optional[KnowledgeNode] = None,
        target_node: Optional[KnowledgeNode] = None,
    ) -> List[ContextRule]:
        """
        Get all rules that apply to this edge, sorted by priority.

        Priority order (highest first):
        1. Specific source_node_id + target_node_id
        2. Specific target_node_id
        3. Specific source_node_id
        4. Combination of node types
        5. Edge type
        6. General rule (context type only)
        """
        matching = []

        for rule in self.context_rules.values():
            # Check specificity levels

            # Level 1: Specific node IDs
            if rule.source_node_id and rule.target_node_id:
                if (
                    rule.source_node_id == edge.source_id
                    and rule.target_node_id == edge.target_id
                ):
                    matching.append((1000, rule))
                continue

            # Level 2: Specific target node ID
            if rule.target_node_id:
                if rule.target_node_id == edge.target_id:
                    matching.append((900, rule))
                continue

            # Level 3: Specific source node ID
            if rule.source_node_id:
                if rule.source_node_id == edge.source_id:
                    matching.append((800, rule))
                continue

            # Level 4: Node type combination
            if rule.source_node_type and rule.target_node_type:
                if source_node and target_node:
                    if (
                        source_node.type == rule.source_node_type
                        and target_node.type == rule.target_node_type
                    ):
                        matching.append((700, rule))
                continue

            # Level 5: Edge type
            if rule.edge_type:
                if rule.edge_type == edge.type:
                    matching.append((600, rule))
                continue

            # Level 6: General (context type only) - applies to all edges
            matching.append((500, rule))

        # Sort by priority (specificity level first, then rule priority)
        matching.sort(key=lambda x: (-x[0], -x[1].priority))

        return [rule for _, rule in matching]

    def clear(self) -> None:
        """Clear all context facts and history"""
        self.context_facts.clear()
        self.modifications_history.clear()

    def get_stats(self) -> Dict:
        """Get statistics about context engine state"""
        return {
            "active_context_facts": len(self.context_facts),
            "total_rules": len(self.context_rules),
            "modifications_recorded": len(self.modifications_history),
            "avg_context_confidence": (
                sum(f.confidence for f in self.context_facts.values())
                / len(self.context_facts)
                if self.context_facts
                else 0.0
            ),
        }

    def to_dict(self) -> Dict:
        """Serialize to dictionary"""
        return {
            "context_facts": {
                cid: fact.to_dict() for cid, fact in self.context_facts.items()
            },
            "rules_count": len(self.context_rules),
            "modifications_count": len(self.modifications_history),
            "stats": self.get_stats(),
        }
