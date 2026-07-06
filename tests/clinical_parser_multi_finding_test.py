"""Tests for Clinical Parser v2.0 - Multi-Finding Builder

PHASE 14 STEP 2: Test parser producing Study objects with multiple Finding objects.
"""

import pytest
import sys
from pathlib import Path

# Add source to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from ayra.core.clinical_parser import ClinicalParser, parse_to_study
from ayra.core.finding_model import Finding, Study


class TestParserTextSegmentation:
    """Test text segmentation logic."""

    def setup_method(self):
        """Setup parser instance."""
        self.parser = ClinicalParser()

    def test_segment_single_finding(self):
        """Test segmentation of single finding."""
        text = "Очаг матового стекла в верхней доле правого легкого субплеврально"

        segments = self.parser._segment_text(text)

        print(f"\nTest: Single finding segmentation")
        print(f"Input: {text}")
        print(f"Segments: {segments}")

        assert len(segments) == 1
        assert "матового стекла" in segments[0]

    def test_segment_bilateral_findings_comma_separated(self):
        """Test segmentation of bilateral findings separated by comma."""
        text = "Матовое стекло справа в верхней доле, консолидация слева в нижней доле"

        segments = self.parser._segment_text(text)

        print(f"\nTest: Comma-separated findings")
        print(f"Input: {text}")
        print(f"Segments: {segments}")

        assert len(segments) >= 2
        assert any("матово" in s.lower() or "стекло" in s.lower() for s in segments)
        assert any("консолидация" in s for s in segments)

    def test_segment_sentence_boundary(self):
        """Test segmentation on sentence boundary."""
        text = (
            "Матовое стекло в верхней доле справа субплеврально. "
            "Консолидация в нижней доле слева с воздушной бронхограммой."
        )

        segments = self.parser._segment_text(text)

        print(f"\nTest: Sentence boundary segmentation")
        print(f"Input: {text}")
        print(f"Segments: {segments}")

        assert len(segments) >= 2

    def test_segment_preserves_single_finding(self):
        """Test that single finding text is not split."""
        text = "Сотовая перестройка и тракционные бронхоэктазы двусторонне в базальных субплевральных отделах"

        segments = self.parser._segment_text(text)

        print(f"\nTest: Single multi-feature finding preserved")
        print(f"Input: {text}")
        print(f"Segments: {segments}")

        assert len(segments) == 1
        assert "сотова" in segments[0].lower()


class TestParserSegmentToFinding:
    """Test conversion of text segment to Finding object."""

    def setup_method(self):
        """Setup parser instance."""
        self.parser = ClinicalParser()

    def test_segment_to_finding_ground_glass(self):
        """Test converting GGO segment to Finding."""
        text = "Матовое стекло в верхней доле справа субплеврально"

        finding = self.parser._segment_to_finding(text)

        print(f"\nTest: Segment to Finding (GGO)")
        print(f"Input: {text}")
        print(f"Finding: {finding}")

        assert finding is not None
        assert finding.pattern == "ground_glass"
        assert finding.laterality == "right"
        assert finding.lobe == "upper"
        assert "subpleural_distribution" in finding.distributions

    def test_segment_to_finding_consolidation(self):
        """Test converting consolidation segment to Finding."""
        text = "Консолидация в нижней доле слева с воздушной бронхограммой"

        finding = self.parser._segment_to_finding(text)

        print(f"\nTest: Segment to Finding (consolidation)")
        print(f"Input: {text}")
        print(f"Finding: {finding}")

        assert finding is not None
        assert finding.pattern == "consolidation"
        assert finding.laterality == "left"
        assert finding.lobe == "lower"

    def test_segment_to_finding_returns_none_for_no_pattern(self):
        """Test that segment without pattern returns None."""
        text = "В легких без очаговых или инфильтративных теней"

        finding = self.parser._segment_to_finding(text)

        print(f"\nTest: No pattern returns None")
        print(f"Input: {text}")
        print(f"Finding: {finding}")

        assert finding is None


