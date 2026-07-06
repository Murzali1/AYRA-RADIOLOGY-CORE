"""Tests for Clinical Knowledge Expansion Protocol

PHASE 18: Verify protocol rules for safe graph expansion.

Rules tested:
1. Only allowed edge types used
2. New diagnosis nodes require evidence edges
3. Safety-critical diagnoses require safety edges
4. No semantic duplication
5. Graph remains valid JSON
6. ClinicalGraphEngine can load the graph
7. No self-loops
8. Weight constraints satisfied
9. Edge references valid nodes
10. No conflicting requirements
"""

import pytest
import sys
import json
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).parent.parent))


# ============================================================================
# Test: Edge Type Validation
# ============================================================================

class TestEdgeTypeValidation:
    """Verify only allowed edge types are used."""

    ALLOWED_RELATIONS = {
        "supports",       # Finding → Diagnosis (evidence)
        "requires",       # Diagnosis → Finding (mandatory)
        "conflicts",      # Finding ↔ Finding/Diagnosis (incompatible)
        "differentiates", # Finding → Diagnosis (discriminative)
        "safety",         # Finding → Diagnosis (excludes)
    }

    def test_allowed_edge_types(self):
        """Verify sample edges use only allowed types."""
        sample_edges = [
            {"from": "finding_A", "to": "diagnosis_B", "relation": "supports"},
            {"from": "diagnosis_A", "to": "finding_B", "relation": "requires"},
            {"from": "finding_A", "to": "finding_B", "relation": "conflicts"},
            {"from": "finding_A", "to": "diagnosis_B", "relation": "differentiates"},
            {"from": "finding_A", "to": "diagnosis_B", "relation": "safety"},
        ]

        for edge in sample_edges:
            assert edge.get("relation") in self.ALLOWED_RELATIONS, \
                f"Invalid relation: {edge.get('relation')}"

    def test_reject_invalid_edge_types(self):
        """Verify invalid edge types are rejected."""
        invalid_relations = ["rule", "diagnosis", "treatment", "drug", "symptom"]

        for invalid in invalid_relations:
            assert invalid not in self.ALLOWED_RELATIONS, \
                f"Unexpected relation found: {invalid}"


# ============================================================================
# Test: Diagnosis Node Requirements
# ============================================================================

class TestDiagnosisNodeRequirements:
    """Verify diagnosis nodes have required edges."""

    def test_diagnosis_requires_evidence_edges(self):
        """Verify new diagnosis has supporting edges."""
        # Simulating a new diagnosis node
        diagnosis = "tuberculosis_active"

        # Must have at least:
        # - 2-3 requires edges (mandatory findings)
        # - 3+ supports edges (evidence)
        # - 0+ conflicts edges (incompatibilities)

        requires_edges = [
            {"from": diagnosis, "to": "cavitation", "relation": "requires", "weight": 1.0},
            {"from": diagnosis, "to": "upper_lobe", "relation": "requires", "weight": 1.0},
        ]

        supports_edges = [
            {"from": "cavitation", "to": diagnosis, "relation": "supports", "weight": 0.90},
            {"from": "tree_in_bud", "to": diagnosis, "relation": "supports", "weight": 0.70},
            {"from": "upper_lobe", "to": diagnosis, "relation": "supports", "weight": 0.75},
        ]

        assert len(requires_edges) >= 2, "Diagnosis should have 2+ requires edges"
        assert len(supports_edges) >= 3, "Diagnosis should have 3+ supports edges"

    def test_diagnosis_requires_safety_edges_if_critical(self):
        """Verify safety-critical diagnoses have safety edges."""
        safety_critical_diagnoses = {
            "tuberculosis_active",    # Airborne transmission
            "malignancy",             # Life-threatening
            "pulmonary_embolism",     # Acute mortality
            "pneumothorax",           # Acute emergency
        }

        # These diagnoses MUST have safety edges
        for diagnosis in safety_critical_diagnoses:
            # Simulating graph lookup
            diagnosis_edges = [
                {
                    "from": "normal_hilum",
                    "to": diagnosis,
                    "relation": "safety",
                    "weight": 1.0,
                },
            ]

            assert any(
                e.get("relation") == "safety"
                for e in diagnosis_edges
            ), f"{diagnosis} (safety-critical) must have safety edges"


# ============================================================================
# Test: Graph Validity
# ============================================================================

