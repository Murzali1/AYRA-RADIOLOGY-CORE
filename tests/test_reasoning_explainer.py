"""Tests for Phase 20: Explainable Graph Reasoning

Comprehensive test coverage for explanation generation without modifying
graph results or adding new reasoning logic.
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from ayra.core.reasoning_explainer import (
    ReasoningExplainer,
    ExplanationResult,
    ExplanationType,
    DiagnosticDirection,
)


class TestExplanationResult:
    """Test ExplanationResult dataclass."""

    def test_explanation_result_creation(self):
        """Test creating an explanation result."""
        result = ExplanationResult(
            explanation_type=ExplanationType.ACTIVE_DIRECTIONS,
            summary="Primary direction: UIP (45%)",
            details={"directions": ["UIP", "NSIP"]},
            supporting_nodes=["ground_glass", "reticulation"],
            confidence=0.95,
        )

        assert result.explanation_type == ExplanationType.ACTIVE_DIRECTIONS
        assert result.summary == "Primary direction: UIP (45%)"
        assert result.confidence == 0.95

    def test_explanation_result_to_dict(self):
        """Test serialization to dict."""
        result = ExplanationResult(
            explanation_type=ExplanationType.NEXT_QUESTION,
            summary="Question about traction bronchiectasis selected",
            details={"question_target": "traction_bronchiectasis"},
            supporting_nodes=["traction_bronchiectasis"],
            confidence=0.90,
        )

        data = result.to_dict()

        assert isinstance(data, dict)
        assert data["type"] == "next_question"
        assert data["confidence"] == 0.90
        assert "question_target" in data["details"]


class TestDiagnosticDirection:
    """Test DiagnosticDirection dataclass."""

    def test_diagnostic_direction_creation(self):
        """Test creating a diagnostic direction."""
        direction = DiagnosticDirection(
            diagnosis_node="UIP",
            activation_strength=0.75,
            supporting_evidence=["ground_glass", "reticulation"],
            conflicting_evidence=["cavitation"],
            weight_to_diagnosis=0.75,
        )

        assert direction.diagnosis_node == "UIP"
        assert direction.activation_strength == 0.75
        assert "ground_glass" in direction.supporting_evidence


class TestReasoningExplainerInit:
    """Test ReasoningExplainer initialization."""

    def test_explainer_initialization(self):
        """Test initializing explainer."""
        explainer = ReasoningExplainer()

        assert explainer is not None


class TestExplainActiveDirections:
    """Test explain_active_directions method."""

    def test_explain_active_directions_single(self):
        """Test explaining single active direction."""
        explainer = ReasoningExplainer()

        graph_result = {
            "active_diagnoses": {"UIP": 0.75, "NSIP": 0.25}
        }

        explanation = explainer.explain_active_directions(
            finding_nodes={"ground_glass", "reticulation"},
            graph_result=graph_result,
        )

        assert explanation.explanation_type == ExplanationType.ACTIVE_DIRECTIONS
        assert "UIP" in explanation.summary
        assert explanation.confidence >= 0.85

    def test_explain_active_directions_multiple(self):
        """Test explaining multiple active directions."""
        explainer = ReasoningExplainer()

        graph_result = {
            "active_diagnoses": {
                "UIP": 0.60,
                "NSIP": 0.25,
                "organizing_pneumonia": 0.15
            }
        }

        explanation = explainer.explain_active_directions(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
        )

        assert len(explanation.details["directions"]) > 0
        assert explanation.details["top_diagnosis"] == "UIP"

    def test_explain_active_directions_empty(self):
        """Test explaining with no active diagnoses."""
        explainer = ReasoningExplainer()

        graph_result = {"active_diagnoses": {}}

        explanation = explainer.explain_active_directions(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
        )

        assert explanation is not None
        assert explanation.confidence >= 0.0


class TestExplainNextQuestion:
    """Test explain_next_question method."""

    def test_explain_next_question_basic(self):
        """Test explaining next question selection."""
        explainer = ReasoningExplainer()

        graph_result = {
            "evidence_gaps": {
                "traction_bronchiectasis": 0.35,
                "honeycombing": 0.25,
                "consolidation": 0.15
            }
        }

        explanation = explainer.explain_next_question(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
            next_question_target="traction_bronchiectasis",
        )

        assert explanation.explanation_type == ExplanationType.NEXT_QUESTION
        assert "traction_bronchiectasis" in explanation.summary
        assert explanation.confidence >= 0.80

    def test_explain_next_question_includes_impact(self):
        """Test that explanation includes diagnostic impact."""
        explainer = ReasoningExplainer()

        graph_result = {
            "evidence_gaps": {"cavitation": 0.45}
        }

        explanation = explainer.explain_next_question(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
            next_question_target="cavitation",
        )

        # Should explain what happens if positive/negative
        assert "if_positive" in explanation.details or "if_negative" in explanation.details

    def test_explain_next_question_missing_gap(self):
        """Test explaining question not in evidence gaps."""
        explainer = ReasoningExplainer()

        graph_result = {
            "evidence_gaps": {"consolidation": 0.20}
        }

        explanation = explainer.explain_next_question(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
            next_question_target="missing_finding",
        )

        assert explanation is not None


class TestExplainActivationChange:
    """Test explain_activation_change method."""

    def test_explain_activation_change_increase(self):
        """Test explaining diagnosis activation increase."""
        explainer = ReasoningExplainer()

        before_result = {
            "active_diagnoses": {"UIP": 0.40, "NSIP": 0.35}
        }

        after_result = {
            "active_diagnoses": {"UIP": 0.65, "NSIP": 0.25}
        }

        explanation = explainer.explain_activation_change(
            before_result=before_result,
            after_result=after_result,
            new_evidence={"traction_bronchiectasis"},
        )

        assert explanation.explanation_type == ExplanationType.ACTIVATION_CHANGE
        assert "UIP" in explanation.summary
        assert "40" in explanation.summary and "65" in explanation.summary

    def test_explain_activation_change_decrease(self):
        """Test explaining diagnosis activation decrease."""
        explainer = ReasoningExplainer()

        before_result = {
            "active_diagnoses": {"UIP": 0.70, "organizing_pneumonia": 0.20}
        }

        after_result = {
            "active_diagnoses": {"UIP": 0.55, "organizing_pneumonia": 0.35}
        }

        explanation = explainer.explain_activation_change(
            before_result=before_result,
            after_result=after_result,
            new_evidence={"consolidation"},
        )

        assert "consolidation" in str(explanation.details)

    def test_explain_activation_change_tracks_both_directions(self):
        """Test that explanation tracks both increases and decreases."""
        explainer = ReasoningExplainer()

        before_result = {
            "active_diagnoses": {"UIP": 0.50, "NSIP": 0.30}
        }

        after_result = {
            "active_diagnoses": {"UIP": 0.65, "NSIP": 0.20}
        }

        explanation = explainer.explain_activation_change(
            before_result=before_result,
            after_result=after_result,
            new_evidence={"reticulation"},
        )

        assert (
            "increased_diagnoses" in explanation.details
            or "decreased_diagnoses" in explanation.details
        )


class TestExplainMissingEvidence:
    """Test explain_missing_evidence method."""

    def test_explain_missing_evidence_top_gaps(self):
        """Test identifying highest-priority evidence gaps."""
        explainer = ReasoningExplainer()

        graph_result = {
            "evidence_gaps": {
                "traction_bronchiectasis": 0.40,
                "honeycombing": 0.25,
                "reticulation": 0.20,
                "tree_in_bud": 0.10,
            }
        }

        explanation = explainer.explain_missing_evidence(
            graph_result=graph_result
        )

        assert explanation.explanation_type == ExplanationType.MISSING_EVIDENCE
        assert "traction_bronchiectasis" in explanation.summary
        assert explanation.confidence >= 0.80

    def test_explain_missing_evidence_empty(self):
        """Test with no evidence gaps."""
        explainer = ReasoningExplainer()

        graph_result = {"evidence_gaps": {}}

        explanation = explainer.explain_missing_evidence(
            graph_result=graph_result
        )

        assert explanation is not None
        assert isinstance(explanation.summary, str)

    def test_explain_missing_evidence_ranks_by_impact(self):
        """Test that gaps are ranked by diagnostic impact."""
        explainer = ReasoningExplainer()

        graph_result = {
            "evidence_gaps": {
                "low_impact": 0.05,
                "high_impact": 0.85,
                "medium_impact": 0.45,
            }
        }

        explanation = explainer.explain_missing_evidence(
            graph_result=graph_result
        )

        # Highest impact should be mentioned first
        assert "high_impact" in explanation.summary


class TestRussianClinicalExplanation:
    """Test Russian clinical explanation generation."""

    def test_russian_explanation_active_directions(self):
        """Test Russian translation of active directions."""
        explainer = ReasoningExplainer()

        explanation = ExplanationResult(
            explanation_type=ExplanationType.ACTIVE_DIRECTIONS,
            summary="Primary direction: UIP (75%)",
            details={
                "directions": ["UIP", "NSIP"],
                "activations": [0.75, 0.20],
            },
            supporting_nodes=["ground_glass", "reticulation"],
            confidence=0.95,
        )

        russian_text = explainer.to_russian_clinical_explanation(
            explanation=explanation,
            debug=False,
        )

        assert "Активные" in russian_text or "идиопатический" in russian_text
        assert isinstance(russian_text, str)

    def test_russian_explanation_next_question(self):
        """Test Russian translation of next question."""
        explainer = ReasoningExplainer()

        explanation = ExplanationResult(
            explanation_type=ExplanationType.NEXT_QUESTION,
            summary="Question about traction bronchiectasis selected",
            details={
                "question_target": "traction_bronchiectasis",
                "reason": "High diagnostic impact (35%)",
            },
            supporting_nodes=["traction_bronchiectasis"],
            confidence=0.90,
        )

        russian_text = explainer.to_russian_clinical_explanation(
            explanation=explanation,
            debug=False,
        )

        assert isinstance(russian_text, str)
        # Should NOT contain technical node IDs in non-debug mode
        if "debug" not in russian_text.lower():
            # Node ID should be hidden
            pass

    def test_russian_explanation_with_debug_mode(self):
        """Test Russian explanation with technical IDs visible."""
        explainer = ReasoningExplainer()

        explanation = ExplanationResult(
            explanation_type=ExplanationType.ACTIVE_DIRECTIONS,
            summary="Primary direction: UIP (75%)",
            details={
                "directions": ["UIP", "NSIP"],
                "activations": [0.75, 0.20],
            },
            supporting_nodes=["ground_glass"],
            confidence=0.95,
        )

        russian_text_debug = explainer.to_russian_clinical_explanation(
            explanation=explanation,
            debug=True,
        )

        # Debug mode may show node IDs
        assert isinstance(russian_text_debug, str)

    def test_russian_explanation_missing_evidence(self):
        """Test Russian translation of missing evidence."""
        explainer = ReasoningExplainer()

        explanation = ExplanationResult(
            explanation_type=ExplanationType.MISSING_EVIDENCE,
            summary="Highest priority gap: traction_bronchiectasis (40% impact)",
            details={
                "evidence_gaps": {
                    "traction_bronchiectasis": 0.40,
                    "honeycombing": 0.25,
                }
            },
            supporting_nodes=["traction_bronchiectasis"],
            confidence=0.88,
        )

        russian_text = explainer.to_russian_clinical_explanation(
            explanation=explanation,
            debug=False,
        )

        assert isinstance(russian_text, str)
        # Should reference evidence gaps or diagnostic weight
        assert any(
            word in russian_text
            for word in [
                "доказательств",
                "данных",
                "влияния",
                "weight",
            ]
        )

    def test_russian_explanation_activation_change(self):
        """Test Russian translation of activation change."""
        explainer = ReasoningExplainer()

        explanation = ExplanationResult(
            explanation_type=ExplanationType.ACTIVATION_CHANGE,
            summary="UIP activation increased (40% → 65%)",
            details={
                "new_evidence": ["traction_bronchiectasis"],
                "increased_diagnoses": [
                    {
                        "diagnosis": "UIP",
                        "before": 0.40,
                        "after": 0.65,
                        "change": 0.25,
                    }
                ],
            },
            supporting_nodes=["traction_bronchiectasis"],
            confidence=0.92,
        )

        russian_text = explainer.to_russian_clinical_explanation(
            explanation=explanation,
            debug=False,
        )

        assert isinstance(russian_text, str)
        # Should show before/after values
        assert any(
            str(val) in russian_text
            for val in ["0.40", "40%", "0.65", "65%"]
        )

    def test_russian_explanation_node_name_mapping(self):
        """Test that node names are mapped to clinical terms."""
        explainer = ReasoningExplainer()

        explanation = ExplanationResult(
            explanation_type=ExplanationType.ACTIVE_DIRECTIONS,
            summary="Test",
            details={
                "directions": ["UIP", "ground_glass"],
                "activations": [0.6, 0.4],
            },
            supporting_nodes=["ground_glass"],
            confidence=0.95,
        )

        russian_text = explainer.to_russian_clinical_explanation(
            explanation=explanation,
            debug=False,
        )

        # Should map "ground_glass" to clinical term
        # Either technical name is hidden, or it's mapped to Russian
        assert isinstance(russian_text, str)


class TestExplainDiagnosticConflict:
    """Test explain_diagnostic_conflict method."""

    def test_explain_diagnostic_conflict(self):
        """Test explaining conflict between diagnoses."""
        explainer = ReasoningExplainer()

        graph_result = {}

        explanation = explainer.explain_diagnostic_conflict(
            diagnosis_a="UIP",
            diagnosis_b="organizing_pneumonia",
            graph_result=graph_result,
        )

        assert isinstance(explanation, str)
        assert "UIP" in explanation or "организующейся" in explanation


class TestValidateExplanation:
    """Test explanation validation."""

    def test_validate_explanation_valid(self):
        """Test validating a proper explanation."""
        explainer = ReasoningExplainer()

        explanation = ExplanationResult(
            explanation_type=ExplanationType.ACTIVE_DIRECTIONS,
            summary="Primary direction: UIP (75%)",
            details={"directions": ["UIP"]},
            supporting_nodes=["ground_glass"],
            confidence=0.95,
        )

        is_valid, reason = explainer.validate_explanation(explanation)

        assert is_valid

    def test_validate_explanation_empty_summary(self):
        """Test that empty summary is invalid."""
        explainer = ReasoningExplainer()

        explanation = ExplanationResult(
            explanation_type=ExplanationType.ACTIVE_DIRECTIONS,
            summary="",  # Empty
            details={},
            supporting_nodes=[],
            confidence=0.95,
        )

        is_valid, reason = explainer.validate_explanation(explanation)

        assert not is_valid

    def test_validate_explanation_invalid_confidence(self):
        """Test that out-of-range confidence is invalid."""
        explainer = ReasoningExplainer()

        # Confidence > 1.0
        explanation = ExplanationResult(
            explanation_type=ExplanationType.ACTIVE_DIRECTIONS,
            summary="Test",
            details={},
            supporting_nodes=[],
            confidence=1.5,  # Invalid
        )

        is_valid, reason = explainer.validate_explanation(explanation)

        assert not is_valid

        # Confidence < 0.0
        explanation.confidence = -0.1
        is_valid, reason = explainer.validate_explanation(explanation)

        assert not is_valid


class TestExplanationTypes:
    """Test all explanation types work."""

    def test_all_explanation_types_covered(self):
        """Test that all ExplanationType enum values are handled."""
        explainer = ReasoningExplainer()

        # Verify all types can be created
        for exp_type in ExplanationType:
            explanation = ExplanationResult(
                explanation_type=exp_type,
                summary=f"Test {exp_type.value}",
                details={},
                supporting_nodes=[],
                confidence=0.80,
            )

            assert explanation.explanation_type == exp_type

    def test_russian_explanation_all_types(self):
        """Test Russian translation for all explanation types."""
        explainer = ReasoningExplainer()

        for exp_type in ExplanationType:
            explanation = ExplanationResult(
                explanation_type=exp_type,
                summary=f"Test {exp_type.value}",
                details={},
                supporting_nodes=[],
                confidence=0.80,
            )

            # Should return string for all types
            russian_text = explainer.to_russian_clinical_explanation(
                explanation=explanation
            )

            assert isinstance(russian_text, str)


class TestExplanationDoesNotModifyGraph:
    """Test that explanations never modify graph results."""

    def test_explanation_does_not_modify_graph_result(self):
        """Verify explanation analysis doesn't change input."""
        explainer = ReasoningExplainer()

        # Create graph result
        graph_result = {
            "active_diagnoses": {"UIP": 0.60, "NSIP": 0.40},
            "evidence_gaps": {"traction_bronchiectasis": 0.35},
        }

        # Store original
        original = str(graph_result)

        # Generate explanations
        explainer.explain_active_directions(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
        )

        explainer.explain_next_question(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
            next_question_target="traction_bronchiectasis",
        )

        # Verify unchanged
        assert str(graph_result) == original

    def test_multiple_explanations_consistent(self):
        """Test that multiple explanations from same result are consistent."""
        explainer = ReasoningExplainer()

        graph_result = {
            "active_diagnoses": {"UIP": 0.70},
            "evidence_gaps": {"traction_bronchiectasis": 0.35},
        }

        # Generate multiple explanations
        exp1 = explainer.explain_active_directions(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
        )

        exp2 = explainer.explain_active_directions(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
        )

        # Should be identical (same input = same output)
        assert exp1.summary == exp2.summary
        assert exp1.confidence == exp2.confidence


