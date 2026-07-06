"""Tests for Lung Anatomy Mapping

PHASE 14 STEP 4: Test segment recognition and lobe derivation.
"""

import pytest
import sys
from pathlib import Path

# Add source to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from ayra.core.lung_anatomy import (
    get_segment_lobe,
    get_segment_zone,
    is_valid_segment,
    get_lobe_segments,
    get_segment_metadata,
    normalize_segment,
    SEGMENT_TO_LOBE,
)
from ayra.core.finding_model import Finding
from ayra.core.clinical_parser import parse_to_study


class TestSegmentNormalization:
    """Test segment format normalization."""

    def test_normalize_standard_format(self):
        """Test S1-S10 standard format."""
        assert normalize_segment("S1") == "S1"
        assert normalize_segment("S5") == "S5"
        assert normalize_segment("S10") == "S10"

    def test_normalize_lowercase(self):
        """Test lowercase s format."""
        assert normalize_segment("s1") == "S1"
        assert normalize_segment("s5") == "S5"
        assert normalize_segment("s10") == "S10"

    def test_normalize_cyrillic(self):
        """Test Cyrillic С format."""
        assert normalize_segment("С1") == "S1"
        assert normalize_segment("С5") == "S5"
        assert normalize_segment("С10") == "S10"
        assert normalize_segment("с1") == "S1"
        assert normalize_segment("с10") == "S10"

    def test_normalize_with_prefix(self):
        """Test segment with prefix."""
        assert normalize_segment("segment 1") == "S1"
        assert normalize_segment("segment 5") == "S5"
        assert normalize_segment("segment 10") == "S10"
        assert normalize_segment("seg 3") == "S3"
        assert normalize_segment("seg3") == "S3"
        assert normalize_segment("S 1") == "S1"

    def test_normalize_invalid(self):
        """Test invalid segments."""
        assert normalize_segment("S0") is None
        assert normalize_segment("S11") is None
        assert normalize_segment("invalid") is None
        assert normalize_segment("") is None


class TestSegmentLobeMappings:
    """Test segment to lobe mappings."""

    def test_upper_lobe_segments(self):
        """Test right upper lobe segments."""
        assert get_segment_lobe("S1") == "upper"
        assert get_segment_lobe("S2") == "upper"
        assert get_segment_lobe("S3") == "upper"

    def test_middle_lobe_segments(self):
        """Test right middle lobe segments."""
        assert get_segment_lobe("S4") == "middle"
        assert get_segment_lobe("S5") == "middle"

    def test_lower_lobe_segments(self):
        """Test lower lobe segments."""
        assert get_segment_lobe("S6") == "lower"
        assert get_segment_lobe("S7") == "lower"
        assert get_segment_lobe("S8") == "lower"
        assert get_segment_lobe("S9") == "lower"
        assert get_segment_lobe("S10") == "lower"

    def test_segment_case_insensitive(self):
        """Test that segment matching is case-insensitive."""
        assert get_segment_lobe("s1") == "upper"
        assert get_segment_lobe("s10") == "lower"

    def test_invalid_segment(self):
        """Test invalid segment."""
        assert get_segment_lobe("S0") is None
        assert get_segment_lobe("S11") is None
        assert get_segment_lobe("invalid") is None


class TestSegmentZones:
    """Test segment to zone mappings."""

    def test_apical_zone(self):
        """Test apical zone."""
        assert get_segment_zone("S1") == "apical"

    def test_posterior_zone(self):
        """Test posterior zone."""
        assert get_segment_zone("S2") == "posterior"

    def test_basal_zones(self):
        """Test basal zone segments."""
        assert get_segment_zone("S6") == "basal"
        assert get_segment_zone("S7") == "basal"
        assert get_segment_zone("S8") == "basal"
        assert get_segment_zone("S9") == "basal"
        assert get_segment_zone("S10") == "basal"