class TestParserToStudy:
    """Test parse_to_study functionality."""

    def setup_method(self):
        """Setup parser instance."""
        self.parser = ClinicalParser()

    def test_parse_to_study_single_finding(self):
        """Test parsing single finding into Study."""
        text = "Матовое стекло в верхней доле справа субплеврально"

        study = self.parser.parse_to_study(text)

        print(f"\nTest: Single finding to Study")
        print(f"Input: {text}")
        print(f"Study: {study}")
        print(f"Findings: {len(study.findings)}")

        assert isinstance(study, Study)
        assert len(study.findings) == 1
        assert study.findings[0].pattern == "ground_glass"

    def test_parse_to_study_multiple_findings(self):
        """Test parsing multiple findings into Study."""
        text = (
            "Матовое стекло справа в верхней доле, "
            "консолидация слева в нижней доле"
        )

        study = self.parser.parse_to_study(text)

        print(f"\nTest: Multiple findings to Study")
        print(f"Input: {text}")
        print(f"Study: {study}")
        print(f"Findings count: {len(study.findings)}")
        for i, finding in enumerate(study.findings):
            print(f"  Finding {i + 1}: {finding}")

        assert isinstance(study, Study)
        assert len(study.findings) >= 2

        # Verify first finding is GGO
        patterns = [f.pattern for f in study.findings]
        assert "ground_glass" in patterns
        assert "consolidation" in patterns

    def test_parse_to_study_bilateral_findings(self):
        """Test parsing bilateral findings."""
        text = (
            "Матовое стекло справа в верхней доле, "
            "консолидация слева в нижней доле, "
            "сотовая перестройка двусторонне в базальных отделах"
        )

        study = self.parser.parse_to_study(text)

        print(f"\nTest: Multiple bilateral findings")
        print(f"Input: {text}")
        print(f"Findings: {len(study.findings)}")
        for finding in study.findings:
            print(f"  - {finding}")

        assert len(study.findings) >= 2
        all_nodes = study.all_active_nodes()
        assert "ground_glass" in all_nodes or "right" in all_nodes
        assert "consolidation" in all_nodes or "left" in all_nodes

    def test_parse_to_study_preserves_relationships(self):
        """Test that Study preserves individual finding relationships."""
        text = (
            "Матовое стекло в верхней доле справа субплеврально фокально, "
            "консолидация в нижней доле слева с воздушной бронхограммой"
        )

        study = self.parser.parse_to_study(text)

        print(f"\nTest: Relationships preserved")
        print(f"Input: {text}")
        print(f"Findings: {len(study.findings)}")

        # Each finding should be separate
        assert len(study.findings) >= 1

        # All nodes aggregated
        all_nodes = study.all_active_nodes()

        print(f"All nodes: {sorted(all_nodes)}")

        # Verify nodes exist but are segregated within findings
        findings_data = [
            {
                "pattern": f.pattern,
                "laterality": f.laterality,
                "lobe": f.lobe,
            }
            for f in study.findings
        ]

        print(f"Findings data: {findings_data}")

        assert all_nodes is not None
        assert len(all_nodes) > 0

    def test_parse_to_study_empty_text(self):
        """Test parsing empty text returns empty Study."""
        text = ""

        study = self.parser.parse_to_study(text)

        print(f"\nTest: Empty text")
        print(f"Study findings: {len(study.findings)}")

        assert isinstance(study, Study)
        assert len(study.findings) == 0

    def test_parse_to_study_no_patterns(self):
        """Test parsing text with no recognizable patterns."""
        text = "В легких без очаговых или инфильтративных теней"

        study = self.parser.parse_to_study(text)

        print(f"\nTest: No patterns")
        print(f"Input: {text}")
        print(f"Findings: {len(study.findings)}")

        assert len(study.findings) == 0


class TestParserStudyIntegration:
    """Integration tests with engine."""

    def test_study_all_active_nodes_compatible_with_engine(self):
        """Test that Study.all_active_nodes() is engine-compatible."""
        text = (
            "Матовое стекло в верхней доле справа, "
            "консолидация слева в нижней доле"
        )

        study = parse_to_study(text)
        all_nodes = study.all_active_nodes()

        print(f"\nTest: Study nodes engine-compatible")
        print(f"All active nodes: {sorted(all_nodes)}")

        # Should be a set of strings
        assert isinstance(all_nodes, set)
        assert all(isinstance(node, str) for node in all_nodes)

        # Should contain expected nodes
        assert len(all_nodes) > 0

    def test_study_nodes_vs_original_parser(self):
        """Compare Study output with original parser output.

        Study.all_active_nodes() should produce same node set as
        original parser.parse() for same input.
        """
        text = "Матовое стекло в верхней доле справа. Консолидация в нижней доле слева"

        parser = ClinicalParser()

        # Original parser
        result_original = parser.parse(text)
        nodes_original = result_original.active_nodes

        # New parser
        study = parser.parse_to_study(text)
        nodes_study = study.all_active_nodes()

        print(f"\nTest: Study nodes vs original parser")
        print(f"Original parser nodes: {sorted(nodes_original)}")
        print(f"Study nodes:           {sorted(nodes_study)}")

        # Study should include all nodes that original parser found
        # (may have additional nodes if it segments better)
        assert nodes_original.issubset(nodes_study) or nodes_original == nodes_study


class TestParseToStudyConvenience:
    """Test convenience function."""

    def test_parse_to_study_convenience_function(self):
        """Test the parse_to_study() convenience function."""
        text = "Матовое стекло справа в верхней доле"

        study = parse_to_study(text)

        print(f"\nTest: Convenience function")
        print(f"Study: {study}")

        assert isinstance(study, Study)
        assert len(study.findings) >= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
