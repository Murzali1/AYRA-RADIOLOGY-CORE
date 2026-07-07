"""Tests for PHASE 22: Minimal OGK Diagnostic Graph Seed

Verify that the minimal graph is clinically useful, architecturally sound,
and compatible with AYRA phases 20-21.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest


class TestGraphLoading:
    """Test graph loads and parses correctly."""

    @pytest.fixture
    def graph(self):
        """Load the minimal graph."""
        with open(
            Path(__file__).parent.parent
            / "knowledge/graph/clinical_knowledge_graph.json"
        ) as f:
            return json.load(f)

    def test_graph_valid_json(self, graph):
        """Test graph is valid JSON."""
        assert isinstance(graph, dict)
        assert "metadata" in graph
        assert "nodes" in graph
        assert "edges" in graph

    def test_metadata_present(self, graph):
        """Test metadata is complete."""
        meta = graph["metadata"]
        assert meta["version"] == "1.0.0"
        assert meta["diagnoses_count"] == 12
        assert meta["nodes_count"] >= 35
        assert meta["edges_count"] >= 80


class TestDiagnoses:
    """Test all 12 diagnoses exist and are properly defined."""

    @pytest.fixture
    def graph(self):
        """Load the graph."""
        with open(
            Path(__file__).parent.parent
            / "knowledge/graph/clinical_knowledge_graph.json"
        ) as f:
            return json.load(f)

    def test_all_12_diagnoses_exist(self, graph):
        """Test all 12 diagnoses are defined."""
        expected_diagnoses = {
            "UIP",
            "NSIP",
            "organizing_pneumonia",
            "hypersensitivity_pneumonitis",
            "viral_pneumonia",
            "bacterial_pneumonia",
            "septic_embolic_pneumonia",
            "tuberculosis_active",
            "sarcoidosis",
            "pulmonary_edema_cardiogenic",
            "lung_cancer_primary",
            "pulmonary_metastases",
        }

        actual_diagnoses = set(graph["nodes"]["diagnoses"].keys())
        assert expected_diagnoses == actual_diagnoses

    def test_each_diagnosis_has_metadata(self, graph):
        """Test each diagnosis has required metadata."""
        for name, diag in graph["nodes"]["diagnoses"].items():
            assert "type" in diag
            assert diag["type"] == "diagnosis"
            assert "category" in diag
            assert "clinical_term" in diag

    def test_safety_critical_diagnoses_marked(self, graph):
        """Test safety-critical diagnoses are marked."""
        safety_critical = {
            "UIP",
            "tuberculosis_active",
            "septic_embolic_pneumonia",
            "lung_cancer_primary",
        }

        for name in safety_critical:
            diag = graph["nodes"]["diagnoses"][name]
            assert diag.get("safety_critical") == True


class TestEdges:
    """Test edges are properly defined."""

    @pytest.fixture
    def graph(self):
        """Load the graph."""
        with open(
            Path(__file__).parent.parent
            / "knowledge/graph/clinical_knowledge_graph.json"
        ) as f:
            return json.load(f)

    def test_all_edges_valid_types(self, graph):
        """Test only allowed edge types."""
        allowed_types = {"supports", "requires", "safety", "conflicts", "differentiates"}

        for edge in graph["edges"]:
            assert edge["relation"] in allowed_types

    def test_all_edges_have_weights(self, graph):
        """Test all edges have valid weights."""
        for edge in graph["edges"]:
            assert "weight" in edge
            assert 0.0 <= edge["weight"] <= 1.0

    def test_all_edges_have_clinical_notes(self, graph):
        """Test all edges have clinical justification."""
        for edge in graph["edges"]:
            assert "clinical_note" in edge
            assert len(edge["clinical_note"]) > 0

    def test_edges_reference_existing_nodes(self, graph):
        """Test all edges reference existing nodes."""
        all_nodes = set(graph["nodes"]["findings"].keys()) | set(
            graph["nodes"]["diagnoses"].keys()
        )

        for edge in graph["edges"]:
            assert edge["from"] in all_nodes, f"Unknown node: {edge['from']}"
            assert edge["to"] in all_nodes, f"Unknown node: {edge['to']}"


class TestDiagnosisEdges:
    """Test each diagnosis has sufficient edges."""

    @pytest.fixture
    def graph(self):
        """Load the graph."""
        with open(
            Path(__file__).parent.parent
            / "knowledge/graph/clinical_knowledge_graph.json"
        ) as f:
            return json.load(f)

    def test_each_diagnosis_has_support_edges(self, graph):
        """Test each diagnosis has at least 3 support edges."""
        diagnoses = set(graph["nodes"]["diagnoses"].keys())

        for diagnosis in diagnoses:
            support_edges = [
                e for e in graph["edges"]
                if e["to"] == diagnosis and e["relation"] == "supports"
            ]
            assert len(support_edges) >= 3, (
                f"{diagnosis} has only {len(support_edges)} support edges"
            )

    def test_safety_critical_have_safety_edges(self, graph):
        """Test safety-critical diagnoses have safety edges."""
        safety_critical = {
            "UIP",
            "tuberculosis_active",
            "septic_embolic_pneumonia",
            "lung_cancer_primary",
        }

        for diagnosis in safety_critical:
            safety_edges = [
                e for e in graph["edges"]
                if e["to"] == diagnosis and e["relation"] == "safety"
            ]
            assert len(safety_edges) >= 1, (
                f"Safety-critical {diagnosis} has no safety edges"
            )

    def test_no_duplicate_edges(self, graph):
        """Test no duplicate edges."""
        edge_set = set()

        for edge in graph["edges"]:
            key = (edge["from"], edge["to"], edge["relation"])
            assert key not in edge_set, f"Duplicate edge: {key}"
            edge_set.add(key)


class TestFindings:
    """Test finding nodes are properly defined."""

    @pytest.fixture
    def graph(self):
        """Load the graph."""
        with open(
            Path(__file__).parent.parent
            / "knowledge/graph/clinical_knowledge_graph.json"
        ) as f:
            return json.load(f)

    def test_findings_exist(self, graph):
        """Test findings are defined."""
        findings = graph["nodes"]["findings"]
        assert len(findings) >= 20

    def test_each_finding_has_metadata(self, graph):
        """Test each finding has required metadata."""
        for name, finding in graph["nodes"]["findings"].items():
            assert "type" in finding
            assert finding["type"] == "finding"
            assert "category" in finding
            assert "clinical_term" in finding


class TestSemanticUniqueness:
    """Test no duplicate semantic nodes."""

    @pytest.fixture
    def graph(self):
        """Load the graph."""
        with open(
            Path(__file__).parent.parent
            / "knowledge/graph/clinical_knowledge_graph.json"
        ) as f:
            return json.load(f)

    def test_no_semantic_duplicates_diagnoses(self, graph):
        """Test diagnoses don't have duplicate meanings."""
        # UIP, NSIP, TB are unique
        diagnoses = set(graph["nodes"]["diagnoses"].keys())
        clinical_terms = [
            graph["nodes"]["diagnoses"][d]["clinical_term"] for d in diagnoses
        ]

        assert len(clinical_terms) == len(set(clinical_terms))

    def test_no_semantic_duplicates_findings(self, graph):
        """Test findings don't have duplicate meanings."""
        findings = graph["nodes"]["findings"]
        clinical_terms = [
            findings[f]["clinical_term"] for f in findings
        ]

        assert len(clinical_terms) == len(set(clinical_terms))