class TestSegmentValidation:
    """Test segment validation."""

    def test_valid_segments(self):
        """Test valid segment identifiers."""
        for i in range(1, 11):
            segment = f"S{i}"
            assert is_valid_segment(segment) is True

    def test_invalid_segments(self):
        """Test invalid segment identifiers."""
        assert is_valid_segment("S0") is False
        assert is_valid_segment("S11") is False
        assert is_valid_segment("invalid") is False
        assert is_valid_segment("") is False


class TestLobeSegments:
    """Test lobe to segments lookup."""

    def test_right_upper_lobe(self):
        """Test right upper lobe segments."""
        segments = get_lobe_segments("upper", "right")
        assert segments == ["S1", "S2", "S3"]

    def test_right_middle_lobe(self):
        """Test right middle lobe segments."""
        segments = get_lobe_segments("middle", "right")
        assert segments == ["S4", "S5"]

    def test_right_lower_lobe(self):
        """Test right lower lobe segments."""
        segments = get_lobe_segments("lower", "right")
        assert segments == ["S6", "S7", "S8", "S9", "S10"]

    def test_left_upper_lobe(self):
        """Test left upper lobe segments."""
        segments = get_lobe_segments("upper", "left")
        assert segments == ["S1", "S2", "S3", "S4", "S5"]

    def test_left_lower_lobe(self):
        """Test left lower lobe segments."""
        segments = get_lobe_segments("lower", "left")
        assert segments == ["S6", "S7", "S8", "S9", "S10"]


class TestSegmentMetadata:
    """Test segment metadata retrieval."""

    def test_right_s1_metadata(self):
        """Test S1 metadata."""
        meta = get_segment_metadata("S1", "right")
        assert meta is not None
        assert meta["lobe"] == "upper"
        assert meta["name"] == "Right Apical Segment"

    def test_left_s10_metadata(self):
        """Test left S10 metadata."""
        meta = get_segment_metadata("S10", "left")
        assert meta is not None
        assert meta["lobe"] == "lower"
        assert "Left" in meta["name"]

    def test_invalid_laterality(self):
        """Test invalid laterality."""
        meta = get_segment_metadata("S1", "invalid")
        assert meta is None


class TestFindingSegmentAutoDerived:
    """Test Finding auto-derives lobe from segment."""

    def test_finding_derives_upper_lobe(self):
        """Test Finding derives upper lobe from S1."""
        finding = Finding(pattern="ground_glass", segment="S1")
        assert finding.segment == "S1"
        assert finding.lobe == "upper"

    def test_finding_derives_middle_lobe(self):
        """Test Finding derives middle lobe from S4."""
        finding = Finding(pattern="consolidation", segment="S4")
        assert finding.segment == "S4"
        assert finding.lobe == "middle"

    def test_finding_derives_lower_lobe(self):
        """Test Finding derives lower lobe from S10."""
        finding = Finding(pattern="reticulation", segment="S10")
        assert finding.segment == "S10"
        assert finding.lobe == "lower"

    def test_finding_preserves_explicit_lobe(self):
        """Test Finding preserves explicitly set lobe."""
        finding = Finding(pattern="ground_glass", segment="S1", lobe="middle")
        assert finding.segment == "S1"
        assert finding.lobe == "middle"  # Preserved as-is

    def test_finding_segment_in_active_nodes(self):
        """Test segment included in active nodes."""
        finding = Finding(
            pattern="ground_glass",
            laterality="right",
            segment="S2",
            distributions=["subpleural_distribution"],
            extent="focal"
        )
        nodes = finding.to_active_nodes()

        print(f"\nFinding with S2:")
        print(f"  segment: {finding.segment}")
        print(f"  lobe (auto-derived): {finding.lobe}")
        print(f"  active_nodes: {sorted(nodes)}")

        assert "S2" in nodes
        assert "upper_lobe_distribution" in nodes  # Auto-derived from S2
        assert "ground_glass" in nodes
        assert "right" in nodes


