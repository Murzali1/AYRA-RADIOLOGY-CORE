"""Tests for Finding Model v1.0

PHASE 14 STEP 1: Test Finding and Study data structures.
"""

import pytest
import sys
from pathlib import Path

# Add source to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from ayra.core.finding_model import Finding, Study, create_finding, create_study


class TestFinding:
    """Test Finding dataclass."""

    def test_finding_basic_properties(self):
        """Test creating a basic finding."""
        finding = Finding(
            pattern="ground_glass",
            laterality="right",
            lobe="upper",
            extent="focal"
        )

        assert finding.pattern == "ground_glass"
        assert finding.laterality == "right"
        assert finding.lobe == "upper"
        assert finding.extent == "focal"
        assert finding.finding_id is not None

    def test_finding_to_active_nodes_ggo(self):
        """Test 1: Focal GGO right upper subpleural."""
        finding = Finding(
            pattern="ground_glass",
            laterality="right",
            lobe="upper",
            distributions=["subpleural_distribution"],
            extent="focal"
        )

        active_nodes = finding.to_active_nodes()
        expected = {
            "ground_glass",
            "right",
            "upper_lobe_distribution",
            "subpleural_distribution",
            "focal_distribution",
        }

        print(f"\nTest 1: Focal GGO")
        print(f"Pattern: {finding.pattern}")
        print(f"Location: {finding.laterality} {finding.lobe} lobe")
        print(f"Expected nodes: {sorted(expected)}")
        print(f"Actual nodes:   {sorted(active_nodes)}")

        assert active_nodes == expected

    def test_finding_to_active_nodes_consolidation(self):
        """Test 2: Consolidation left lower with air bronchogram."""
        finding = Finding(
            pattern="consolidation",
            laterality="left",
            lobe="lower",
            characteristics=["air_bronchogram"]
        )

        active_nodes = finding.to_active_nodes()
        expected = {
            "consolidation",
            "left",
            "lower_lobe_distribution",
            "air_bronchogram",
        }

        print(f"\nTest 2: Consolidation + air bronchogram")
        print(f"Pattern: {finding.pattern}")
        print(f"Location: {finding.laterality} {finding.lobe} lobe")
        print(f"Characteristics: {finding.characteristics}")
        print(f"Expected nodes: {sorted(expected)}")
        print(f"Actual nodes:   {sorted(active_nodes)}")

        assert active_nodes == expected

    def test_finding_with_multiple_distributions(self):
        """Test finding with multiple distribution markers."""
        finding = Finding(
            pattern="reticulation",
            laterality="bilateral",
            lobe="lower",
            distributions=["subpleural_distribution", "basal_predominance"],
            characteristics=["traction_bronchiectasis"]
        )

        active_nodes = finding.to_active_nodes()
        expected = {
            "reticulation",
            "bilateral",
            "lower_lobe_distribution",
            "subpleural_distribution",
            "basal_predominance",
            "traction_bronchiectasis",
        }

        print(f"\nTest 3: Multiple distributions")
        print(f"Pattern: {finding.pattern}")
        print(f"Distributions: {finding.distributions}")
        print(f"Expected nodes: {sorted(expected)}")
        print(f"Actual nodes:   {sorted(active_nodes)}")

        assert active_nodes == expected

    def test_finding_with_negations(self):
        """Test finding with negation markers."""
        finding = Finding(
            pattern="ground_glass",
            laterality="right",
            lobe="upper",
            negations=["no_consolidation", "no_cavitation"]
        )

        active_nodes = finding.to_active_nodes()

        print(f"\nTest 4: With negations")
        print(f"Pattern: {finding.pattern}")
        print(f"Negations: {finding.negations}")
        print(f"Active nodes: {sorted(active_nodes)}")

        assert "no_consolidation" in active_nodes
        assert "no_cavitation" in active_nodes

    def test_finding_to_dict(self):
        """Test Finding serialization to dict."""
        finding = Finding(
            pattern="consolidation",
            laterality="left",
            lobe="lower"
        )

        finding_dict = finding.to_dict()

        print(f"\nTest 5: Serialization")
        print(f"Finding dict keys: {list(finding_dict.keys())}")

        assert "finding_id" in finding_dict
        assert "pattern" in finding_dict
        assert "laterality" in finding_dict
        assert finding_dict["pattern"] == "consolidation"

    def test_lobe_mapping(self):
        """Test lobe to graph node mapping."""
        lobes = {
            "upper": "upper_lobe_distribution",
            "middle": "middle_lobe_distribution",
            "lower": "lower_lobe_distribution",
        }

        for lobe, expected_node in lobes.items():
            finding = Finding(pattern="test", lobe=lobe)
            nodes = finding.to_active_nodes()
            assert expected_node in nodes, f"Lobe {lobe} should map to {expected_node}"

        print(f"\nTest 6: Lobe mapping")
        print(f"Lobe mappings verified: {list(lobes.keys())}")

    def test_extent_mapping(self):
        """Test extent to graph node mapping."""
        extents = {
            "focal": "focal_distribution",
            "multifocal": "multifocal_distribution",
            "diffuse": "diffuse_distribution",
        }

        for extent, expected_node in extents.items():
            finding = Finding(pattern="test", extent=extent)
            nodes = finding.to_active_nodes()
            assert expected_node in nodes, f"Extent {extent} should map to {expected_node}"

        print(f"\nTest 7: Extent mapping")
        print(f"Extent mappings verified: {list(extents.keys())}")


