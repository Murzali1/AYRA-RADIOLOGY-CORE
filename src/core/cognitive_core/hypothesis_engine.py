# src/core/cognitive_core/hypothesis_engine.py
"""
Hypothesis Engine — Network-Scoring Hypothesis Generation

Transforms active_nodes + propagated_nodes into scored diagnosis hypotheses.

Architecture:
- Loads clinical knowledge graph with 12 diagnosis nodes and 75 support edges
- For each diagnosis node, calculates score from incoming active node signals
- Returns competing hypotheses ranked by score

Input: propagation_result (active_nodes + propagated_nodes from Propagation Engine)
Output: hypotheses list with competing diagnoses scored by network signals

Core principle:
  Hypothesis = existing diagnosis node with accumulated activation score
  Score = sum of supporting edge signals from active nodes
  No new nodes created, pure graph-based reasoning
"""

from typing import Dict, List, Any, Optional, Tuple
import json
import os


class HypothesisEngine:
    """Network-scoring hypothesis generation from diagnosis nodes and support edges"""

    def __init__(self, graph_path: Optional[str] = None):
        """Initialize engine and load clinical knowledge graph.

        Args:
            graph_path: Path to clinical_knowledge_graph.json
        """
        self.graph = {}
        self.diagnosis_nodes = {}
        self.diagnosis_edges = {}  # diagnosis_id → [incoming edges]

        if graph_path is None:
            # Try multiple possible locations
            possible_paths = [
                # From src/core/cognitive_core
                os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'knowledge', 'graph', 'clinical_knowledge_graph.json'),
                # From project root
                os.path.join(os.getcwd(), 'knowledge', 'graph', 'clinical_knowledge_graph.json'),
                # Absolute path
                '/Users/dr.murzalin/Projects/AYRA-RADIOLOGY-CORE/knowledge/graph/clinical_knowledge_graph.json'
            ]

            for path in possible_paths:
                if os.path.exists(path):
                    graph_path = path
                    break

            if graph_path is None:
                raise FileNotFoundError(f"Could not find clinical_knowledge_graph.json. Tried: {possible_paths}")

        self._load_graph(graph_path)

    def _load_graph(self, path: str) -> None:
        """Load clinical knowledge graph and build reverse index for diagnosis edges.

        Args:
            path: Path to clinical_knowledge_graph.json
        """
        with open(path, 'r', encoding='utf-8') as f:
            self.graph = json.load(f)

        # Extract diagnosis nodes
        self.diagnosis_nodes = self.graph.get('nodes', {}).get('diagnoses', {})

        # Build reverse index: diagnosis_id → [incoming edges]
        self.diagnosis_edges = {}
        for diagnosis_id in self.diagnosis_nodes.keys():
            self.diagnosis_edges[diagnosis_id] = []

        for edge in self.graph.get('edges', []):
            to_node = edge.get('to')
            if to_node in self.diagnosis_nodes:
                self.diagnosis_edges[to_node].append(edge)

    def generate_hypotheses(self, propagation_result: Dict[str, Any]) -> Dict[str, Any]:
        """Generate competing diagnosis hypotheses using network scoring.

        Args:
            propagation_result: Result from Propagation Engine containing:
                - finding_id: Source finding identifier
                - source_text: Original finding text
                - active_nodes: Currently active finding nodes
                - propagated_nodes: Pattern nodes created by propagation

        Returns:
            {
                "finding_id": "...",
                "hypotheses": [
                    {
                        "diagnosis_id": "UIP",
                        "label": "Идиопатический легочный фиброз",
                        "score": 0.85,
                        "normalized_score": 0.92,
                        "supporting_nodes": [...],
                        "opposing_nodes": [...],
                        "score_breakdown": [
                            {"source": "honeycombing", "relation": "supports", "contribution": 0.95}
                        ],
                        "reason": "Диагнозный узел получил активацию от..."
                    }
                ],
                "total_hypotheses": 3,
                "top_hypothesis": "UIP",
                "competing_hypotheses": ["NSIP", "fibrotic_ILD"]
            }
        """

        finding_id = propagation_result.get("finding_id", "unknown")
        active_nodes = propagation_result.get("active_nodes", {})
        propagated_nodes = propagation_result.get("propagated_nodes", {})

        # Combine active and propagated nodes for scoring
        all_active_nodes = {**active_nodes, **propagated_nodes}

        # Score each diagnosis node
        diagnosis_scores = {}
        score_details = {}  # For detailed breakdown

        for diagnosis_id, diagnosis_data in self.diagnosis_nodes.items():
            score, breakdown, supporting, opposing = self._calculate_diagnosis_score(
                diagnosis_id,
                all_active_nodes
            )

            if score > 0.0:  # Only include hypotheses with positive score
                diagnosis_scores[diagnosis_id] = score
                score_details[diagnosis_id] = {
                    "breakdown": breakdown,
                    "supporting_nodes": supporting,
                    "opposing_nodes": opposing
                }

        # Normalize scores
        if diagnosis_scores:
            max_score = max(diagnosis_scores.values())
            normalized_scores = {
                diag_id: score / max_score
                for diag_id, score in diagnosis_scores.items()
            }
        else:
            normalized_scores = {}

        # Build hypothesis list
        hypotheses = []
        for diagnosis_id in sorted(diagnosis_scores.keys(),
                                   key=lambda x: diagnosis_scores[x],
                                   reverse=True):
            diagnosis_data = self.diagnosis_nodes[diagnosis_id]
            breakdown = score_details[diagnosis_id]["breakdown"]

            hypothesis = {
                "diagnosis_id": diagnosis_id,
                "label": diagnosis_data.get("clinical_term", diagnosis_id),
                "score": diagnosis_scores[diagnosis_id],
                "normalized_score": normalized_scores[diagnosis_id],
                "supporting_nodes": score_details[diagnosis_id]["supporting_nodes"],
                "opposing_nodes": score_details[diagnosis_id]["opposing_nodes"],
                "score_breakdown": breakdown,
                "reason": self._build_reason(diagnosis_id, breakdown)
            }
            hypotheses.append(hypothesis)

        return {
            "finding_id": finding_id,
            "hypotheses": hypotheses,
            "total_hypotheses": len(hypotheses),
            "top_hypothesis": hypotheses[0]["diagnosis_id"] if hypotheses else None,
            "competing_hypotheses": [h["diagnosis_id"] for h in hypotheses[:3]]
        }

    def _calculate_diagnosis_score(
        self,
        diagnosis_id: str,
        all_active_nodes: Dict[str, Any]
    ) -> Tuple[float, List[Dict], List[str], List[str]]:
        """Calculate network score for a diagnosis node.

        Args:
            diagnosis_id: The diagnosis to score
            all_active_nodes: Combined active + propagated nodes

        Returns:
            (score, breakdown, supporting_node_ids, opposing_node_ids)
        """

        score = 0.0
        breakdown = []
        supporting_nodes = []
        opposing_nodes = []

        # Get all incoming edges to this diagnosis
        edges = self.diagnosis_edges.get(diagnosis_id, [])

        for edge in edges:
            source_node_id = edge.get('from')
            relation = edge.get('relation', 'supports')
            weight = edge.get('weight', 0.7)  # Default weight if not specified

            # Check if source node is active
            if source_node_id in all_active_nodes:
                source_node = all_active_nodes[source_node_id]
                node_activation = source_node.get('activation', 1.0)

                if relation == 'supports':
                    # Positive signal: score += weight × activation
                    contribution = weight * node_activation
                    score += contribution
                    supporting_nodes.append(source_node_id)
                    breakdown.append({
                        "source": source_node_id,
                        "relation": "supports",
                        "weight": weight,
                        "activation": node_activation,
                        "contribution": contribution
                    })

                elif relation == 'safety':
                    # Safety/exclusion edge: strong negative signal
                    # If safety node is present, reduce score significantly
                    penalty = weight * node_activation
                    score *= max(0.0, 1.0 - penalty)
                    opposing_nodes.append(source_node_id)
                    breakdown.append({
                        "source": source_node_id,
                        "relation": "safety",
                        "weight": weight,
                        "activation": node_activation,
                        "effect": "penalty"
                    })

        return score, breakdown, supporting_nodes, opposing_nodes

    def _build_reason(self, diagnosis_id: str, breakdown: List[Dict]) -> str:
        """Build human-readable reason for diagnosis score.

        Args:
            diagnosis_id: The diagnosis
            breakdown: Score breakdown details

        Returns:
            Human-readable explanation
        """
        if not breakdown:
            return f"Диагнозный узел {diagnosis_id} не получил активации."

        supporting = [b for b in breakdown if b.get('relation') == 'supports']
        opposing = [b for b in breakdown if b.get('relation') == 'safety']

        reason_parts = [f"Диагнозный узел {diagnosis_id}:"]

        if supporting:
            support_strs = [f"{b['source']} (+{b['contribution']:.2f})" for b in supporting]
            reason_parts.append(f"  Поддержано: {', '.join(support_strs)}")

        if opposing:
            oppose_strs = [b['source'] for b in opposing]
            reason_parts.append(f"  Исключено: {', '.join(oppose_strs)}")

        return "; ".join(reason_parts)


# Module-level convenience function
def generate_hypotheses(propagation_result: Dict[str, Any]) -> Dict[str, Any]:
    """Convenience function to generate hypotheses.

    Args:
        propagation_result: Result from Propagation Engine

    Returns:
        Hypotheses with competing diagnoses
    """
    engine = HypothesisEngine()
    return engine.generate_hypotheses(propagation_result)