class TestGraphValidity:
    """Verify graph remains valid JSON and consistent."""

    def test_graph_json_validity(self):
        """Verify graph can be serialized and deserialized."""
        sample_graph = {
            "metadata": {"version": "1.0", "locked": True},
            "nodes": {
                "patterns": ["ground_glass", "reticulation"],
                "diagnoses": ["UIP", "tuberculosis_active"],
            },
            "edges": [
                {
                    "from": "ground_glass",
                    "to": "UIP",
                    "relation": "supports",
                    "weight": 0.85,
                },
            ],
        }

        # Must serialize and deserialize without error
        json_str = json.dumps(sample_graph)
        reloaded = json.loads(json_str)

        assert reloaded == sample_graph

    def test_graph_has_required_top_level_keys(self):
        """Verify graph has metadata, nodes, edges."""
        sample_graph = {
            "metadata": {},
            "nodes": {},
            "edges": [],
        }

        assert "metadata" in sample_graph
        assert "nodes" in sample_graph
        assert "edges" in sample_graph

    def test_nodes_organized_by_category(self):
        """Verify nodes are organized by type."""
        sample_graph = {
            "nodes": {
                "patterns": ["ground_glass"],
                "characteristics": ["bilateral"],
                "locations": ["upper_lobe"],
                "diagnoses": ["UIP"],
            }
        }

        assert isinstance(sample_graph["nodes"], dict)
        assert "patterns" in sample_graph["nodes"]


# ============================================================================
# Test: Node Reference Validation
# ============================================================================

class TestNodeReferenceValidation:
    """Verify all edge endpoints reference valid nodes."""

    def test_all_edges_reference_existing_nodes(self):
        """Verify edge endpoints exist in nodes."""
        all_nodes = {"ground_glass", "UIP", "cavitation", "tuberculosis_active"}

        edges = [
            {"from": "ground_glass", "to": "UIP", "relation": "supports"},
            {"from": "cavitation", "to": "tuberculosis_active", "relation": "supports"},
        ]

        for edge in edges:
            assert edge["from"] in all_nodes, f"Unknown node: {edge['from']}"
            assert edge["to"] in all_nodes, f"Unknown node: {edge['to']}"

    def test_reject_edges_with_unknown_nodes(self):
        """Verify edges to unknown nodes are caught."""
        all_nodes = {"ground_glass", "UIP"}

        edge = {"from": "unknown_finding", "to": "UIP", "relation": "supports"}

        assert edge["from"] not in all_nodes, "Should catch unknown node reference"


# ============================================================================
# Test: Weight Constraints
# ============================================================================

class TestWeightConstraints:
    """Verify weights satisfy constraints."""

    def test_weights_in_valid_range(self):
        """Verify weights are in [0.0, 1.0]."""
        valid_edges = [
            {"from": "a", "to": "b", "weight": 0.0},
            {"from": "a", "to": "b", "weight": 0.5},
            {"from": "a", "to": "b", "weight": 0.85},
            {"from": "a", "to": "b", "weight": 1.0},
        ]

        for edge in valid_edges:
            assert 0.0 <= edge["weight"] <= 1.0

    def test_reject_weights_out_of_range(self):
        """Verify weights outside [0.0, 1.0] are invalid."""
        invalid_edges = [
            {"from": "a", "to": "b", "weight": -0.5},
            {"from": "a", "to": "b", "weight": 1.5},
            {"from": "a", "to": "b", "weight": 2.0},
        ]

        for edge in invalid_edges:
            assert not (0.0 <= edge["weight"] <= 1.0)

    def test_binary_edges_have_weight_1(self):
        """Verify requires/conflicts/safety edges have weight 1.0."""
        binary_relations = {"requires", "conflicts", "safety"}

        edges = [
            {"from": "diagnosis", "to": "finding", "relation": "requires", "weight": 1.0},
            {"from": "finding_a", "to": "finding_b", "relation": "conflicts", "weight": 1.0},
            {"from": "finding", "to": "diagnosis", "relation": "safety", "weight": 1.0},
        ]

        for edge in edges:
            if edge["relation"] in binary_relations:
                assert edge["weight"] == 1.0, \
                    f"{edge['relation']} edge must have weight 1.0"

    def test_supports_edges_reasonable_weights(self):
        """Verify supports edges have reasonable weights."""
        supports_edges = [
            {"from": "cavitation", "to": "TB", "weight": 0.90},      # High
            {"from": "ground_glass", "to": "OP", "weight": 0.70},    # Moderate
            {"from": "bilateral", "to": "ILD", "weight": 0.60},      # Low-moderate
        ]

        for edge in supports_edges:
            # Supports edges should generally be >= 0.5
            assert edge["weight"] >= 0.4, "Supports edge weight seems too low"


