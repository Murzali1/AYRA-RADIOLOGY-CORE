#!/usr/bin/env python3
"""
TASK 48A: Closed Loop Circuit Test
Tests the new air_bronchogram_question closed loop with three cases:
CASE A: consolidation → YES
CASE B: consolidation → NO
CASE C: consolidation → UNCERTAIN
"""

import sys
sys.path.insert(0, 'src')

from core.graph_activation.graph_state import GraphState
from core.graph_activation.universal_graph_engine import UniversalGraphTickEngine
from core.graph_activation.graph_reasoning_reader import GraphReasoningReader
import json

print("=" * 80)
print("TASK 48A: CLOSED LOOP CIRCUIT TEST")
print("=" * 80)

def format_activation(value):
    """Format activation value with color"""
    if value < 0.3:
        return f"  {value:.4f} (LOW)"
    elif value < 0.6:
        return f"  {value:.4f} (MEDIUM)"
    else:
        return f"  {value:.4f} (HIGH)"

def print_case_header(case_name, description):
    print(f"\n{'=' * 80}")
    print(f"CASE {case_name}: {description}")
    print('=' * 80)

def print_diagnosis_state(state, label):
    print(f"\n{label}:")
    for diag in state.diagnoses[:3]:
        print(f"  {diag.diagnosis_id:25s}{format_activation(diag.activation)}")

def print_discriminators(state, label):
    print(f"\n{label} (top-3):")
    for q in state.unanswered_discriminators[:3]:
        print(f"  {q.question_node_id:25s}{format_activation(q.current_activation)} (rank: {q.rank_among_unanswered})")

# ===== CASE A: YES =====
print_case_header("A", "consolidation → YES")

# Initialize
graph_a = GraphState()
engine_a = UniversalGraphTickEngine(graph_a)
reader_a = GraphReasoningReader(graph_a, engine_a)

# Inject finding
engine_a.inject_finding("consolidation", True)
engine_a.run_to_convergence()
state_a_before = reader_a.read_complete_state()

print(f"\nInitial state (after consolidation):")
print(f"  Convergence: {state_a_before.tick_count} ticks (final_delta: {state_a_before.final_delta:.6f})")
print_diagnosis_state(state_a_before, "Diagnoses BEFORE answer")
print_discriminators(state_a_before, "Next questions BEFORE answer")

# Answer YES to air_bronchogram_question
engine_a.inject_evidence("air_bronchogram", "YES")
engine_a.run_to_convergence()
state_a_after = reader_a.read_complete_state()

print(f"\nAfter YES to air_bronchogram_question:")
print(f"  Convergence: {state_a_after.tick_count} ticks (delta: {state_a_after.final_delta:.6f})")
print_diagnosis_state(state_a_after, "Diagnoses AFTER answer")
print_discriminators(state_a_after, "Next questions AFTER answer")

# Calculate delta
print("\nDelta (change in activation):")
for i, diag_before in enumerate(state_a_before.diagnoses[:3]):
    diag_after = state_a_after.diagnoses[i]
    delta = diag_after.activation - diag_before.activation
    direction = "↑" if delta > 0 else "↓" if delta < 0 else "→"
    print(f"  {diag_before.diagnosis_id:25s} {direction} {delta:+.4f}")

# Evidence state
print("\nEvidence state:")
print(f"  air_bronchogram_present:  {graph_a.activations['air_bronchogram_present'].activation:.4f}")
print(f"  air_bronchogram_absent:   {graph_a.activations['air_bronchogram_absent'].activation:.4f}")

# ===== CASE B: NO =====
print_case_header("B", "consolidation → NO")

# Initialize fresh graph
graph_b = GraphState()
engine_b = UniversalGraphTickEngine(graph_b)
reader_b = GraphReasoningReader(graph_b, engine_b)

# Inject finding
engine_b.inject_finding("consolidation", True)
engine_b.run_to_convergence()
state_b_before = reader_b.read_complete_state()

print(f"\nInitial state (after consolidation):")
print(f"  Convergence: {state_b_before.tick_count} ticks (delta: {state_b_before.final_delta:.6f})")
print_diagnosis_state(state_b_before, "Diagnoses BEFORE answer")
print_discriminators(state_b_before, "Next questions BEFORE answer")

# Answer NO to air_bronchogram_question
engine_b.inject_evidence("air_bronchogram", "NO")
engine_b.run_to_convergence()
state_b_after = reader_b.read_complete_state()

print(f"\nAfter NO to air_bronchogram_question:")
print(f"  Convergence: {state_b_after.tick_count} ticks (delta: {state_b_after.final_delta:.6f})")
print_diagnosis_state(state_b_after, "Diagnoses AFTER answer")
print_discriminators(state_b_after, "Next questions AFTER answer")

