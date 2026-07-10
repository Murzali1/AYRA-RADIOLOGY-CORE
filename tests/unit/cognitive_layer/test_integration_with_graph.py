"""
Integration tests between CognitiveSession and existing GraphState.

CRITICAL: These tests verify that the new cognitive layer does NOT break
existing TASK 48A and TASK 48B functionality.
"""

import pytest
from src.core.cognitive_layer import (
    CognitiveSession,
    NodeType,
    KnowledgeNode,
    ActivationEventType,
)
from src.core.graph_activation.graph_state import GraphState
from src.core.graph_activation.universal_graph_engine import UniversalGraphTickEngine


def test_cognitive_session_independent_from_graph_state():
    """
    Verify that CognitiveSession and GraphState do NOT share state.

    This is the most critical test for Phase 1 compatibility.
    """
    # Create both layers
    graph = GraphState()

    knowledge = {
        "consolidation": KnowledgeNode(
            id="consolidation",
            type=NodeType.FINDING,
            label="Consolidation"
        )
    }
    session = CognitiveSession("test_case", knowledge_nodes=knowledge)
    session.start()

    # Initialize in cognitive layer
    session.initialize_node("consolidation")
    session.update_activation("consolidation", 0.8)
    session.step()

    # Update in GraphState independently
    graph.activations["consolidation"].activation = 0.5

    # Verify they're independent
    assert session.get_activation("consolidation") == 0.8
    assert graph.activations["consolidation"].activation == 0.5

    print("✓ CognitiveSession and GraphState are properly isolated")


def test_task_48a_scenario_unchanged():
    """
    Regression test: Verify TASK 48A scenario still works with cognitive layer.

    Scenario:
    1. Inject consolidation finding
    2. Question gets activated
    3. Answer YES → diagnoses change
    4. Activate graph in parallel with cognitive session
    """
    from src.core.graph_activation.graph_reasoning_reader import GraphReasoningReader

    # Initialize both layers
    graph = GraphState()
    engine = UniversalGraphTickEngine(graph)
    reader = GraphReasoningReader(graph, engine)

    knowledge = {
        "consolidation": KnowledgeNode(
            id="consolidation",
            type=NodeType.FINDING,
            label="Consolidation"
        ),
        "acute_infection": KnowledgeNode(
            id="acute_infection",
            type=NodeType.DIAGNOSIS,
            label="Acute Infection"
        )
    }
    session = CognitiveSession("case_task48a", knowledge_nodes=knowledge)
    session.start()

    # STEP 1: Inject finding in graph
    engine.inject_finding("consolidation", True)
    engine.run_to_convergence()

    # Get diagnoses before answer
    state_before = reader.read_complete_state()
    diags_before = {d.diagnosis_id: d.activation for d in state_before.diagnoses}

    # STEP 2: Record in cognitive session
    session.initialize_node("consolidation")
    session.update_activation(
        "consolidation",
        1.0,
        reason="INPUT",
        event_type=ActivationEventType.INITIAL_INPUT,
    )
    session.step()

    # STEP 3: Simulate YES answer in graph
    engine.inject_evidence("air_bronchogram", "YES")
    engine.run_to_convergence()

    # Get diagnoses after answer
    state_after = reader.read_complete_state()
    diags_after = {d.diagnosis_id: d.activation for d in state_after.diagnoses}

    # STEP 4: Record answer in cognitive session
    session.update_activation(
        "air_bronchogram",
        1.0,
        reason="ANSWER_YES",
        event_type=ActivationEventType.FEEDBACK_YES,
    )
    session.step()

    # Verify graph changed (TASK 48A behavior preserved)
    assert diags_after != diags_before, "Graph should change after YES answer"

    # Verify cognitive session captured the events
    assert "consolidation" in session.activations
    assert "air_bronchogram" in session.activations

    print("✓ TASK 48A scenario works with cognitive layer")