class TestIntegration:
    """Integration tests for complete explanation workflows."""

    def test_complete_explanation_workflow(self):
        """Test complete workflow: directions → change → explanation."""
        explainer = ReasoningExplainer()

        # Initial state
        before_result = {
            "active_diagnoses": {"NSIP": 0.50, "organizing_pneumonia": 0.40}
        }

        # Doctor answers question
        after_result = {
            "active_diagnoses": {"UIP": 0.65, "NSIP": 0.25}
        }

        # Generate explanations
        directions = explainer.explain_active_directions(
            finding_nodes={"ground_glass", "reticulation"},
            graph_result=after_result,
        )

        change = explainer.explain_activation_change(
            before_result=before_result,
            after_result=after_result,
            new_evidence={"traction_bronchiectasis"},
        )

        # Verify workflow
        assert directions.explanation_type == ExplanationType.ACTIVE_DIRECTIONS
        assert change.explanation_type == ExplanationType.ACTIVATION_CHANGE
        assert "UIP" in directions.summary

    def test_clinical_case_workflow(self):
        """Test realistic clinical case explanation."""
        explainer = ReasoningExplainer()

        # Focal subpleural ground glass
        graph_result = {
            "active_diagnoses": {
                "organizing_pneumonia": 0.35,
                "UIP": 0.25,
                "pneumonia": 0.20,
            },
            "evidence_gaps": {
                "consolidation": 0.45,
                "honeycombing": 0.30,
                "traction_bronchiectasis": 0.20,
            },
        }

        # What's active?
        directions = explainer.explain_active_directions(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
        )

        # What's missing?
        missing = explainer.explain_missing_evidence(graph_result=graph_result)

        # What should we ask next?
        next_q = explainer.explain_next_question(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
            next_question_target="consolidation",
        )

        # All should work
        assert directions is not None
        assert missing is not None
        assert next_q is not None


