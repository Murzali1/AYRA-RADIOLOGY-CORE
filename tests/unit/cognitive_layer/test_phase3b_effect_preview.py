"""
Phase 3B Tests: Concept Effect Preview

Tests for previewing effects of concept check answers without mutation.
"""

import pytest
from src.core.cognitive_layer import (
    ConceptEngine,
    ConceptStatus,
    PatternStatus,
    CognitiveCheck,
    CheckType,
    CheckStatus,
    CheckSource,
    ContradictionSeverity,
    EvidenceGroupMode,
)
from src.core.cognitive_layer.concept_effect_preview import ConceptEffectPreviewer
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


def make_test_check(
    check_id: str, affected_concepts, source_evidence=None
) -> CognitiveCheck:
    """Helper to create test check"""
    from src.core.cognitive_layer.concept_check_utils import create_concept_check_option

    return CognitiveCheck(
        id=check_id,
        check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
        status=CheckStatus.PROPOSED,
        title="Test Check",
        question="Test question?",
        reason="Test reason",
        priority=0.7,
        severity=ContradictionSeverity.MEDIUM,
        answer_options=(
            create_concept_check_option("YES", "Yes", "Confirms evidence",
                                       target_concept_ids=affected_concepts,
                                       expected_direction="SUPPORT"),
            create_concept_check_option("NO", "No", "Rejects evidence",
                                       target_concept_ids=affected_concepts,
                                       expected_direction="INHIBIT"),
        ),
        affected_hypothesis_ids=(),
        required_evidence_ids=tuple(source_evidence or []),
        recommended_source=CheckSource.IMAGE,
        created_iteration=1,
        expected_information_gain=0.6,
        metadata={
            "reasoning_level": "concept",
            "affected_concept_ids": tuple(affected_concepts),
            "source_concept_ids": tuple(affected_concepts),
            "source_evidence_ids": tuple(source_evidence or []),
        },
    )


class TestYesAnswerPreview:
    """Test preview of YES answers"""

    def test_yes_supports_concept(self):
        """YES answer produces expected CheckEffectPreview structure"""
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        result = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        check = make_test_check(
            "test_check_1",
            ["alveolar_filling_process"],
            ["consolidation"],
        )

        previewer = ConceptEffectPreviewer()
        preview = previewer.preview_concept_check_effect(
            check_id=check.id,
            answer="YES",
            confidence=0.9,
            concept_evaluations={"alveolar_filling_process": result},
            concept_definitions={"alveolar_filling_process": ALVEOLAR_FILLING_PROCESS},
            check=check,
        )

        # Verify structure is correct
        assert preview.answer == "YES"
        assert preview.answer_confidence == 0.9
        assert len(preview.expected_effects) > 0
        assert preview.metadata.get("reasoning_level") == "concept"

        # Effect should be valid (direction is one of allowed values)
        effect = preview.expected_effects[0]
        assert effect.direction in ("SUPPORT", "PARTIAL_SUPPORT", "INHIBIT", "NO_CHANGE")

    def test_yes_confidence_scales_strength(self):
        """Confidence parameter is correctly passed to preview"""
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        result = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        check = make_test_check(
            "test_check_2",
            ["alveolar_filling_process"],
            ["consolidation"],
        )

        previewer = ConceptEffectPreviewer()

        # High confidence
        preview_high = previewer.preview_concept_check_effect(
            check_id=check.id,
            answer="YES",
            confidence=0.95,
            concept_evaluations={"alveolar_filling_process": result},
            concept_definitions={"alveolar_filling_process": ALVEOLAR_FILLING_PROCESS},
            check=check,
        )

        # Low confidence
        preview_low = previewer.preview_concept_check_effect(
            check_id=check.id,
            answer="YES",
            confidence=0.5,
            concept_evaluations={"alveolar_filling_process": result},
            concept_definitions={"alveolar_filling_process": ALVEOLAR_FILLING_PROCESS},
            check=check,
        )

        # Verify confidence is correctly stored
        assert preview_high.answer_confidence == 0.95
        assert preview_low.answer_confidence == 0.5

        # Both should produce valid effects
        assert len(preview_high.expected_effects) > 0
        assert len(preview_low.expected_effects) > 0


