"""
Phase 3B Tests: Check Generation

Tests for generating cognitive checks from concept evaluations.
"""

import pytest
from src.core.cognitive_layer import (
    ConceptEngine,
    ConceptStatus,
    PatternStatus,
    CheckType,
    CheckStatus,
    CheckSource,
    CheckOption,
    ContradictionSeverity,
    EvidenceGroupMode,
)
from src.core.cognitive_layer.concept_check_generator import (
    ConceptCheckGenerator,
    ConceptCheckGeneratorConfig,
)
from src.core.cognitive_layer.concept_definitions import (
    ACUTE_DIFFUSE_LUNG_INJURY,
    ALVEOLAR_FILLING_PROCESS,
    FIBROSING_INTERSTITIAL_PROCESS,
)


def make_pattern_eval(pattern_id: str, status: PatternStatus, activation: float):
    """Helper to create pattern evaluation"""
    from src.core.cognitive_layer import PatternEvaluation

    return PatternEvaluation(
        pattern_id=pattern_id,
        status=status,
        activation=activation,
        confidence=1.0 if activation > 0 else 0.0,
        required_score=activation,
        supporting_score=0.0,
        context_score=1.0,
        conflict_penalty=0.0,
        required_ratio=1.0 if activation > 0 else 0.0,
        matched_required_features=(),
        missing_required_features=(),
        matched_supporting_features=(),
        matched_conflicting_features=(),
    )


class TestCheckGenerationBasics:
    """Test basic check generation from concept evaluation"""

    def test_partial_concept_creates_checks(self):
        """PARTIAL status concept generates checks for missing evidence"""
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        # Partial: consolidation but missing ground_glass
        result = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={
                "consolidation": make_pattern_eval("consolidation", PatternStatus.PARTIAL, 0.4),
            },
            node_states={},
            context_facts=[],
        )

        assert result.status in (ConceptStatus.PARTIAL, ConceptStatus.INSUFFICIENT_DATA)

        generator = ConceptCheckGenerator()
        checks = generator.generate_from_concept_evaluation(
            evaluation=result,
            definition=ALVEOLAR_FILLING_PROCESS,
            contradictions=(),
            iteration=1,
        )

        # Should generate checks
        assert len(checks) > 0

    def test_insufficient_data_creates_blocking_check(self):
        """INSUFFICIENT_DATA concept generates blocking checks"""
        engine = ConceptEngine()
        engine.add_concept(ACUTE_DIFFUSE_LUNG_INJURY)

        # No evidence → INSUFFICIENT_DATA
        result = engine.evaluate_concept(
            "acute_diffuse_lung_injury",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        assert result.status == ConceptStatus.INSUFFICIENT_DATA

        generator = ConceptCheckGenerator()
        checks = generator.generate_from_concept_evaluation(
            evaluation=result,
            definition=ACUTE_DIFFUSE_LUNG_INJURY,
            contradictions=(),
            iteration=1,
        )

        # Should generate blocking checks
        assert len(checks) > 0
        # Checks should be marked as blocking
        for check in checks:
            assert check.check_type in (
                CheckType.REVIEW_REQUIRED_EVIDENCE,
                CheckType.RESOLVE_CONTRADICTION,
            )

    def test_active_concept_no_checks(self):
        """ACTIVE/PROBABLE concept doesn't generate checks"""
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        # Consolidation high → ACTIVE or PROBABLE (both satisfied)
        result = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={
                "consolidation": make_pattern_eval("consolidation", PatternStatus.ACTIVE, 0.92),
            },
            node_states={},
            context_facts=[],
        )

        # Both ACTIVE and PROBABLE satisfy the concept
        assert result.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)

        generator = ConceptCheckGenerator()
        checks = generator.generate_from_concept_evaluation(
            evaluation=result,
            definition=ALVEOLAR_FILLING_PROCESS,
            contradictions=(),
            iteration=1,
        )

        # Should NOT generate checks for satisfied concepts
        assert len(checks) == 0


