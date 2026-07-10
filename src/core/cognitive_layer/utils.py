"""
Utility functions for cognitive layer.
"""

from typing import Dict, List, Optional
from .types import (
    NodeActivationState,
    ActivationEventType,
)


def calculate_activation_delta(before: float, after: float) -> float:
    """Calculate change in activation"""
    return after - before


def calculate_net_contribution(state: NodeActivationState) -> float:
    """Calculate net contribution (excitation - inhibition)"""
    excitation = state.get_total_excitation()
    inhibition = state.get_total_inhibition()
    return excitation - inhibition


def get_activation_summary(
    activations: Dict[str, NodeActivationState],
    threshold: Optional[float] = None,
) -> Dict:
    """
    Get summary statistics about activation distribution.

    Args:
        activations: Map of node_id → NodeActivationState
        threshold: Optional activation threshold

    Returns:
        Dictionary with distribution stats
    """
    if not activations:
        return {
            "total_nodes": 0,
            "active_nodes": 0,
            "mean_activation": 0.0,
            "max_activation": 0.0,
            "min_activation": 0.0,
        }

    activations_list = [state.activation for state in activations.values()]
    active_count = sum(
        1 for state in activations.values()
        if (state.is_above_threshold if threshold is None else state.activation >= threshold)
    )

    return {
        "total_nodes": len(activations),
        "active_nodes": active_count,
        "mean_activation": sum(activations_list) / len(activations_list),
        "max_activation": max(activations_list),
        "min_activation": min(activations_list),
        "active_fraction": active_count / len(activations) if activations else 0.0,
    }


def get_node_type_counts(
    activations: Dict[str, NodeActivationState],
    node_types: Dict[str, str],
) -> Dict[str, int]:
    """
    Get count of active nodes per type.

    Args:
        activations: Map of node_id → NodeActivationState
        node_types: Map of node_id → type string

    Returns:
        Dictionary with type → count
    """
    counts = {}
    for node_id, state in activations.items():
        if state.is_above_threshold:
            node_type = node_types.get(node_id, "unknown")
            counts[node_type] = counts.get(node_type, 0) + 1
    return counts


def detect_anomalies(
    activations: Dict[str, NodeActivationState],
    threshold: float = 0.25,
) -> Dict[str, List[str]]:
    """
    Detect anomalies in activation pattern.

    Args:
        activations: Map of node_id → NodeActivationState
        threshold: Activation threshold

    Returns:
        Dictionary with anomaly type → node IDs
    """
    anomalies = {
        "oscillating": [],  # Rapid on/off oscillation
        "high_conflict": [],  # Strong excitation + inhibition
        "isolated": [],  # Active but no sources
    }

    for node_id, state in activations.items():
        # High conflict: many excitations AND many inhibitions
        if (
            state.get_total_excitation() > threshold
            and state.get_total_inhibition() > threshold
        ):
            anomalies["high_conflict"].append(node_id)

        # Isolated: active but no sources
        if state.is_above_threshold and len(state.activated_by) == 0:
            anomalies["isolated"].append(node_id)

    return {k: v for k, v in anomalies.items() if v}


def format_activation_trace(
    path: List[str],
    activations: Dict[str, NodeActivationState],
) -> str:
    """
    Format activation path for display.

    Args:
        path: List of node IDs in activation chain
        activations: Map of node_id → NodeActivationState

    Returns:
        Formatted string representation
    """
    parts = []
    for node_id in path:
        state = activations.get(node_id)
        if state:
            parts.append(f"{node_id}({state.activation:.2f})")
        else:
            parts.append(node_id)

    return " → ".join(parts)


def export_history_json(history_dict: Dict) -> str:
    """
    Export history to JSON-compatible format.

    Args:
        history_dict: Dictionary from ActivationHistory.to_dict()

    Returns:
        Formatted JSON string
    """
    import json
    return json.dumps(history_dict, indent=2, default=str)