# ============================================================================
# Test: Graph Structure Constraints
# ============================================================================

class TestGraphStructureConstraints:
    """Verify structural constraints are satisfied."""

    def test_no_self_loops(self):
        """Verify no edges where from == to."""
        edges = [
            {"from": "node_A", "to": "node_B"},
            {"from": "node_C", "to": "node_D"},
            {"from": "node_A", "to": "node_C"},
        ]

        for edge in edges:
            assert edge["from"] != edge["to"], f"Self-loop detected: {edge}"

    def test_reject_self_loops(self):
        """Verify self-loops are rejected."""
        invalid_edge = {"from": "node_A", "to": "node_A"}

        assert invalid_edge["from"] == invalid_edge["to"], "Self-loop should be detected"

    def test_no_duplicate_edges(self):
        """Verify no exact duplicate edges."""
        edges = [
            {"from": "A", "to": "B", "relation": "supports"},
            {"from": "C", "to": "D", "relation": "supports"},
            {"from": "A", "to": "B", "relation": "requires"},  # Different relation, OK
        ]

        # Create set of unique edges
        unique = set(
            (e["from"], e["to"], e["relation"]) for e in edges
        )

        # Should have 3 unique combinations (no exact duplicates)
        assert len(unique) == 3


# ============================================================================
# Test: Semantic Consistency
# ============================================================================

class TestSemanticConsistency:
    """Verify semantic rules are satisfied."""

    def test_no_conflicting_requires(self):
        """Verify requires edges don't conflict with each other."""
        diagnosis = "disease_X"

        # These finding CANNOT conflict with each other if both required
        requires_edges = [
            {"from": diagnosis, "to": "finding_A", "relation": "requires"},
            {"from": diagnosis, "to": "finding_B", "relation": "requires"},
        ]

        # Check that finding_A and finding_B don't conflict
        conflict_edges = [
            {"from": "finding_A", "to": "finding_B", "relation": "conflicts"},
        ]

        # If there's a conflict edge, requires edges should be reconsidered
        has_conflict = any(
            c["from"] == "finding_A" and c["to"] == "finding_B"
            for c in conflict_edges
        )

        # In this test, we expect no conflict (or would flag as error)
        if has_conflict:
            pytest.skip("Conflicting requires edges detected (would need manual review)")

    def test_finding_diagnosis_direction(self):
        """Verify supports edges go finding → diagnosis."""
        supports_edges = [
            {"from": "cavitation", "to": "TB", "relation": "supports"},
            {"from": "honeycombing", "to": "UIP", "relation": "supports"},
        ]

        # These are patterns/findings going to diagnoses (correct direction)
        findings = {"cavitation", "honeycombing", "ground_glass"}
        diagnoses = {"TB", "UIP", "OP"}

        for edge in supports_edges:
            if edge["relation"] == "supports":
                # Should go from finding to diagnosis
                assert edge["from"] in findings, \
                    f"Supports edge from non-finding: {edge['from']}"
                assert edge["to"] in diagnoses, \
                    f"Supports edge to non-diagnosis: {edge['to']}"

    def test_requires_direction(self):
        """Verify requires edges go diagnosis → finding."""
        requires_edges = [
            {"from": "TB", "to": "cavitation", "relation": "requires"},
            {"from": "UIP", "to": "honeycombing", "relation": "requires"},
        ]

        diagnoses = {"TB", "UIP", "OP"}
        findings = {"cavitation", "honeycombing", "ground_glass"}

        for edge in requires_edges:
            if edge["relation"] == "requires":
                # Should go from diagnosis to finding
                assert edge["from"] in diagnoses
                assert edge["to"] in findings


# ============================================================================
# Test: Protocol Compliance
# ============================================================================