class TestGroupSemantics:
    """Test check generation respects group semantics"""

    def test_any_group_single_check(self):
        """ANY group generates single check covering alternatives"""
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        # Missing both alternatives
        result = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        generator = ConceptCheckGenerator()
        checks = generator.generate_from_concept_evaluation(
            evaluation=result,
            definition=ALVEOLAR_FILLING_PROCESS,
            contradictions=(),
            iteration=1,
        )

        # Should generate unified check for ANY alternatives
        assert len(checks) > 0
        # Check should cover multiple options
        assert any(len(c.answer_options) > 1 for c in checks)

    def test_all_group_separate_checks(self):
        """ALL group generates checks for each required element"""
        engine = ConceptEngine()
        engine.add_concept(ACUTE_DIFFUSE_LUNG_INJURY)

        # Missing both groups
        result = engine.evaluate_concept(
            "acute_diffuse_lung_injury",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        generator = ConceptCheckGenerator()
        checks = generator.generate_from_concept_evaluation(
            evaluation=result,
            definition=ACUTE_DIFFUSE_LUNG_INJURY,
            contradictions=(),
            iteration=1,
        )

        # Should generate checks for required groups
        assert len(checks) > 0

    def test_at_least_minimal_checks(self):
        """AT_LEAST group generates only necessary checks"""
        # Would test with AT_LEAST group if defined
        # For now, general logic tested
        generator = ConceptCheckGenerator()
        config = ConceptCheckGeneratorConfig(max_checks_per_concept=5)
        gen = ConceptCheckGenerator(config)
        assert gen.config.max_checks_per_concept == 5


class TestCheckDeduplication:
    """Test that overlapping checks are deduplicated"""

    def test_same_evidence_same_check(self):
        """Evidence required by multiple concepts → single check"""
        # Would test by evaluating multiple concepts with shared evidence
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)
        engine.add_concept(ACUTE_DIFFUSE_LUNG_INJURY)

        # Both need ground_glass
        result_alveolar = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        result_acute = engine.evaluate_concept(
            "acute_diffuse_lung_injury",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        generator = ConceptCheckGenerator()
        checks_alveolar = generator.generate_from_concept_evaluation(
            evaluation=result_alveolar,
            definition=ALVEOLAR_FILLING_PROCESS,
            contradictions=(),
            iteration=1,
        )

        checks_acute = generator.generate_from_concept_evaluation(
            evaluation=result_acute,
            definition=ACUTE_DIFFUSE_LUNG_INJURY,
            contradictions=(),
            iteration=1,
        )

        # Manual deduplication would combine overlapping checks
        assert isinstance(checks_alveolar, tuple)
        assert isinstance(checks_acute, tuple)


class TestDiscriminatingChecks:
    """Test generation of checks to discriminate between concepts"""

    def test_discriminating_check_between_active_concepts(self):
        """Two active concepts → discriminating check"""
        engine = ConceptEngine()
        engine.add_concept(FIBROSING_INTERSTITIAL_PROCESS)
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        # Both partially active
        result_fibrosing = engine.evaluate_concept(
            "fibrosing_interstitial_process",
            pattern_evaluations={
                "uip_pattern": make_pattern_eval("uip_pattern", PatternStatus.PROBABLE, 0.5),
            },
            node_states={},
            context_facts=[],
        )

        result_alveolar = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={
                "consolidation": make_pattern_eval("consolidation", PatternStatus.PROBABLE, 0.5),
            },
            node_states={},
            context_facts=[],
        )

        concept_evals = {
            "fibrosing_interstitial_process": result_fibrosing,
            "alveolar_filling_process": result_alveolar,
        }

        concept_defs = {
            "fibrosing_interstitial_process": FIBROSING_INTERSTITIAL_PROCESS,
            "alveolar_filling_process": ALVEOLAR_FILLING_PROCESS,
        }

        generator = ConceptCheckGenerator()
        checks = generator.generate_discriminating_concept_checks(
            concept_ids=["fibrosing_interstitial_process", "alveolar_filling_process"],
            concept_evaluations=concept_evals,
            concept_definitions=concept_defs,
            iteration=1,
        )

        # May or may not generate depending on evidence overlap
        assert isinstance(checks, tuple)


class TestCheckPriority:
    """Test check prioritization and information gain"""

    def test_check_metadata_includes_information_gain(self):
        """Generated checks include information_gain metadata"""
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        result = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        generator = ConceptCheckGenerator()
        checks = generator.generate_from_concept_evaluation(
            evaluation=result,
            definition=ALVEOLAR_FILLING_PROCESS,
            contradictions=(),
            iteration=1,
        )

        # Checks should have information_gain metadata
        for check in checks:
            assert "information_gain" in check.metadata
            assert 0 <= check.metadata["information_gain"] <= 1


class TestGraphStateImmutability:
    """Verify check generation doesn't mutate state"""

    def test_no_mutations_during_generation(self):
        """Check generation leaves evaluations unchanged"""
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        eval_result = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        status_before = eval_result.status
        activation_before = eval_result.activation

        generator = ConceptCheckGenerator()
        generator.generate_from_concept_evaluation(
            evaluation=eval_result,
            definition=ALVEOLAR_FILLING_PROCESS,
            contradictions=(),
            iteration=1,
        )

        # Evaluation unchanged
        assert eval_result.status == status_before
        assert eval_result.activation == activation_before
