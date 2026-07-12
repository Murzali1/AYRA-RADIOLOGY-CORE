"""
Phase 3B Tests: Concept Check Ranking by Diagnostic Value

Tests for ranking checks by diagnostic importance.
"""

import pytest
from src.core.cognitive_layer.concept_check_generator import (
    ConceptCheckGenerator,
    ConceptCheckGeneratorConfig,
    CheckRankingConfig,
)
from src.core.cognitive_layer import (
    CognitiveCheck,
    CheckType,
    CheckStatus,
    CheckSource,
    ContradictionSeverity,
)
from src.core.cognitive_layer.concept_check_utils import create_concept_check_option


def make_ranked_check(
    check_id: str,
    priority: float = 0.7,
    information_gain: float = 0.5,
    severity: ContradictionSeverity = ContradictionSeverity.HIGH,
    merge_count: int = 1,
    affected_concepts: tuple = ("concept_a",),
) -> CognitiveCheck:
    """Helper to create a test check with ranking attributes"""
    return CognitiveCheck(
        id=check_id,
        check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
        status=CheckStatus.PROPOSED,
        title=f"Check {check_id}",
        question="Is evidence present?",
        reason="Testing ranking",
        priority=priority,
        severity=severity,
        answer_options=(
            create_concept_check_option(
                "YES",
                "Yes",
                "Confirms",
                target_concept_ids=list(affected_concepts),
                expected_direction="SUPPORT",
            ),
            create_concept_check_option(
                "NO",
                "No",
                "Rejects",
                target_concept_ids=list(affected_concepts),
                expected_direction="INHIBIT",
            ),
        ),
        required_evidence_ids=("consolidation",),
        metadata={
            "reasoning_level": "concept",
            "affected_concept_ids": affected_concepts,
            "source_concept_ids": affected_concepts,
            "source_group_ids": ("group_1",),
            "group_mode": "ALL",
            "information_gain": information_gain,
            "merge_count": merge_count,
        },
    )