# Calculate delta
print("\nDelta (change in activation):")
for i, diag_before in enumerate(state_b_before.diagnoses[:3]):
    diag_after = state_b_after.diagnoses[i]
    delta = diag_after.activation - diag_before.activation
    direction = "↑" if delta > 0 else "↓" if delta < 0 else "→"
    print(f"  {diag_before.diagnosis_id:25s} {direction} {delta:+.4f}")

# Evidence state
print("\nEvidence state:")
print(f"  air_bronchogram_present:  {graph_b.activations['air_bronchogram_present'].activation:.4f}")
print(f"  air_bronchogram_absent:   {graph_b.activations['air_bronchogram_absent'].activation:.4f}")

# ===== CASE C: UNCERTAIN =====
print_case_header("C", "consolidation → UNCERTAIN")

# Initialize fresh graph
graph_c = GraphState()
engine_c = UniversalGraphTickEngine(graph_c)
reader_c = GraphReasoningReader(graph_c, engine_c)

# Inject finding
engine_c.inject_finding("consolidation", True)
engine_c.run_to_convergence()
state_c_before = reader_c.read_complete_state()

print(f"\nInitial state (after consolidation):")
print(f"  Convergence: {state_c_before.tick_count} ticks (delta: {state_c_before.final_delta:.6f})")
print_diagnosis_state(state_c_before, "Diagnoses BEFORE answer")
print_discriminators(state_c_before, "Next questions BEFORE answer")

# Answer UNCERTAIN to air_bronchogram_question
engine_c.inject_evidence("air_bronchogram", "UNCERTAIN")
engine_c.run_to_convergence()
state_c_after = reader_c.read_complete_state()

print(f"\nAfter UNCERTAIN to air_bronchogram_question:")
print(f"  Convergence: {state_c_after.tick_count} ticks (delta: {state_c_after.final_delta:.6f})")
print_diagnosis_state(state_c_after, "Diagnoses AFTER answer")
print_discriminators(state_c_after, "Next questions AFTER answer")

# Calculate delta (should be zero)
print("\nDelta (change in activation - should be ZERO):")
all_zero = True
for i, diag_before in enumerate(state_c_before.diagnoses[:3]):
    diag_after = state_c_after.diagnoses[i]
    delta = diag_after.activation - diag_before.activation
    direction = "↑" if delta > 0.001 else "↓" if delta < -0.001 else "→"
    if abs(delta) > 0.001:
        all_zero = False
    print(f"  {diag_before.diagnosis_id:25s} {direction} {delta:+.6f}")

# Evidence state (should be zero)
print("\nEvidence state (should be ZERO):")
print(f"  air_bronchogram_present:  {graph_c.activations['air_bronchogram_present'].activation:.4f}")
print(f"  air_bronchogram_absent:   {graph_c.activations['air_bronchogram_absent'].activation:.4f}")

# ===== COMPARATIVE ANALYSIS =====
print(f"\n{'=' * 80}")
print("COMPARATIVE ANALYSIS: YES vs NO")
print('=' * 80)

print("\nDiagnosis activation comparison (after answer):")
print(f"{'Diagnosis':<25} {'YES':<12} {'NO':<12} {'Difference':<12}")
print("-" * 61)

for i in range(3):
    diag_name = state_a_after.diagnoses[i].diagnosis_id
    yes_val = state_a_after.diagnoses[i].activation
    no_val = state_b_after.diagnoses[i].activation
    diff = yes_val - no_val

    print(f"{diag_name:<25} {yes_val:.4f}      {no_val:.4f}      {diff:+.4f}")

# ===== VERDICT =====
print(f"\n{'=' * 80}")
print("VERDICT")
print('=' * 80)

# Check all criteria
criteria = {
    "YES strengthens acute_infection": state_a_after.diagnoses[0].activation > state_a_before.diagnoses[0].activation,
    "YES strengthens organizing_pneumonia": state_a_after.diagnoses[1].activation > state_a_before.diagnoses[1].activation,
    "NO weakens acute_infection": state_b_after.diagnoses[0].activation < state_b_before.diagnoses[0].activation,
    "NO weakens organizing_pneumonia": state_b_after.diagnoses[1].activation < state_b_before.diagnoses[1].activation,
    "UNCERTAIN doesn't change diagnoses": all_zero,
    "YES and NO produce different results": (
        abs(state_a_after.diagnoses[0].activation - state_b_after.diagnoses[0].activation) > 0.05
    )
}

print()
for criterion, result in criteria.items():
    status = "✓ PASS" if result else "✗ FAIL"
    print(f"{status}: {criterion}")

all_pass = all(criteria.values())
print(f"\n{'=' * 80}")
if all_pass:
    print("✓✓✓ TASK 48A CLOSED LOOP: PASS")
else:
    print("✗✗✗ TASK 48A CLOSED LOOP: FAIL")
print('=' * 80)