class TestGraphStatistics:
    """Test graph statistics match expectations."""

    @pytest.fixture
    def graph(self):
        """Load the graph."""
        with open(
            Path(__file__).parent.parent
            / "knowledge/graph/clinical_knowledge_graph.json"
        ) as f:
            return json.load(f)

    def test_node_count(self, graph):
        """Test total node count."""
        findings = len(graph["nodes"]["findings"])
        diagnoses = len(graph["nodes"]["diagnoses"])
        total = findings + diagnoses

        assert diagnoses == 12
        assert findings >= 25
        assert total >= 37

    def test_edge_count(self, graph):
        """Test total edge count."""
        edges = graph["edges"]
        assert len(edges) >= 70  # 75 edges is sufficient for pilot
        assert len(edges) <= 120  # Reasonable limit

    def test_edge_distribution(self, graph):
        """Test edge types are well distributed."""
        support_edges = sum(
            1 for e in graph["edges"] if e["relation"] == "supports"
        )
        safety_edges = sum(
            1 for e in graph["edges"] if e["relation"] == "safety"
        )

        assert support_edges >= 40  # Majority should be support
        assert safety_edges >= 10  # Safety edges for critical diagnoses


class TestClinicalValidity:
    """Test graph is clinically sound."""

    @pytest.fixture
    def graph(self):
        """Load the graph."""
        with open(
            Path(__file__).parent.parent
            / "knowledge/graph/clinical_knowledge_graph.json"
        ) as f:
            return json.load(f)

    def test_uip_pattern(self, graph):
        """Test UIP diagnosis has correct pattern."""
        uip_edges = [
            e for e in graph["edges"] if e["to"] == "UIP"
        ]

        # UIP should have honeycombing support
        honeycomb_edges = [
            e for e in uip_edges
            if e["from"] == "honeycombing" and e["relation"] == "supports"
        ]
        assert len(honeycomb_edges) > 0

        # UIP should have safety against cavitation
        cavitation_safety = [
            e for e in uip_edges
            if e["from"] == "cavitation" and e["relation"] == "safety"
        ]
        assert len(cavitation_safety) > 0

    def test_tb_pattern(self, graph):
        """Test TB diagnosis has cavitation edge."""
        tb_edges = [
            e for e in graph["edges"]
            if e["to"] == "tuberculosis_active"
        ]

        cavitation_edges = [
            e for e in tb_edges
            if e["from"] == "cavitation" and e["relation"] == "supports"
        ]
        assert len(cavitation_edges) > 0
        assert cavitation_edges[0]["weight"] >= 0.90

    def test_sarcoidosis_pattern(self, graph):
        """Test sarcoidosis has lymphadenopathy edge."""
        sarc_edges = [
            e for e in graph["edges"]
            if e["to"] == "sarcoidosis"
        ]

        lymph_edges = [
            e for e in sarc_edges
            if e["from"] == "mediastinal_lymphadenopathy"
        ]
        assert len(lymph_edges) > 0