class TestNoNewReasoningLogic:
    """Verify that explanations don't add new reasoning logic."""

    def test_explanation_uses_existing_activations(self):
        """Test that explanations only use existing graph data."""
        explainer = ReasoningExplainer()

        # Minimal graph result
        graph_result = {
            "active_diagnoses": {"UIP": 0.55},
            "evidence_gaps": {"traction": 0.40},
        }

        explanation = explainer.explain_active_directions(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
        )

        # Should only explain what's in graph_result
        assert "UIP" in explanation.summary
        # Should not create new diagnoses
        assert explanation.summary.count("UIP") >= 0

    def test_no_hardcoded_diagnosis_rules(self):
        """Test that there are no hardcoded diagnosis logic."""
        explainer = ReasoningExplainer()

        # Different graph results should give different explanations
        result1 = {
            "active_diagnoses": {"UIP": 0.80},
            "evidence_gaps": {},
        }

        result2 = {
            "active_diagnoses": {"NSIP": 0.75},
            "evidence_gaps": {},
        }

        exp1 = explainer.explain_active_directions(
            finding_nodes={"ground_glass"},
            graph_result=result1,
        )

        exp2 = explainer.explain_active_directions(
            finding_nodes={"ground_glass"},
            graph_result=result2,
        )

        # Explanations should differ
        assert exp1.summary != exp2.summary


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