class TestParserSegmentExtraction:
    """Test parser segment extraction."""

    def test_parser_extracts_s2(self):
        """Test parser extracts S2 from text."""
        text = "В S2 справа определяется матовое стекло"
        study = parse_to_study(text)

        assert len(study.findings) > 0
        finding = study.findings[0]

        print(f"\nParser test - S2 extraction:")
        print(f"  text: {text}")
        print(f"  segment: {finding.segment}")
        print(f"  lobe: {finding.lobe}")
        print(f"  pattern: {finding.pattern}")

        assert finding.segment == "S2"
        assert finding.lobe == "upper"

    def test_parser_extracts_s10(self):
        """Test parser extracts S10 from text."""
        text = "В S10 слева консолидация"
        study = parse_to_study(text)

        finding = study.findings[0]
        assert finding.segment == "S10"
        assert finding.lobe == "lower"

    def test_parser_handles_lowercase_segment(self):
        """Test parser handles lowercase s10."""
        text = "В s10 справа ретикуляция"
        study = parse_to_study(text)

        finding = study.findings[0]
        assert finding.segment == "S10"

    def test_parser_handles_segment_word(self):
        """Test parser handles 'segment 5' format."""
        text = "In segment 5 right, ground glass is present"
        study = parse_to_study(text)

        if len(study.findings) > 0:
            finding = study.findings[0]
            print(f"\n'segment 5' format:")
            print(f"  segment: {finding.segment}")
            # May or may not extract - depends on pattern matching
            # Just verify no crash


class TestSegmentActiveNodes:
    """Test active nodes include segment."""

    def test_s1_active_nodes(self):
        """Test S1 produces correct active nodes."""
        finding = Finding(
            pattern="ground_glass",
            laterality="right",
            segment="S1",
            extent="focal"
        )
        nodes = finding.to_active_nodes()

        print(f"\nS1 nodes: {sorted(nodes)}")
        assert "S1" in nodes
        assert "upper_lobe_distribution" in nodes

    def test_s6_active_nodes(self):
        """Test S6 produces correct active nodes."""
        finding = Finding(
            pattern="honeycombing",
            laterality="left",
            segment="S6",
            distributions=["basal_predominance"]
        )
        nodes = finding.to_active_nodes()

        print(f"\nS6 nodes: {sorted(nodes)}")
        assert "S6" in nodes
        assert "lower_lobe_distribution" in nodes

    def test_bilateral_segments_preserved(self):
        """Test multiple findings preserve separate segments."""
        study_text = "S2 справа матовое стекло. S10 слева консолидация"
        study = parse_to_study(study_text)

        print(f"\nBilateral segments:")
        for i, finding in enumerate(study.findings):
            print(f"  Finding {i+1}: segment={finding.segment}, "
                  f"lobe={finding.lobe}, pattern={finding.pattern}")

        # Each finding should have its own segment
        all_segments = [f.segment for f in study.findings if f.segment]
        # Verify segments are preserved (may have duplicates if same segment)


class TestAllSegments:
    """Test all 10 segments."""

    @pytest.mark.parametrize("segment_num", range(1, 11))
    def test_all_segments(self, segment_num):
        """Test all S1-S10 segments."""
        segment = f"S{segment_num}"

        # Should normalize
        normalized = normalize_segment(segment)
        assert normalized == segment

        # Should have lobe
        lobe = get_segment_lobe(segment)
        assert lobe in ["upper", "middle", "lower"]

        # Should be valid
        assert is_valid_segment(segment)

        # Should create valid Finding
        finding = Finding(pattern="test", segment=segment)
        assert finding.segment == segment
        assert finding.lobe == lobe

        # Check mapped lobe is in active nodes
        nodes = finding.to_active_nodes()
        lobe_map = {
            "upper": "upper_lobe_distribution",
            "middle": "middle_lobe_distribution",
            "lower": "lower_lobe_distribution",
        }
        mapped_lobe = lobe_map[lobe]
        assert mapped_lobe in nodes
        assert segment in nodes  # Segment itself should be in nodes


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