class TestStudy:
    """Test Study dataclass."""

    def test_study_basic_properties(self):
        """Test creating a basic study."""
        study = Study()

        assert study.study_id is not None
        assert len(study.findings) == 0

    def test_study_add_finding(self):
        """Test adding findings to a study."""
        study = Study()

        finding1 = Finding(pattern="ground_glass", laterality="right")
        finding2 = Finding(pattern="consolidation", laterality="left")

        study.add_finding(finding1)
        study.add_finding(finding2)

        assert len(study.findings) == 2

    def test_study_get_finding(self):
        """Test retrieving a finding from a study."""
        study = Study()

        finding = Finding(pattern="ground_glass", finding_id="f123")
        study.add_finding(finding)

        retrieved = study.get_finding("f123")
        assert retrieved is not None
        assert retrieved.pattern == "ground_glass"

    def test_study_all_active_nodes_single_finding(self):
        """Test all_active_nodes with single finding."""
        study = Study()

        finding = Finding(
            pattern="ground_glass",
            laterality="right",
            lobe="upper",
            distributions=["subpleural_distribution"],
            extent="focal"
        )

        study.add_finding(finding)

        all_nodes = study.all_active_nodes()

        print(f"\nTest 8: Study single finding")
        print(f"Finding: {finding}")
        print(f"All active nodes: {sorted(all_nodes)}")

        assert "ground_glass" in all_nodes
        assert "right" in all_nodes
        assert "upper_lobe_distribution" in all_nodes

    def test_study_all_active_nodes_multiple_findings(self):
        """Test 3: Study with two findings."""
        study = Study()

        # Finding 1: Ground glass right upper subpleural
        finding1 = Finding(
            pattern="ground_glass",
            laterality="right",
            lobe="upper",
            distributions=["subpleural_distribution"],
            extent="focal"
        )

        # Finding 2: Consolidation left lower air bronchogram
        finding2 = Finding(
            pattern="consolidation",
            laterality="left",
            lobe="lower",
            characteristics=["air_bronchogram"]
        )

        study.add_finding(finding1)
        study.add_finding(finding2)

        all_nodes = study.all_active_nodes()

        print(f"\nTest 9: Study multiple findings")
        print(f"Finding 1: {finding1}")
        print(f"Finding 2: {finding2}")
        print(f"All active nodes: {sorted(all_nodes)}")

        # Verify Finding 1 nodes present
        assert "ground_glass" in all_nodes
        assert "right" in all_nodes
        assert "upper_lobe_distribution" in all_nodes
        assert "subpleural_distribution" in all_nodes
        assert "focal_distribution" in all_nodes

        # Verify Finding 2 nodes present
        assert "consolidation" in all_nodes
        assert "left" in all_nodes
        assert "lower_lobe_distribution" in all_nodes
        assert "air_bronchogram" in all_nodes

        # Verify relationships preserved within findings
        # (Finding 1 has "right" but Finding 2 has "left")
        assert all_nodes == {
            "ground_glass",
            "right",
            "upper_lobe_distribution",
            "subpleural_distribution",
            "focal_distribution",
            "consolidation",
            "left",
            "lower_lobe_distribution",
            "air_bronchogram",
        }

    def test_study_to_dict(self):
        """Test Study serialization to dict."""
        study = Study()

        finding = Finding(pattern="ground_glass", laterality="right")
        study.add_finding(finding)

        study_dict = study.to_dict()

        print(f"\nTest 10: Study serialization")
        print(f"Study dict keys: {list(study_dict.keys())}")

        assert "study_id" in study_dict
        assert "findings" in study_dict
        assert len(study_dict["findings"]) == 1


class TestConvenienceFunctions:
    """Test convenience creation functions."""

    def test_create_finding(self):
        """Test create_finding helper."""
        finding = create_finding(
            pattern="ground_glass",
            laterality="right",
            lobe="upper"
        )

        assert finding.pattern == "ground_glass"
        assert finding.laterality == "right"
        assert finding.lobe == "upper"

    def test_create_study(self):
        """Test create_study helper."""
        study = create_study()

        assert study.study_id is not None
        assert len(study.findings) == 0


class TestIntegrationWithEngine:
    """Integration tests (verify output format for engine)."""

    def test_finding_output_for_engine(self):
        """Test that finding.to_active_nodes() output is engine-compatible."""
        finding = Finding(
            pattern="honeycombing",
            laterality="bilateral",
            lobe="lower",
            distributions=["subpleural_distribution", "basal_predominance"],
            characteristics=["traction_bronchiectasis"],
            extent="diffuse"
        )

        active_nodes = finding.to_active_nodes()

        print(f"\nTest 11: Engine compatibility")
        print(f"Finding: {finding}")
        print(f"Active nodes for engine: {sorted(active_nodes)}")

        # Verify output is a set of strings
        assert isinstance(active_nodes, set)
        assert all(isinstance(node, str) for node in active_nodes)

        # Verify format (all should be graph node IDs)
        # This would be passed to: engine.select_next_question(current_findings=active_nodes)
        expected = {
            "honeycombing",
            "bilateral",
            "lower_lobe_distribution",
            "subpleural_distribution",
            "basal_predominance",
            "traction_bronchiectasis",
            "diffuse_distribution",
        }

        assert active_nodes == expected


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