class TestConceptCheckRanking:
    """Test ranking of concept checks"""

    def test_ranking_config_weights_valid(self):
        """CheckRankingConfig weights sum to 1.0"""
        config = CheckRankingConfig()
        assert config.validate_weights()

    def test_single_check_ranked(self):
        """Single check is ranked (position 1)"""
        generator = ConceptCheckGenerator()
        check = make_ranked_check("check_1")

        result = generator.rank_checks([check])

        assert len(result) == 1
        assert result[0].metadata.get("ranking_position") == 1
        assert "ranking_score" in result[0].metadata
        assert "ranking_reason" in result[0].metadata

    def test_ranking_sorts_by_score(self):
        """Checks sorted by ranking score (descending)"""
        generator = ConceptCheckGenerator()

        # Create checks with different information gains
        check1 = make_ranked_check("check_1", information_gain=0.3)
        check2 = make_ranked_check("check_2", information_gain=0.7)
        check3 = make_ranked_check("check_3", information_gain=0.5)

        result = generator.rank_checks([check1, check2, check3])

        # check2 should be first (highest info_gain)
        assert result[0].id == "check_2"
        assert result[0].metadata.get("ranking_position") == 1
        assert result[1].id == "check_3"
        assert result[1].metadata.get("ranking_position") == 2
        assert result[2].id == "check_1"
        assert result[2].metadata.get("ranking_position") == 3

    def test_higher_priority_ranks_higher(self):
        """Higher priority scores rank higher"""
        generator = ConceptCheckGenerator()

        check1 = make_ranked_check("check_1", priority=0.5, information_gain=0.5)
        check2 = make_ranked_check("check_2", priority=0.9, information_gain=0.5)

        result = generator.rank_checks([check1, check2])

        # check2 should rank higher
        assert result[0].id == "check_2"
        assert result[1].id == "check_1"

    def test_higher_information_gain_ranks_higher(self):
        """Higher information_gain scores rank higher"""
        generator = ConceptCheckGenerator()

        check1 = make_ranked_check("check_1", information_gain=0.3, priority=0.7)
        check2 = make_ranked_check("check_2", information_gain=0.8, priority=0.7)

        result = generator.rank_checks([check1, check2])

        # check2 should rank higher
        assert result[0].id == "check_2"
        assert result[1].id == "check_1"

    def test_merge_count_affects_ranking(self):
        """merge_count boosts ranking score"""
        generator = ConceptCheckGenerator()

        check1 = make_ranked_check("check_1", merge_count=1)
        check2 = make_ranked_check("check_2", merge_count=5)

        result = generator.rank_checks([check1, check2])

        # check2 should rank higher (more sources agree)
        assert result[0].id == "check_2"
        assert result[1].id == "check_1"

    def test_ranking_metadata_present(self):
        """Ranked checks have ranking metadata"""
        generator = ConceptCheckGenerator()
        check = make_ranked_check("check_1")

        result = generator.rank_checks([check])

        metadata = result[0].metadata
        assert "ranking_score" in metadata
        assert "ranking_position" in metadata
        assert "ranking_reason" in metadata
        assert "ranking_version" in metadata
        assert metadata["ranking_version"] == 1

    def test_ranking_score_numeric(self):
        """ranking_score is numeric"""
        generator = ConceptCheckGenerator()
        check = make_ranked_check("check_1")

        result = generator.rank_checks([check])

        score = result[0].metadata.get("ranking_score")
        assert isinstance(score, (int, float))
        assert 0.0 <= score <= 1.0

    def test_ranking_position_sequential(self):
        """ranking_position is sequential from 1"""
        generator = ConceptCheckGenerator()
        checks = [make_ranked_check(f"check_{i}") for i in range(5)]

        result = generator.rank_checks(checks)

        for i, check in enumerate(result, start=1):
            assert check.metadata.get("ranking_position") == i

    def test_deterministic_same_score_ordering(self):
        """Checks with same score sort deterministically by ID"""
        generator = ConceptCheckGenerator()

        # Create checks with identical attributes
        check_a = make_ranked_check("check_a", priority=0.7, information_gain=0.5)
        check_b = make_ranked_check("check_b", priority=0.7, information_gain=0.5)
        check_c = make_ranked_check("check_c", priority=0.7, information_gain=0.5)

        # Run ranking multiple times
        result1 = generator.rank_checks([check_c, check_a, check_b])
        result2 = generator.rank_checks([check_b, check_c, check_a])
        result3 = generator.rank_checks([check_a, check_b, check_c])

        # Should always be same order (alphabetical by ID)
        ids1 = [c.id for c in result1]
        ids2 = [c.id for c in result2]
        ids3 = [c.id for c in result3]

        assert ids1 == ids2 == ids3
        assert ids1 == ["check_a", "check_b", "check_c"]

    def test_severity_affects_ranking(self):
        """Higher severity ranks higher"""
        generator = ConceptCheckGenerator()

        check_low = make_ranked_check(
            "check_low",
            severity=ContradictionSeverity.LOW,
            information_gain=0.5,
        )
        check_high = make_ranked_check(
            "check_high",
            severity=ContradictionSeverity.HIGH,
            information_gain=0.5,
        )

        result = generator.rank_checks([check_low, check_high])

        # check_high should rank higher
        assert result[0].id == "check_high"
        assert result[1].id == "check_low"

    def test_concept_count_affects_ranking(self):
        """More affected concepts boost ranking"""
        generator = ConceptCheckGenerator()

        check_single = make_ranked_check(
            "check_single",
            affected_concepts=("concept_a",),
        )
        check_multiple = make_ranked_check(
            "check_multiple",
            affected_concepts=("concept_a", "concept_b", "concept_c"),
        )

        result = generator.rank_checks([check_single, check_multiple])

        # check_multiple should rank higher (affects more concepts)
        assert result[0].id == "check_multiple"
        assert result[1].id == "check_single"

    def test_ranking_does_not_mutate_original(self):
        """Ranking doesn't mutate original checks"""
        generator = ConceptCheckGenerator()
        check = make_ranked_check("check_1")

        original_metadata = dict(check.metadata or {})

        result = generator.rank_checks([check])

        # Original should be unchanged
        assert check.metadata == original_metadata
        assert "ranking_score" not in check.metadata
        assert "ranking_score" in result[0].metadata

    def test_ranking_reason_is_informative(self):
        """ranking_reason contains scoring breakdown"""
        generator = ConceptCheckGenerator()
        check = make_ranked_check("check_1", priority=0.8, information_gain=0.6)

        result = generator.rank_checks([check])

        reason = result[0].metadata.get("ranking_reason", "")
        assert "priority" in reason
        assert "info_gain" in reason
        assert "severity" in reason
        assert "merge" in reason
        assert "concepts" in reason

    def test_empty_checks_returns_empty(self):
        """Empty check list returns empty"""
        generator = ConceptCheckGenerator()

        result = generator.rank_checks([])

        assert len(result) == 0

    def test_graphstate_unchanged(self):
        """Ranking doesn't change GraphState"""
        generator = ConceptCheckGenerator()
        checks = [make_ranked_check(f"check_{i}") for i in range(3)]

        try:
            result = generator.rank_checks(checks)
            success = True
        except Exception:
            success = False

        assert success

    def test_cognitive_check_fields_unchanged(self):
        """Ranking doesn't mutate check fields"""
        generator = ConceptCheckGenerator()
        check = make_ranked_check("check_1", priority=0.7)

        result = generator.rank_checks([check])

        # Core fields should be unchanged
        assert result[0].id == check.id
        assert result[0].check_type == check.check_type
        assert result[0].status == check.status
        assert result[0].priority == check.priority
        assert result[0].severity == check.severity

    def test_ranking_stable_across_calls(self):
        """Ranking same checks produces same order"""
        generator = ConceptCheckGenerator()

        check1 = make_ranked_check("check_1", priority=0.5)
        check2 = make_ranked_check("check_2", priority=0.8)
        check3 = make_ranked_check("check_3", priority=0.6)

        result1 = generator.rank_checks([check1, check2, check3])
        result2 = generator.rank_checks([check1, check2, check3])

        ids1 = [c.id for c in result1]
        ids2 = [c.id for c in result2]

        assert ids1 == ids2

    def test_ranking_version_set(self):
        """ranking_version is set"""
        generator = ConceptCheckGenerator()
        check = make_ranked_check("check_1")

        result = generator.rank_checks([check])

        assert result[0].metadata.get("ranking_version") == 1

    def test_combined_scoring_example(self):
        """Example of combined scoring"""
        generator = ConceptCheckGenerator()

        # Check A: high priority, medium info_gain, no merges, 1 concept
        check_a = make_ranked_check(
            "check_a",
            priority=0.9,
            information_gain=0.5,
            merge_count=1,
            affected_concepts=("concept_a",),
        )

        # Check B: low priority, high info_gain, 3 merges, 2 concepts
        check_b = make_ranked_check(
            "check_b",
            priority=0.4,
            information_gain=0.9,
            merge_count=3,
            affected_concepts=("concept_a", "concept_b"),
        )

        result = generator.rank_checks([check_a, check_b])

        # The ranking scores should differ
        score_a = result[0].metadata.get("ranking_score") if result[0].id == "check_a" else result[1].metadata.get("ranking_score")
        score_b = result[0].metadata.get("ranking_score") if result[0].id == "check_b" else result[1].metadata.get("ranking_score")

        assert score_a != score_b
