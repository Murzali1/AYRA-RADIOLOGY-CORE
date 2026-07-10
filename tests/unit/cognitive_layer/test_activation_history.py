"""
Unit tests for ActivationHistory
"""

import pytest
from src.core.cognitive_layer.types import (
    ActivationEvidence,
    ActivationEventType,
)
from src.core.cognitive_layer.activation_history import ActivationHistory


def test_create_history():
    """Test creating activation history"""
    history = ActivationHistory("test_case")
    assert history.case_id == "test_case"
    assert len(history.steps) == 0
    assert len(history.node_traces) == 0


def test_record_activation_event():
    """Test recording activation event"""
    history = ActivationHistory("test_case")

    evidence = ActivationEvidence(
        source_node_id="node_a",
        contribution=0.5,
        reason="SUPPORTS",
        iteration=1,
        event_type=ActivationEventType.PROPAGATION,
    )

    assert history.record_activation_event("node_b", evidence)
    trace = history.get_node_trace("node_b")
    assert len(trace) == 1
    assert trace[0].source_node_id == "node_a"
    assert trace[0].contribution == 0.5


def test_get_activation_path():
    """Test reconstruction of activation path"""
    history = ActivationHistory("test_case")

    # Build chain: input → question → answer → diagnosis
    history.record_activation_event(
        "question_node",
        ActivationEvidence(
            source_node_id="finding_node",
            contribution=0.6,
            iteration=1,
            event_type=ActivationEventType.PROPAGATION,
        ),
    )

    history.record_activation_event(
        "diagnosis_node",
        ActivationEvidence(
            source_node_id="question_node",
            contribution=0.7,
            iteration=2,
            event_type=ActivationEventType.PROPAGATION,
        ),
    )

    path = history.get_activation_path("diagnosis_node")
    assert "finding_node" in path
    assert "question_node" in path
    assert "diagnosis_node" in path
    assert path[-1] == "diagnosis_node"


def test_get_top_contributors():
    """Test getting most impactful sources"""
    history = ActivationHistory("test_case")

    # Add multiple sources with different contributions
    history.record_activation_event(
        "node_target",
        ActivationEvidence(contribution=0.1, reason="weak", iteration=1),
    )
    history.record_activation_event(
        "node_target",
        ActivationEvidence(contribution=0.9, reason="strong", iteration=2),
    )
    history.record_activation_event(
        "node_target",
        ActivationEvidence(contribution=0.3, reason="medium", iteration=3),
    )

    contributors = history.get_top_contributors("node_target", limit=2)
    assert len(contributors) == 2
    assert contributors[0].contribution == 0.9
    assert contributors[1].contribution == 0.3


def test_snapshot_recording():
    """Test snapshot recording"""
    history = ActivationHistory("test_case")

    snapshot1 = {"node_a": 0.5, "node_b": 0.7}
    history.record_snapshot(1, snapshot1)

    snapshot2 = {"node_a": 0.6, "node_b": 0.8}
    history.record_snapshot(2, snapshot2)

    assert history.get_iteration_snapshot(1) == snapshot1
    assert history.get_iteration_snapshot(2) == snapshot2


def test_stats():
    """Test history statistics"""
    history = ActivationHistory("test_case")

    history.record_activation_event(
        "node_a",
        ActivationEvidence(contribution=0.5, iteration=1),
    )
    history.record_activation_event(
        "node_b",
        ActivationEvidence(contribution=0.3, iteration=1),
    )

    stats = history.get_stats()
    assert stats["case_id"] == "test_case"
    assert stats["total_events"] == 2
    assert stats["active_nodes"] == 2
    assert "duration_seconds" in stats


def test_node_stats():
    """Test per-node statistics"""
    history = ActivationHistory("test_case")

    history.record_activation_event(
        "node",
        ActivationEvidence(contribution=0.5, iteration=1),
    )
    history.record_activation_event(
        "node",
        ActivationEvidence(contribution=-0.2, iteration=2),
    )

    node_stats = history.get_node_stats("node")
    assert node_stats["node_id"] == "node"
    assert node_stats["num_events"] == 2
    assert node_stats["total_excitation"] == 0.5
    assert node_stats["total_inhibition"] == 0.2


def test_max_events_limit():
    """Test that history respects max_events limit"""
    history = ActivationHistory("test_case", max_events=5)

    for i in range(10):
        recorded = history.record_activation_event(
            f"node_{i}",
            ActivationEvidence(contribution=0.1, iteration=i),
        )
        if i < 5:
            assert recorded
        else:
            assert not recorded

    stats = history.get_stats()
    assert stats["total_events"] == 5
    assert stats["at_capacity"]


def test_serialization():
    """Test serializing history to dict"""
    history = ActivationHistory("test_case")

    history.record_activation_event(
        "node",
        ActivationEvidence(
            source_node_id="source",
            contribution=0.5,
            reason="test",
            iteration=1,
        ),
    )

    data = history.to_dict()
    assert data["case_id"] == "test_case"
    assert "start_time" in data
    assert "node_traces" in data
    assert "node" in data["node_traces"]


def test_clear_history():
    """Test clearing history"""
    history = ActivationHistory("test_case")

    history.record_activation_event(
        "node",
        ActivationEvidence(contribution=0.5, iteration=1),
    )
    assert history.total_events > 0

    history.clear()
    assert history.total_events == 0
    assert len(history.steps) == 0
    assert len(history.node_traces) == 0
