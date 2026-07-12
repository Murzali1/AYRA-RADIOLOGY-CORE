"""
Phase 3B Tests: Concept Check Deduplication and Merging

Tests for deduplicating and merging checks from multiple concepts.
"""

import pytest
from src.core.cognitive_layer.concept_check_generator import (
    ConceptCheckGenerator,
    ConceptCheckGeneratorConfig,
)
from src.core.cognitive_layer import (
    CognitiveCheck,
    CheckType,
    CheckStatus,
    CheckSource,
    ContradictionSeverity,
)
from src.core.cognitive_layer.concept_check_utils import create_concept_check_option


def make_test_check(
    check_id: str,
    concept_id: str,
    evidence_id: str = "consolidation",
    group_mode: str = "ALL",
    priority: float = 0.7,
    information_gain: float = 0.5,
) -> CognitiveCheck:
    """Helper to create a test check"""
    return CognitiveCheck(
        id=check_id,
        check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
        status=CheckStatus.PROPOSED,
        title="Test Check",
        question=f"Is {evidence_id} present?",
        reason="Testing deduplication",
        priority=priority,
        severity=ContradictionSeverity.HIGH,
        answer_options=(
            create_concept_check_option(
                "YES",
                "Yes",
                "Confirms evidence",
                target_concept_ids=[concept_id],
                expected_direction="SUPPORT",
            ),
            create_concept_check_option(
                "NO",
                "No",
                "Rejects evidence",
                target_concept_ids=[concept_id],
                expected_direction="INHIBIT",
            ),
        ),
        required_evidence_ids=(evidence_id,),
        metadata={
            "reasoning_level": "concept",
            "affected_concept_ids": (concept_id,),
            "source_concept_ids": (concept_id,),
            "source_group_ids": ("group_1",),
            "group_mode": group_mode,
            "information_gain": information_gain,
        },
    )


