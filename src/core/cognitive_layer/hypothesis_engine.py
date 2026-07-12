"""Hypothesis Evaluation Engine (Phase 5A Part 1)

Evaluates hypotheses (diagnoses) based on active concepts, patterns, features, and context.
Uses graph structure to determine support relationships and contribution strengths.
"""

from typing import Dict, List, Optional, Set, Tuple
from .types import (
    HypothesisStatus, HypothesisEngineConfig, HypothesisEvaluation,
    ConceptEvaluation, PatternEvaluation, ActivationEventType, ActivationEvidence,
    ContradictionStatus,
)


class HypothesisEngine:
    """Engine for evaluating hypotheses from session evidence"""

    def __init__(self, config: Optional[HypothesisEngineConfig] = None):
        self.config = config or HypothesisEngineConfig()

    def evaluate_hypotheses(
        self,
        hypothesis_ids: List[str],
        concept_evaluations: Dict[str, ConceptEvaluation],
        pattern_evaluations: Dict[str, PatternEvaluation],
        active_contradictions: Dict[str, any],
        graph_edges: List[Dict],
        graph_state: any,
        session_history: any,
        current_iteration: int,
    ) -> Dict[str, HypothesisEvaluation]:
        """
        Evaluate all hypotheses based on current session evidence.

        Args:
            hypothesis_ids: List of hypothesis IDs to evaluate
            concept_evaluations: Current concept evaluations
            pattern_evaluations: Current pattern evaluations
            active_contradictions: Currently active contradictions
            graph_edges: Graph edge definitions (feature→diagnosis relationships)
            graph_state: GraphState object for node data
            session_history: ActivationHistory for recording events
            current_iteration: Current iteration number

        Returns:
            Dict mapping hypothesis_id to HypothesisEvaluation
        """
        results = {}

        for hypothesis_id in hypothesis_ids:
            # Calculate hypothesis activation from supporting evidence
            supporting_features, supporting_concepts, supporting_patterns = (
                self._find_supporting_evidence(hypothesis_id, graph_edges)
            )

            # Calculate base activation from feature support
            feature_activation = self._calculate_feature_support(
                supporting_features, graph_state
            )

            # Calculate activation from concept support
            concept_activation = self._calculate_concept_support(
                supporting_concepts, concept_evaluations
            )

            # Calculate activation from pattern support
            pattern_activation = self._calculate_pattern_support(
                supporting_patterns, pattern_evaluations
            )

            # Combine activations
            total_activation = (
                feature_activation * self.config.feature_support_weight +
                concept_activation * self.config.concept_support_weight +
                pattern_activation * self.config.pattern_support_weight
            )

            # Find conflicting evidence
            conflicting_features, missing_required = self._find_conflicting_evidence(
                hypothesis_id, graph_edges, graph_state
            )

            # Calculate confidence (separate from activation)
            base_confidence = min(1.0, total_activation * 1.2 + 0.2)

            # Apply confidence penalties
            for conflict_feature in conflicting_features:
                base_confidence *= (1.0 - self.config.conflict_penalty)

            if missing_required:
                base_confidence *= (1.0 - self.config.missing_required_penalty)

            # Check for active contradictions involving this hypothesis
            related_contradictions = [
                c for c_id, c in active_contradictions.items()
                if hypothesis_id in c.get('related_ids', [])
            ]
            if related_contradictions:
                base_confidence *= (1.0 - self.config.critical_contradiction_penalty)

            # Clamp values
            activation = max(self.config.clamp_min, min(self.config.clamp_max, total_activation))
            confidence = max(self.config.clamp_min, min(self.config.clamp_max, base_confidence))

            # Determine status
            status = self._determine_status(activation)

            # Track source contributions
            source_contributions = {
                "feature_support": feature_activation * self.config.feature_support_weight,
                "concept_support": concept_activation * self.config.concept_support_weight,
                "pattern_support": pattern_activation * self.config.pattern_support_weight,
            }

            # Create evaluation
            evaluation = HypothesisEvaluation(
                hypothesis_id=hypothesis_id,
                activation=activation,
                confidence=confidence,
                status=status,
                supporting_feature_ids=tuple(supporting_features),
                supporting_concept_ids=tuple(supporting_concepts),
                supporting_pattern_ids=tuple(supporting_patterns),
                conflicting_evidence_ids=tuple(conflicting_features),
                required_evidence_missing=tuple(missing_required),
                source_contributions=source_contributions,
                evaluated_iteration=current_iteration,
                explanation=f"{hypothesis_id}: activation={activation:.3f}, confidence={confidence:.3f}, status={status.value}",
                metadata={
                    "hypothesis_id": hypothesis_id,
                    "activation": activation,
                    "confidence": confidence,
                    "status": status.value,
                    "supporting_features": len(supporting_features),
                    "conflicting_features": len(conflicting_features),
                    "missing_required": len(missing_required),
                    "reasoning_level": "hypothesis",
                },
            )

            results[hypothesis_id] = evaluation

        return results

    def _find_supporting_evidence(
        self,
        hypothesis_id: str,
        graph_edges: List[Dict],
    ) -> Tuple[List[str], List[str], List[str]]:
        """Find features, concepts, and patterns that support this hypothesis."""
        supporting_features = []
        supporting_concepts = []
        supporting_patterns = []

        # Find all edges that support this hypothesis
        for edge in graph_edges:
            if edge.get('to') == hypothesis_id and edge.get('relation') == 'supports':
                source = edge.get('from')
                # Classify source by naming convention or metadata
                if 'PATTERN' in source.upper():
                    supporting_patterns.append(source)
                elif 'CONCEPT' in source.upper():
                    supporting_concepts.append(source)
                else:
                    # Assume it's a feature
                    supporting_features.append(source)

        return supporting_features, supporting_concepts, supporting_patterns

    def _find_conflicting_evidence(
        self,
        hypothesis_id: str,
        graph_edges: List[Dict],
        graph_state: any,
    ) -> Tuple[List[str], List[str]]:
        """Find features that contradict or exclude this hypothesis."""
        conflicting_features = []
        missing_required = []

        # Find safety edges (exclusions)
        for edge in graph_edges:
            if edge.get('to') == hypothesis_id and edge.get('relation') == 'safety':
                source = edge.get('from')
                # Check if this feature is present in graph_state
                if graph_state and hasattr(graph_state, 'get_activation'):
                    activation = graph_state.get_activation(source)
                    if activation > 0.1:  # Present in current state
                        conflicting_features.append(source)

        return conflicting_features, missing_required

    def _calculate_feature_support(
        self,
        supporting_features: List[str],
        graph_state: any,
    ) -> float:
        """Calculate support activation from features."""
        if not supporting_features or not graph_state:
            return 0.0

        activations = []
        for feature_id in supporting_features:
            if hasattr(graph_state, 'get_activation'):
                activation = graph_state.get_activation(feature_id)
                activations.append(activation)

        if not activations:
            return 0.0

        # Average of supporting features' activations
        return sum(activations) / len(activations)

    def _calculate_concept_support(
        self,
        supporting_concepts: List[str],
        concept_evaluations: Dict[str, ConceptEvaluation],
    ) -> float:
        """Calculate support activation from concepts."""
        if not supporting_concepts or not concept_evaluations:
            return 0.0

        activations = []
        for concept_id in supporting_concepts:
            if concept_id in concept_evaluations:
                eval = concept_evaluations[concept_id]
                activations.append(eval.activation)

        if not activations:
            return 0.0

        return sum(activations) / len(activations)

    def _calculate_pattern_support(
        self,
        supporting_patterns: List[str],
        pattern_evaluations: Dict[str, PatternEvaluation],
    ) -> float:
        """Calculate support activation from patterns."""
        if not supporting_patterns or not pattern_evaluations:
            return 0.0

        activations = []
        for pattern_id in supporting_patterns:
            if pattern_id in pattern_evaluations:
                eval = pattern_evaluations[pattern_id]
                activations.append(eval.activation)

        if not activations:
            return 0.0

        return sum(activations) / len(activations)

    def _determine_status(self, activation: float) -> HypothesisStatus:
        """Determine hypothesis status based on activation."""
        if activation < self.config.activation_threshold_inactive:
            return HypothesisStatus.INACTIVE
        elif activation < self.config.activation_threshold_insufficient:
            return HypothesisStatus.INSUFFICIENT_DATA
        elif activation < self.config.activation_threshold_partial:
            return HypothesisStatus.PARTIAL
        elif activation < self.config.activation_threshold_possible:
            return HypothesisStatus.POSSIBLE
        elif activation < self.config.activation_threshold_probable:
            return HypothesisStatus.PROBABLE
        elif activation < self.config.activation_threshold_leading:
            return HypothesisStatus.PROBABLE
        else:
            return HypothesisStatus.LEADING
