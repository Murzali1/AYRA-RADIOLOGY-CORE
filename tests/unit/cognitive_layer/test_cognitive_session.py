"""
Unit tests for CognitiveSession
"""

import pytest
from src.core.cognitive_layer.types import (
    NodeType,
    KnowledgeNode,
    SessionState,
    ActivationEventType,
    CognitiveSessionConfig,
)
from src.core.cognitive_layer.cognitive_session import CognitiveSession


def test_create_session():
    """Test creating cognitive session"""
    session = CognitiveSession("case_123")

    assert session.case_id == "case_123"
    assert session.session_id  # Should have UUID
    assert session.state == SessionState.CREATED
    assert session.iteration == 0
    assert len(session.activations) == 0


def test_session_start():
    """Test starting session"""
    session = CognitiveSession("case_123")

    assert session.start()
    assert session.state == SessionState.RUNNING

    # Can't start twice
    assert not session.start()


def test_initialize_single_node():
    """Test initializing a single node"""
    session = CognitiveSession("case_123")
    session.start()

    assert session.initialize_node("node_a")
    assert "node_a" in session.activations

    # Can't initialize twice
    assert not session.initialize_node("node_a")


def test_initialize_multiple_nodes():
    """Test initializing multiple nodes"""
    session = CognitiveSession("case_123")
    session.start()

    count = session.initialize_nodes(["node_a", "node_b", "node_c"])
    assert count == 3
    assert len(session.activations) == 3


def test_update_activation():
    """Test updating node activation"""
    session = CognitiveSession("case_123")
    session.start()
    session.initialize_node("node_a")

    # Update with excitatory signal
    assert session.update_activation(
        "node_a",
        0.7,
        reason="SUPPORTS",
        contribution=0.7,
        event_type=ActivationEventType.INITIAL_INPUT,
    )

    assert session.get_activation("node_a") == 0.7
    state = session.activations["node_a"]
    assert state.delta == 0.7
    assert len(state.activated_by) == 1


def test_activation_clamping():
    """Test that activation is clamped to [0, 1]"""
    session = CognitiveSession("case_123")
    session.start()
    session.initialize_node("node")

    session.update_activation("node", 1.5)
    assert session.get_activation("node") == 1.0

    session.update_activation("node", -0.5)
    assert session.get_activation("node") == 0.0


def test_threshold_crossing():
    """Test threshold detection"""
    knowledge = {
        "node": KnowledgeNode(
            id="node",
            type=NodeType.DIAGNOSIS,
            label="Test Node",
            threshold=0.3,
        )
    }
    session = CognitiveSession("case_123", knowledge_nodes=knowledge)
    session.start()
    session.initialize_node("node")

    # Below threshold
    session.update_activation("node", 0.2)
    session.step()
    assert not session.activations["node"].is_above_threshold

    # Above threshold
    session.update_activation("node", 0.5)
    session.step()
    assert session.activations["node"].is_above_threshold


def test_get_active_nodes():
    """Test getting active nodes"""
    session = CognitiveSession("case_123")
    session.start()

    for node_id in ["node_a", "node_b", "node_c"]:
        session.initialize_node(node_id)

    session.update_activation("node_a", 0.5)
    session.update_activation("node_b", 0.1)  # Below default threshold
    session.update_activation("node_c", 0.7)
    session.step()

    active = session.get_active_nodes()
    assert "node_a" in active
    assert "node_c" in active
    assert "node_b" not in active  # Below threshold


def test_session_step():
    """Test session iteration tracking"""
    session = CognitiveSession("case_123")
    session.start()

    assert session.iteration == 0

    session.step()
    assert session.iteration == 1

    session.step()
    assert session.iteration == 2


def test_snapshot_at_interval():
    """Test that snapshots are recorded at configured interval"""
    config = CognitiveSessionConfig(snapshot_interval=2, trace_enabled=True)
    session = CognitiveSession("case_123", config=config)
    session.start()
    session.initialize_nodes(["node_a", "node_b"])

    session.update_activation("node_a", 0.5)
    session.update_activation("node_b", 0.3)

    # No snapshot yet
    assert len(session.history.snapshots) == 0

    session.step()  # iteration = 1
    assert len(session.history.snapshots) == 0

    session.step()  # iteration = 2
    assert len(session.history.snapshots) == 1
    assert 2 in session.history.snapshots


def test_max_iterations_convergence():
    """Test session marks converged at max iterations"""
    config = CognitiveSessionConfig(max_iterations=5)
    session = CognitiveSession("case_123", config=config)
    session.start()

    for _ in range(10):
        session.step()

    assert session.converged
    assert session.state == SessionState.CONVERGED
    assert session.iteration == 5


def test_finalize():
    """Test finalizing session"""
    session = CognitiveSession("case_123")
    session.start()
    session.initialize_nodes(["node_a", "node_b"])
    session.update_activation("node_a", 0.7)
    session.step()

    result = session.finalize()

    assert result["session_id"] == session.session_id
    assert result["case_id"] == "case_123"
    assert result["status"] == "completed"
    assert result["iterations"] == 1
    assert "active_nodes" in result
    assert "activations_snapshot" in result


def test_lifecycle():
    """Test complete session lifecycle"""
    session = CognitiveSession("case_123")
    assert session.state == SessionState.CREATED

    session.start()
    assert session.state == SessionState.RUNNING

    session.mark_converged(reason="test_convergence")
    assert session.state == SessionState.CONVERGED
    assert session.stop_reason == "test_convergence"

    # Finalize will reset the session if retain_completed_session is False
    config = CognitiveSessionConfig(retain_completed_session=True)
    session2 = CognitiveSession("case_124", config=config)
    session2.start()
    session2.mark_converged()
    result = session2.finalize()
    assert session2.state == SessionState.COMPLETED


def test_reset():
    """Test resetting session"""
    session = CognitiveSession("case_123")
    session.start()
    session.initialize_nodes(["node_a", "node_b"])
    session.update_activation("node_a", 0.7)
    session.step()

    assert session.iteration == 1
    assert len(session.activations) > 0

    session.reset()

    assert session.iteration == 0
    assert len(session.activations) == 0
    assert session.state == SessionState.CREATED


def test_get_activation_path():
    """Test getting activation path from history"""
    session = CognitiveSession("case_123")
    session.start()
    session.initialize_nodes(["finding", "question", "diagnosis"])

    session.update_activation(
        "question",
        0.6,
        source_node_id="finding",
        event_type=ActivationEventType.PROPAGATION,
    )
    session.update_activation(
        "diagnosis",
        0.5,
        source_node_id="question",
        event_type=ActivationEventType.PROPAGATION,
    )

    path = session.get_activation_path("diagnosis")
    assert "finding" in path
    assert "question" in path
    assert "diagnosis" in path


def test_session_stats():
    """Test session statistics"""
    session = CognitiveSession("case_123")
    session.start()
    session.initialize_nodes(["node_a", "node_b"])
    session.update_activation("node_a", 0.5)
    session.update_activation("node_b", 0.7)
    session.step()

    stats = session.get_session_stats()
    assert stats["session_id"] == session.session_id
    assert stats["case_id"] == "case_123"
    assert stats["iterations"] == 1
    assert stats["active_nodes"] == 2


def test_repr():
    """Test string representation"""
    session = CognitiveSession("case_123")
    repr_str = repr(session)

    assert "CognitiveSession" in repr_str
    assert "case_123" in repr_str