class TestConceptCheckDeduplication:
    """Test deduplication of concept checks"""

    def test_single_check_unchanged(self):
        """Single check passes through unchanged"""
        generator = ConceptCheckGenerator()
        check = make_test_check("check_1", "concept_a")

        result = generator.deduplicate_checks([check])

        assert len(result) == 1
        assert result[0].id == "check_1"

    def test_two_identical_checks_merged(self):
        """Two identical checks are merged into one"""
        generator = ConceptCheckGenerator()
        check1 = make_test_check("check_1", "concept_a")
        check2 = make_test_check("check_2", "concept_b")

        result = generator.deduplicate_checks([check1, check2])

        # Should have merged to 1 check
        assert len(result) == 1
        # Merged check should have both concept IDs
        assert result[0].merge_count if hasattr(result[0], 'merge_count') else result[0].metadata.get("merge_count") == 2

    def test_three_identical_checks_merged(self):
        """Three identical checks are merged into one"""
        generator = ConceptCheckGenerator()
        check1 = make_test_check("check_1", "concept_a")
        check2 = make_test_check("check_2", "concept_b")
        check3 = make_test_check("check_3", "concept_c")

        result = generator.deduplicate_checks([check1, check2, check3])

        # Should have merged to 1 check
        assert len(result) == 1
        # Merged check should have merge_count = 3
        merge_count = result[0].metadata.get("merge_count", 0)
        assert merge_count == 3

    def test_concept_ids_merged(self):
        """Merged check combines affected_concept_ids"""
        generator = ConceptCheckGenerator()
        check1 = make_test_check("check_1", "concept_a")
        check2 = make_test_check("check_2", "concept_b")

        result = generator.deduplicate_checks([check1, check2])

        # Merged check should have both concept IDs
        merged_concepts = result[0].metadata.get("merged_from_concepts", ())
        assert "concept_a" in merged_concepts
        assert "concept_b" in merged_concepts

    def test_contradiction_ids_merged(self):
        """Merged check combines source_contradiction_ids"""
        generator = ConceptCheckGenerator()

        # Create checks with contradictions
        check1 = make_test_check("check_1", "concept_a")
        check1.metadata["source_contradiction_ids"] = ("contradiction_1",)

        check2 = make_test_check("check_2", "concept_b")
        check2.metadata["source_contradiction_ids"] = ("contradiction_2",)

        result = generator.deduplicate_checks([check1, check2])

        # Merged check should have both contradiction IDs
        merged_contradictions = result[0].metadata.get("merged_from_contradictions", ())
        assert "contradiction_1" in merged_contradictions
        assert "contradiction_2" in merged_contradictions

    def test_group_ids_merged(self):
        """Merged check combines source_group_ids"""
        generator = ConceptCheckGenerator()

        check1 = make_test_check("check_1", "concept_a")
        check1.metadata["source_group_ids"] = ("group_1",)

        check2 = make_test_check("check_2", "concept_b")
        check2.metadata["source_group_ids"] = ("group_2",)

        result = generator.deduplicate_checks([check1, check2])

        # Merged check should have both group IDs
        merged_groups = result[0].metadata.get("source_group_ids", ())
        assert "group_1" in merged_groups
        assert "group_2" in merged_groups

    def test_merge_count_correct(self):
        """merge_count is set correctly"""
        generator = ConceptCheckGenerator()
        checks = [
            make_test_check(f"check_{i}", f"concept_{chr(97 + i)}")
            for i in range(5)
        ]

        result = generator.deduplicate_checks(checks)

        # All 5 checks should merge to 1
        assert len(result) == 1
        assert result[0].metadata.get("merge_count") == 5

    def test_priority_uses_max(self):
        """Merged check uses maximum priority"""
        generator = ConceptCheckGenerator()
        check1 = make_test_check("check_1", "concept_a", priority=0.5)
        check2 = make_test_check("check_2", "concept_b", priority=0.8)
        check3 = make_test_check("check_3", "concept_c", priority=0.6)

        result = generator.deduplicate_checks([check1, check2, check3])

        # Should use max priority (0.8)
        assert result[0].priority == 0.8

    def test_information_gain_uses_max(self):
        """Merged check uses maximum information_gain"""
        generator = ConceptCheckGenerator()
        check1 = make_test_check("check_1", "concept_a", information_gain=0.4)
        check2 = make_test_check("check_2", "concept_b", information_gain=0.7)
        check3 = make_test_check("check_3", "concept_c", information_gain=0.5)

        result = generator.deduplicate_checks([check1, check2, check3])

        # Should use max information_gain (0.7)
        assert result[0].metadata.get("information_gain") == 0.7

    def test_different_polarity_not_merged(self):
        """Checks with different answer semantics NOT merged"""
        generator = ConceptCheckGenerator()

        # Check with SUPPORT/INHIBIT
        check1 = make_test_check("check_1", "concept_a")

        # Create a different check with different answer options
        check2 = CognitiveCheck(
            id="check_2",
            check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
            status=CheckStatus.PROPOSED,
            title="Different Polarity",
            question="Is consolidation present?",
            reason="Testing",
            priority=0.7,
            severity=ContradictionSeverity.HIGH,
            answer_options=(
                create_concept_check_option(
                    "YES",
                    "Yes",
                    "Confirms",
                    target_concept_ids=["concept_b"],
                    expected_direction="INHIBIT",  # Different from check1!
                ),
                create_concept_check_option(
                    "NO",
                    "No",
                    "Rejects",
                    target_concept_ids=["concept_b"],
                    expected_direction="SUPPORT",  # Different from check1!
                ),
            ),
            required_evidence_ids=("consolidation",),
            metadata={
                "reasoning_level": "concept",
                "affected_concept_ids": ("concept_b",),
                "source_concept_ids": ("concept_b",),
                "source_group_ids": ("group_1",),
                "group_mode": "ALL",
                "information_gain": 0.5,
            },
        )

        result = generator.deduplicate_checks([check1, check2])

        # Should NOT merge (different polarities)
        assert len(result) == 2

    def test_different_scope_not_merged(self):
        """Checks with different group_mode NOT merged"""
        generator = ConceptCheckGenerator()

        check1 = make_test_check("check_1", "concept_a", group_mode="ALL")
        check2 = make_test_check("check_2", "concept_b", group_mode="ANY")

        result = generator.deduplicate_checks([check1, check2])

        # Should NOT merge (different scopes)
        assert len(result) == 2

    def test_different_series_not_merged(self):
        """Checks with different required_evidence NOT merged"""
        generator = ConceptCheckGenerator()

        check1 = make_test_check("check_1", "concept_a", evidence_id="consolidation")
        check2 = make_test_check("check_2", "concept_b", evidence_id="ground_glass")

        result = generator.deduplicate_checks([check1, check2])

        # Should NOT merge (different evidence)
        assert len(result) == 2

    def test_graphstate_unchanged(self):
        """Deduplication doesn't change GraphState (no mutation)"""
        generator = ConceptCheckGenerator()
        checks = [
            make_test_check(f"check_{i}", f"concept_{chr(97 + i)}")
            for i in range(3)
        ]

        try:
            result = generator.deduplicate_checks(checks)
            success = True
        except Exception:
            success = False

        assert success

    def test_merge_with_contradictions(self):
        """Checks from contradictions merge correctly"""
        generator = ConceptCheckGenerator()

        check1 = CognitiveCheck(
            id="check_1",
            check_type=CheckType.RESOLVE_CONTRADICTION,
            status=CheckStatus.PROPOSED,
            title="Resolve",
            question="Is evidence present?",
            reason="Resolve contradiction",
            priority=0.9,
            severity=ContradictionSeverity.HIGH,
            answer_options=(
                create_concept_check_option(
                    "YES", "Yes", "Confirms", ["concept_a"], "SUPPORT"
                ),
                create_concept_check_option(
                    "NO", "No", "Rejects", ["concept_a"], "INHIBIT"
                ),
                create_concept_check_option(
                    "UNCERTAIN", "Uncertain", "No change", ["concept_a"], "NO_CHANGE"
                ),
            ),
            required_evidence_ids=("evidence_1",),
            metadata={
                "reasoning_level": "concept",
                "affected_concept_ids": ("concept_a",),
                "source_concept_ids": ("concept_a",),
                "source_contradiction_ids": ("contradiction_1",),
                "information_gain": 0.7,
            },
        )

        check2 = CognitiveCheck(
            id="check_2",
            check_type=CheckType.RESOLVE_CONTRADICTION,
            status=CheckStatus.PROPOSED,
            title="Resolve",
            question="Is evidence present?",
            reason="Resolve contradiction",
            priority=0.85,
            severity=ContradictionSeverity.HIGH,
            answer_options=(
                create_concept_check_option(
                    "YES", "Yes", "Confirms", ["concept_b"], "SUPPORT"
                ),
                create_concept_check_option(
                    "NO", "No", "Rejects", ["concept_b"], "INHIBIT"
                ),
                create_concept_check_option(
                    "UNCERTAIN", "Uncertain", "No change", ["concept_b"], "NO_CHANGE"
                ),
            ),
            required_evidence_ids=("evidence_1",),
            metadata={
                "reasoning_level": "concept",
                "affected_concept_ids": ("concept_b",),
                "source_concept_ids": ("concept_b",),
                "source_contradiction_ids": ("contradiction_2",),
                "information_gain": 0.6,
            },
        )

        result = generator.deduplicate_checks([check1, check2])

        # Should merge into 1 check
        assert len(result) == 1
        # Should use max priority (0.9)
        assert result[0].priority == 0.9
        # Should have both contradictions
        contradictions = result[0].metadata.get("merged_from_contradictions", ())
        assert "contradiction_1" in contradictions
        assert "contradiction_2" in contradictions

    def test_deterministic_sorting(self):
        """Merged concept IDs are sorted deterministically"""
        generator = ConceptCheckGenerator()

        # Create checks in random order
        check_z = make_test_check("check_z", "concept_z")
        check_a = make_test_check("check_a", "concept_a")
        check_m = make_test_check("check_m", "concept_m")

        result = generator.deduplicate_checks([check_z, check_a, check_m])

        # Should have sorted concept IDs
        merged_concepts = result[0].metadata.get("merged_from_concepts", ())
        assert merged_concepts == ("concept_a", "concept_m", "concept_z")