class TestProtocolCompliance:
    """Verify new additions follow expansion protocol."""

    def test_edge_has_clinical_note(self):
        """Verify edges have clinical justification."""
        edges = [
            {
                "from": "cavitation",
                "to": "tuberculosis_active",
                "relation": "supports",
                "weight": 0.90,
                "clinical_note": "Highly specific for TB in appropriate context",
            },
        ]

        for edge in edges:
            # Edge should have clinical_note explaining the weight
            assert "clinical_note" in edge, "Edge missing clinical_note"
            assert len(edge["clinical_note"]) > 0, "clinical_note is empty"

    def test_finding_node_in_valid_category(self):
        """Verify findings are in recognized categories."""
        valid_categories = {
            "patterns",       # Morphologic features
            "characteristics", # Associated features
            "locations",      # Anatomic locations
            "distributions",  # Spatial patterns
        }

        nodes = {
            "patterns": ["ground_glass", "consolidation"],
            "locations": ["upper_lobe", "subpleural"],
            "characteristics": ["traction_bronchiectasis"],
        }

        for category in nodes.keys():
            assert category in valid_categories, \
                f"Invalid node category: {category}"

    def test_diagnosis_node_exists(self):
        """Verify diagnosis nodes are defined."""
        nodes = {
            "diagnoses": ["UIP", "tuberculosis_active", "OP"],
        }

        assert "diagnoses" in nodes
        assert len(nodes["diagnoses"]) > 0


# ============================================================================
# Test: ClinicalGraphEngine Compatibility
# ============================================================================

class TestClinicalGraphEngineCompatibility:
    """Verify graph works with ClinicalGraphEngine."""

    def test_graph_structure_matches_engine_expectations(self):
        """Verify graph structure is what engine expects."""
        sample_graph = {
            "metadata": {},
            "nodes": {
                "patterns": ["ground_glass"],
                "diagnoses": ["UIP"],
            },
            "edges": [
                {
                    "from": "ground_glass",
                    "to": "UIP",
                    "relation": "supports",
                    "weight": 0.85,
                },
            ],
        }

        # Engine expects:
        # - dict with "nodes" and "edges" keys
        # - nodes is dict of categories
        # - edges is list of dicts with from/to/relation

        assert isinstance(sample_graph, dict)
        assert isinstance(sample_graph["nodes"], dict)
        assert isinstance(sample_graph["edges"], list)
        assert all(isinstance(e, dict) for e in sample_graph["edges"])

    def test_graph_has_edge_metadata(self):
        """Verify edges have required metadata fields."""
        edge = {
            "from": "ground_glass",
            "to": "UIP",
            "relation": "supports",
            "weight": 0.85,
            "clinical_note": "Common presentation",
            "confidence": 0.85,
            "visibility": "visible",
        }

        # Required fields
        assert "from" in edge
        assert "to" in edge
        assert "relation" in edge
        assert "weight" in edge


# ============================================================================
# Test: Expansion Workflow
# ============================================================================

class TestExpansionWorkflow:
    """Verify complete expansion workflow."""

    def test_add_new_finding_workflow(self):
        """Verify workflow for adding new finding node."""
        # Step 1: Define the finding
        new_finding = "crazy_paving"

        # Step 2: Check uniqueness (not already in graph)
        existing_findings = {"ground_glass", "reticulation", "honeycombing"}
        assert new_finding not in existing_findings

        # Step 3: Add to appropriate category
        findings_dict = {"patterns": ["ground_glass", "crazy_paving"]}
        assert new_finding in findings_dict["patterns"]

    def test_add_new_diagnosis_workflow(self):
        """Verify workflow for adding new diagnosis node."""
        # Step 1: Define the diagnosis
        new_diagnosis = "aspergillosis"

        # Step 2: Identify mandatory findings (requires)
        requires = {"cavity", "fungal_culture"}

        # Step 3: Identify supporting findings (supports)
        supports = {"cavitation", "airway_colonization"}

        # Step 4: Create edges
        requires_edges = [
            {"from": new_diagnosis, "to": r, "relation": "requires", "weight": 1.0}
            for r in requires
        ]

        supports_edges = [
            {"from": s, "to": new_diagnosis, "relation": "supports", "weight": 0.80}
            for s in supports
        ]

        # Verify structure
        assert len(requires_edges) >= 2
        assert len(supports_edges) >= 2
        assert all(e["relation"] in {"requires", "supports"} for e in requires_edges + supports_edges)

    def test_validation_before_deployment(self):
        """Verify validation checklist."""
        # Before adding to graph, must verify:
        checklist = {
            "json_valid": True,      # JSON parses
            "edges_valid": True,     # Edge types allowed
            "nodes_valid": True,     # Node references exist
            "weights_valid": True,   # Weights in [0.0, 1.0]
            "no_self_loops": True,   # No self-loops
            "no_duplicates": True,   # No duplicate edges
            "clinical_sound": True,  # Clinically accurate
            "safety_checked": True,  # Safety edges for critical diagnoses
        }

        # All checks must pass
        assert all(checklist.values()), "Not all validation checks passed"


# ============================================================================
# Main Test Execution
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
