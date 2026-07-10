"""
Activation History

Records and traces activation changes for reasoning explanation.
"""

from typing import List, Dict, Optional
from datetime import datetime
from .types import (
    ActivationEvidence,
    ReasoningStep,
    ActivationEventType,
)


class ActivationHistory:
    """
    History of activation for a single cognitive session.

    Stores events and snapshots to explain WHY nodes were activated.
    Does NOT store full graph copies, only event records.
    """

    def __init__(self, case_id: str, max_events: int = 10000):
        self.case_id = case_id
        self.max_events = max_events

        # Event log
        self.steps: List[ReasoningStep] = []

        # Per-node activation traces
        self.node_traces: Dict[str, List[ActivationEvidence]] = {}

        # Snapshots at key iterations
        self.snapshots: Dict[int, Dict[str, float]] = {}

        # Timing
        self.start_time = datetime.now()
        self.total_events = 0

    def record_step(self, step: ReasoningStep) -> bool:
        """
        Record a reasoning step.

        Returns:
            True if recorded, False if history limit reached
        """
        if self.total_events >= self.max_events:
            return False

        self.steps.append(step)
        self.total_events += 1
        return True

    def record_activation_event(
        self,
        node_id: str,
        evidence: ActivationEvidence,
    ) -> bool:
        """
        Record activation evidence for a node.

        Returns:
            True if recorded, False if history limit reached
        """
        if self.total_events >= self.max_events:
            return False

        if node_id not in self.node_traces:
            self.node_traces[node_id] = []

        evidence.target_node_id = node_id
        self.node_traces[node_id].append(evidence)
        self.total_events += 1
        return True

    def record_snapshot(self, iteration: int, activations: Dict[str, float]):
        """
        Record snapshot of all node activations at an iteration.

        Only stores if not at event limit.
        """
        if self.total_events >= self.max_events:
            return

        self.snapshots[iteration] = activations.copy()

    def get_node_trace(self, node_id: str) -> List[ActivationEvidence]:
        """Get complete history of activation events for a node"""
        return self.node_traces.get(node_id, [])

    def get_activation_path(
        self,
        node_id: str,
        max_depth: int = 10,
    ) -> List[str]:
        """
        Get chain of source nodes that activated this node.

        Returns list of node IDs in order:
        [root_input, intermediate_1, intermediate_2, ..., target_node]

        Args:
            node_id: Target node
            max_depth: Maximum chain depth to follow

        Returns:
            List of node IDs forming activation path
        """
        path = [node_id]
        current = node_id
        depth = 0

        while depth < max_depth:
            trace = self.get_node_trace(current)
            if not trace:
                break

            # Find the most impactful evidence
            max_evidence = max(trace, key=lambda e: abs(e.contribution), default=None)
            if max_evidence and max_evidence.source_node_id:
                path.insert(0, max_evidence.source_node_id)
                current = max_evidence.source_node_id
                depth += 1
            else:
                break

        return path

    def get_top_contributors(
        self,
        node_id: str,
        limit: int = 5,
    ) -> List[ActivationEvidence]:
        """
        Get most impactful evidence for a node.

        Args:
            node_id: Target node
            limit: Maximum number to return

        Returns:
            Sorted list of evidence by contribution magnitude
        """
        trace = self.get_node_trace(node_id)
        if not trace:
            return []

        sorted_trace = sorted(
            trace,
            key=lambda e: abs(e.contribution),
            reverse=True
        )
        return sorted_trace[:limit]

    def get_iteration_snapshot(self, iteration: int) -> Optional[Dict[str, float]]:
        """Get snapshot of all activations at specific iteration"""
        return self.snapshots.get(iteration)

    def get_first_active_node(self) -> Optional[str]:
        """Get first node to be activated (for tracing input source)"""
        for node_id, traces in self.node_traces.items():
            for trace in traces:
                if trace.event_type == ActivationEventType.INITIAL_INPUT:
                    return node_id
        return None

    def get_stats(self) -> Dict:
        """Get statistics about this history"""
        return {
            "case_id": self.case_id,
            "total_events": self.total_events,
            "total_steps": len(self.steps),
            "active_nodes": len(self.node_traces),
            "snapshots": len(self.snapshots),
            "duration_seconds": (datetime.now() - self.start_time).total_seconds(),
            "max_events_limit": self.max_events,
            "at_capacity": self.total_events >= self.max_events,
        }

    def get_node_stats(self, node_id: str) -> Dict:
        """Get statistics about a node's activation"""
        trace = self.get_node_trace(node_id)
        if not trace:
            return {
                "node_id": node_id,
                "num_events": 0,
                "total_excitation": 0.0,
                "total_inhibition": 0.0,
            }

        excitation = sum(e.contribution for e in trace if e.contribution > 0)
        inhibition = sum(abs(e.contribution) for e in trace if e.contribution < 0)

        return {
            "node_id": node_id,
            "num_events": len(trace),
            "total_excitation": excitation,
            "total_inhibition": inhibition,
            "net_contribution": excitation - inhibition,
        }

    def to_dict(self) -> Dict:
        """Serialize history to dictionary"""
        return {
            "case_id": self.case_id,
            "start_time": self.start_time.isoformat(),
            "total_events": self.total_events,
            "steps": [s.to_dict() for s in self.steps],
            "node_traces": {
                node_id: [e.to_dict() for e in traces]
                for node_id, traces in self.node_traces.items()
            },
            "snapshots": self.snapshots,
            "stats": self.get_stats(),
        }

    def clear(self):
        """Clear all history (use after session completes)"""
        self.steps.clear()
        self.node_traces.clear()
        self.snapshots.clear()
        self.total_events = 0