class TestGraphEngineCompatibility:
    """Test graph is compatible with AYRA phases."""

    @pytest.fixture
    def graph(self):
        """Load the graph."""
        with open(
            Path(__file__).parent.parent
            / "knowledge/graph/clinical_knowledge_graph.json"
        ) as f:
            return json.load(f)

    def test_edge_weight_constraints(self, graph):
        """Test edge weights follow protocol constraints."""
        for edge in graph["edges"]:
            if edge["relation"] in ["requires", "conflicts"]:
                assert edge["weight"] == 1.0, (
                    f"Binary edge {edge['from']} → {edge['to']} "
                    f"should have weight 1.0"
                )
            elif edge["relation"] == "safety":
                # Safety edges can be 0.5-1.0 (partial to absolute)
                assert 0.5 <= edge["weight"] <= 1.0
            elif edge["relation"] == "supports":
                assert 0.4 <= edge["weight"] <= 1.0

    def test_no_self_loops(self, graph):
        """Test no self-loop edges."""
        for edge in graph["edges"]:
            assert edge["from"] != edge["to"]


class TestIntegrationPhase20:
    """Test compatibility with Phase 20 (ReasoningExplainer)."""

    @pytest.fixture
    def graph(self):
        """Load the graph."""
        with open(
            Path(__file__).parent.parent
            / "knowledge/graph/clinical_knowledge_graph.json"
        ) as f:
            return json.load(f)

    def test_graph_has_active_diagnoses_structure(self, graph):
        """Test graph can supply active_diagnoses."""
        # ReasoningExplainer expects active_diagnoses dict
        diagnoses = graph["nodes"]["diagnoses"]
        assert len(diagnoses) == 12
        assert all("type" in d for d in diagnoses.values())

    def test_graph_has_evidence_gaps_structure(self, graph):
        """Test graph supports evidence_gaps concept."""
        # Evidence gaps are findings not yet evaluated
        findings = graph["nodes"]["findings"]
        assert len(findings) >= 25

        # Each diagnosis should have support edges to different findings
        for diag in graph["nodes"]["diagnoses"]:
            support_edges = [
                e for e in graph["edges"]
                if e["to"] == diag and e["relation"] == "supports"
            ]
            # Should have several possible evidence gaps
            assert len(support_edges) >= 3


class TestIntegrationPhase21:
    """Test compatibility with Phase 21 (AntiMissGuardian)."""

    @pytest.fixture
    def graph(self):
        """Load the graph."""
        with open(
            Path(__file__).parent.parent
            / "knowledge/graph/clinical_knowledge_graph.json"
        ) as f:
            return json.load(f)

    def test_findings_organized_by_category(self, graph):
        """Test findings are organized for Guardian analysis."""
        findings = graph["nodes"]["findings"]

        # Should have findings in different categories
        categories = set(f["category"] for f in findings.values())
        assert len(categories) >= 4

        # Should have parenchymal patterns
        assert any(f["category"] == "parenchymal_pattern" for f in findings.values())

        # Should have distribution findings
        assert any(f["category"] == "distribution" for f in findings.values())

        # Should have mediastinal/pleural findings
        assert any(
            f["category"] == "mediastinal_pleural" for f in findings.values()
        )

    def test_safety_critical_diagnoses_for_guardian(self, graph):
        """Test safety-critical diagnoses are marked."""
        diagnoses = graph["nodes"]["diagnoses"]
        safety_critical = [
            d for d in diagnoses if diagnoses[d].get("safety_critical")
        ]

        # Should have at least 3 safety-critical diagnoses
        assert len(safety_critical) >= 3


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