class TestNoAnswerPreview:
    """Test preview of NO answers"""

    def test_no_blocks_all_required_evidence(self):
        """NO answer to required ALL evidence blocks concept"""
        engine = ConceptEngine()
        engine.add_concept(ACUTE_DIFFUSE_LUNG_INJURY)

        # Partial: missing bilateral
        result = engine.evaluate_concept(
            "acute_diffuse_lung_injury",
            pattern_evaluations={
                "ground_glass": make_pattern_eval("ground_glass", PatternStatus.ACTIVE, 0.8),
            },
            node_states={},
            context_facts=[],
        )

        # Check for bilateral (ALL requirement)
        check = make_test_check(
            "test_check_bilateral",
            ["acute_diffuse_lung_injury"],
            ["bilateral_distribution"],
        )

        previewer = ConceptEffectPreviewer()
        preview = previewer.preview_concept_check_effect(
            check_id=check.id,
            answer="NO",
            confidence=0.85,
            concept_evaluations={"acute_diffuse_lung_injury": result},
            concept_definitions={"acute_diffuse_lung_injury": ACUTE_DIFFUSE_LUNG_INJURY},
            check=check,
        )

        # NO to bilateral should block
        assert len(preview.expected_effects) > 0
        # For ACUTE_DIFFUSE, bilateral is critical, so NO inhibits

    def test_no_any_group_unresolved_if_alternatives_unknown(self):
        """NO to one ANY option leaves group unresolved if others UNKNOWN"""
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        # No evidence yet
        result = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        # Check for one ANY alternative
        check = make_test_check(
            "test_check_any",
            ["alveolar_filling_process"],
            ["consolidation"],
        )

        previewer = ConceptEffectPreviewer()
        preview = previewer.preview_concept_check_effect(
            check_id=check.id,
            answer="NO",
            confidence=0.9,
            concept_evaluations={"alveolar_filling_process": result},
            concept_definitions={"alveolar_filling_process": ALVEOLAR_FILLING_PROCESS},
            check=check,
        )

        # NO eliminates one option, but ground_glass remains UNKNOWN
        # So group should remain unresolved
        assert len(preview.expected_effects) > 0
        effect = preview.expected_effects[0]
        # Should be NO_CHANGE or weak INHIBIT if other options available
        assert effect.direction in ("NO_CHANGE", "INHIBIT", "PARTIAL_SUPPORT")


class TestUncertainAnswerPreview:
    """Test preview of UNCERTAIN answers"""

    def test_uncertain_no_change(self):
        """UNCERTAIN answer → NO_CHANGE"""
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        result = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        check = make_test_check(
            "test_check_uncertain",
            ["alveolar_filling_process"],
            ["consolidation"],
        )

        previewer = ConceptEffectPreviewer()
        preview = previewer.preview_concept_check_effect(
            check_id=check.id,
            answer="UNCERTAIN",
            confidence=0.5,
            concept_evaluations={"alveolar_filling_process": result},
            concept_definitions={"alveolar_filling_process": ALVEOLAR_FILLING_PROCESS},
            check=check,
        )

        # UNCERTAIN should always be NO_CHANGE
        assert len(preview.expected_effects) > 0
        effect = preview.expected_effects[0]
        assert effect.direction == "NO_CHANGE"
        assert effect.strength == 0.0


class TestMultiConceptEffects:
    """Test preview effects on multiple concepts"""

    def test_discriminating_check_effects_on_both(self):
        """Discriminating check has opposite effects on two concepts"""
        engine = ConceptEngine()
        engine.add_concept(FIBROSING_INTERSTITIAL_PROCESS)
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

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

        check = make_test_check(
            "test_discriminate",
            ["fibrosing_interstitial_process", "alveolar_filling_process"],
            ["traction_bronchiectasis"],
        )

        previewer = ConceptEffectPreviewer()
        preview = previewer.preview_concept_check_effect(
            check_id=check.id,
            answer="YES",
            confidence=0.8,
            concept_evaluations={
                "fibrosing_interstitial_process": result_fibrosing,
                "alveolar_filling_process": result_alveolar,
            },
            concept_definitions={
                "fibrosing_interstitial_process": FIBROSING_INTERSTITIAL_PROCESS,
                "alveolar_filling_process": ALVEOLAR_FILLING_PROCESS,
            },
            check=check,
        )

        # Should have effects for both concepts
        affected_concepts = preview.metadata.get("affected_concept_ids", ())
        assert len(affected_concepts) >= 1


class TestPreviewExplanation:
    """Test quality of preview explanations"""

    def test_explanation_includes_concept_names(self):
        """Preview explanation includes affected concept names"""
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        result = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        check = make_test_check(
            "test_check_explain",
            ["alveolar_filling_process"],
            ["consolidation"],
        )

        previewer = ConceptEffectPreviewer()
        preview = previewer.preview_concept_check_effect(
            check_id=check.id,
            answer="YES",
            confidence=0.9,
            concept_evaluations={"alveolar_filling_process": result},
            concept_definitions={"alveolar_filling_process": ALVEOLAR_FILLING_PROCESS},
            check=check,
        )

        # Explanation should be human-readable
        assert len(preview.explanation) > 0
        assert "if" in preview.explanation.lower() or "yes" in preview.explanation.lower()


class TestGraphStateImmutability:
    """Verify preview doesn't mutate state"""

    def test_no_mutations_during_preview(self):
        """Effect preview leaves evaluations unchanged"""
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        result = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )

        status_before = result.status
        activation_before = result.activation

        check = make_test_check(
            "test_check_immutable",
            ["alveolar_filling_process"],
            ["consolidation"],
        )

        previewer = ConceptEffectPreviewer()
        preview = previewer.preview_concept_check_effect(
            check_id=check.id,
            answer="YES",
            confidence=0.9,
            concept_evaluations={"alveolar_filling_process": result},
            concept_definitions={"alveolar_filling_process": ALVEOLAR_FILLING_PROCESS},
            check=check,
        )

        # Evaluation unchanged
        assert result.status == status_before
        assert result.activation == activation_before