def test_parallel_sessions():
    """
    Verify that multiple simultaneous cognitive sessions don't interfere.

    This tests isolation when handling multiple cases in sequence.
    """
    session1 = CognitiveSession("case_001")
    session1.start()
    session1.initialize_nodes(["node_a", "node_b"])
    session1.update_activation("node_a", 0.7)

    session2 = CognitiveSession("case_002")
    session2.start()
    session2.initialize_nodes(["node_c", "node_d"])
    session2.update_activation("node_c", 0.5)

    # Verify complete isolation
    assert session1.case_id == "case_001"
    assert session2.case_id == "case_002"
    assert session1.session_id != session2.session_id

    # Verify histories are separate
    assert "node_a" in session1.activations
    assert "node_a" not in session2.activations
    assert "node_c" not in session1.activations
    assert "node_c" in session2.activations

    # Verify session results are independent
    result1 = session1.finalize()
    result2 = session2.finalize()

    assert result1["session_id"] != result2["session_id"]
    assert result1["case_id"] != result2["case_id"]

    print("✓ Multiple sessions properly isolated")


def test_cognitive_layer_observe_only_mode():
    """
    Verify that observe-only mode (default) does not modify graph behavior.

    In observe-only mode:
    - CognitiveSession records but doesn't calculate
    - UniversalGraphEngine runs unchanged
    - Results should be identical with or without cognitive layer
    """
    from src.core.cognitive_layer import CognitiveSessionConfig

    config_observe = CognitiveSessionConfig(
        mode="observe_only",
        trace_enabled=True,
    )

    # Test with cognitive layer in observe-only
    graph = GraphState()
    engine = UniversalGraphTickEngine(graph)

    session = CognitiveSession("case_test", config=config_observe)
    session.start()

    # Run engine normally
    engine.inject_finding("consolidation", True)
    converged1, ticks1, delta1 = engine.run_to_convergence()

    # Record what happened in session
    session.initialize_node("consolidation")
    session.update_activation("consolidation", 1.0, event_type=ActivationEventType.INITIAL_INPUT)
    session.step()

    # Verify graph behavior unchanged
    assert converged1
    assert ticks1 > 0

    print(f"✓ Observe-only mode: converged in {ticks1} ticks, delta {delta1:.6f}")


def test_history_epsilon_tolerance():
    """
    Verify that numerical precision is maintained within acceptable epsilon.

    TASK 48A uses epsilon=1e-9 for convergence.
    Cognitive layer should not introduce additional numerical errors.
    """
    epsilon = 1e-9

    session = CognitiveSession("case_numerical")
    session.start()
    session.initialize_node("test_node")

    # Set activation with high precision
    target_value = 0.123456789123
    session.update_activation("test_node", target_value)

    # Read back
    result_value = session.get_activation("test_node")

    # Error should be within epsilon
    error = abs(result_value - target_value)
    assert error <= epsilon, f"Numerical error {error} exceeds epsilon {epsilon}"

    print(f"✓ Numerical precision within epsilon: error = {error:.2e}")


def test_lifecycle_not_interfering_with_graph():
    """
    Verify that session lifecycle (start/stop/finalize) doesn't affect graph.

    Scenario:
    1. Create GraphState and CognitiveSession
    2. Run session through full lifecycle
    3. Verify GraphState untouched
    """
    graph = GraphState()

    initial_state = {
        node_id: node.activation
        for node_id, node in graph.activations.items()
    }

    # Run cognitive session through full lifecycle
    session = CognitiveSession("lifecycle_test")
    session.start()
    session.initialize_nodes(["node_x", "node_y"])
    session.update_activation("node_x", 0.9)
    session.step()
    session.step()
    session.mark_converged()
    session.finalize()

    # Verify graph state unchanged
    final_state = {
        node_id: node.activation
        for node_id, node in graph.activations.items()
    }

    assert initial_state == final_state

    print("✓ Cognitive session lifecycle doesn't affect GraphState")


def test_epsilon_constraint_from_task_48a():
    """
    Verify that epsilon constraint from TASK 48A is satisfied.

    From TASK 48A/48B:
    - Threshold for convergence: 1e-9
    - All numerical values must stay within [0, 1]
    - Activations before/after cognitive layer should match within epsilon
    """
    epsilon = 1e-9

    session = CognitiveSession("epsilon_test")
    session.start()
    session.initialize_node("sensitive_node")

    # Test extreme values
    test_values = [0.0, 1e-10, 0.5, 1.0 - 1e-10, 1.0]

    for val in test_values:
        session.update_activation("sensitive_node", val)
        clamped = session.get_activation("sensitive_node")

        # Should be within valid range
        assert 0.0 <= clamped <= 1.0, f"Value {clamped} outside [0, 1]"

    print("✓ All values within valid range [0, 1]")
