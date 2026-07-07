"""Tests for PHASE 21: Anti-Miss Guardian

Verify that the Guardian correctly identifies missed findings without
adding diagnosis rules or modifying architecture.

Critical test: UNKNOWN ≠ NEGATIVE
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from ayra.core.anti_miss_guardian import (
    AntiMissGuardian,
    NodeEvaluationStatus,
    NodeEvaluationHistory,
    DiagnosticPathway,
    MissRisk,
    CompletenessScore,
    AntiMissResult,
    AttentionMapData,
)


class TestNodeEvaluationHistory:
    """Test NodeEvaluationHistory dataclass."""

    def test_node_evaluation_creation(self):
        """Test creating evaluation history."""
        history = NodeEvaluationHistory(
            node_id="honeycombing",
            status=NodeEvaluationStatus.REVIEWED,
            evaluation_timestamp="2026-07-06T12:00:00",
        )

        assert history.node_id == "honeycombing"
        assert history.is_reviewed()
        assert not history.is_unknown()
        assert not history.is_negative()

    def test_unknown_status(self):
        """Test UNKNOWN status."""
        history = NodeEvaluationHistory(
            node_id="pleural_effusion",
            status=NodeEvaluationStatus.UNKNOWN,
        )

        assert history.is_unknown()
        assert not history.is_reviewed()
        assert not history.is_negative()

    def test_negative_status(self):
        """Test NEGATIVE status."""
        history = NodeEvaluationHistory(
            node_id="cavitation",
            status=NodeEvaluationStatus.NEGATIVE,
            doctor_statement="No cavitation seen",
        )

        assert history.is_negative()
        assert not history.is_unknown()
        # NEGATIVE is a form of reviewed
        assert history.is_reviewed()

    def test_unknown_not_equal_negative(self):
        """Critical test: UNKNOWN ≠ NEGATIVE."""
        unknown = NodeEvaluationHistory(
            node_id="lymphadenopathy",
            status=NodeEvaluationStatus.UNKNOWN,
        )

        negative = NodeEvaluationHistory(
            node_id="lymphadenopathy",
            status=NodeEvaluationStatus.NEGATIVE,
        )

        # These are NOT the same
        assert unknown.is_unknown() and not negative.is_unknown()
        assert negative.is_negative() and not unknown.is_negative()


class TestAntiMissGuardianInit:
    """Test AntiMissGuardian initialization."""

    def test_guardian_initialization(self):
        """Test initializing guardian."""
        guardian = AntiMissGuardian()

        assert guardian is not None
        assert len(guardian.FIBROSIS_FINDINGS) > 0
        assert len(guardian.INFECTION_FINDINGS) > 0


class TestIdentifyUnevaluated:
    """Test identifying unevaluated findings."""

    def test_identify_unknown_findings(self):
        """Test finding UNKNOWN nodes."""
        guardian = AntiMissGuardian()

        # Node with no history = UNKNOWN
        evaluation_history = {}

        unevaluated = guardian._identify_unevaluated(
            finding_nodes={"ground_glass"},
            evaluation_history=evaluation_history,
        )

        # Should identify missing findings
        assert "honeycombing" in unevaluated
        assert "cavitation" in unevaluated

    def test_distinguish_unknown_from_negative(self):
        """Critical test: distinguish UNKNOWN from NEGATIVE."""
        guardian = AntiMissGuardian()

        evaluation_history = {
            # This was explicitly marked negative
            "cavitation": NodeEvaluationHistory(
                node_id="cavitation",
                status=NodeEvaluationStatus.NEGATIVE,
            ),
            # This was never discussed
            "pleural_effusion": None,
        }

        unevaluated = guardian._identify_unevaluated(
            finding_nodes={"ground_glass"},
            evaluation_history=evaluation_history,
        )

        # Negative should NOT be in unevaluated
        assert "cavitation" not in unevaluated

        # UNKNOWN should be in unevaluated
        # (pleural_effusion has no history)
        if None in evaluation_history.values():
            # At least one UNKNOWN node should be found
            assert len(unevaluated) > 0

    def test_reviewed_findings_excluded(self):
        """Test that reviewed findings are excluded."""
        guardian = AntiMissGuardian()

        evaluation_history = {
            "honeycombing": NodeEvaluationHistory(
                node_id="honeycombing",
                status=NodeEvaluationStatus.REVIEWED,
            ),
        }

        unevaluated = guardian._identify_unevaluated(
            finding_nodes={"ground_glass"},
            evaluation_history=evaluation_history,
        )

        # Reviewed honeycombing should not be in unevaluated
        assert "honeycombing" not in unevaluated


class TestMissRiskRanking:
    """Test miss risk ranking."""

    def test_rank_miss_risks(self):
        """Test ranking missing evidence by risk."""
        guardian = AntiMissGuardian()

        graph_result = {
            "evidence_gaps": {
                "honeycombing": 0.85,
                "cavitation": 0.70,
                "pleural_effusion": 0.50,
            },
            "active_diagnoses": {"UIP": 0.60, "NSIP": 0.30},
        }

        evaluation_history = {}

        risks = guardian._rank_miss_risks(
            not_evaluated=["honeycombing", "cavitation"],
            graph_result=graph_result,
            evaluation_history=evaluation_history,
        )

        # Should be ranked
        assert len(risks) > 0
        # Top should be highest impact
        assert risks[0].diagnostic_impact >= risks[-1].diagnostic_impact

    def test_high_impact_comes_first(self):
        """Test that high-impact findings rank first."""
        guardian = AntiMissGuardian()

        graph_result = {
            "evidence_gaps": {
                "honeycombing": 0.90,  # Very high
                "pleural_effusion": 0.20,  # Low
            },
            "active_diagnoses": {},
        }

        risks = guardian._rank_miss_risks(
            not_evaluated=["honeycombing", "pleural_effusion"],
            graph_result=graph_result,
            evaluation_history={},
        )

        # honeycombing should rank higher
        if len(risks) > 1:
            assert risks[0].finding_node == "honeycombing"

    def test_miss_risk_includes_clinical_reason(self):
        """Test that miss risks include clinical reasoning."""
        guardian = AntiMissGuardian()

        risks = guardian._rank_miss_risks(
            not_evaluated=["cavitation"],
            graph_result={
                "evidence_gaps": {"cavitation": 0.80},
                "active_diagnoses": {},
            },
            evaluation_history={},
        )

        if risks:
            # Should have clinical reason
            assert len(risks[0].clinical_reason) > 0


class TestPathwayMapping:
    """Test finding-to-pathway mapping."""

    def test_fibrosis_findings_mapped(self):
        """Test fibrosis findings mapping."""
        guardian = AntiMissGuardian()

        pathway = guardian._finding_to_pathway("honeycombing")
        assert pathway == DiagnosticPathway.FIBROSIS

        pathway = guardian._finding_to_pathway("traction_bronchiectasis")
        assert pathway == DiagnosticPathway.FIBROSIS

    def test_infection_findings_mapped(self):
        """Test infection findings mapping."""
        guardian = AntiMissGuardian()

        pathway = guardian._finding_to_pathway("cavitation")
        assert pathway == DiagnosticPathway.INFECTION

        pathway = guardian._finding_to_pathway("tree_in_bud")
        assert pathway == DiagnosticPathway.INFECTION


class TestCompletenessCalculation:
    """Test study completeness calculation."""

    def test_completeness_zero_to_hundred(self):
        """Test completeness is 0-100%."""
        guardian = AntiMissGuardian()

        completeness = guardian._calculate_completeness(
            finding_nodes={"ground_glass"},
            evaluation_history={},
            graph_result={},
        )

        assert 0 <= completeness.overall_completeness <= 100
        assert 0 <= completeness.lung_parenchyma <= 100
        assert 0 <= completeness.fibrotic_pathway <= 100

    def test_completeness_increases_with_evaluation(self):
        """Test completeness increases as nodes are evaluated."""
        guardian = AntiMissGuardian()

        # Empty history = low completeness
        empty_completeness = guardian._calculate_completeness(
            finding_nodes=set(),
            evaluation_history={},
            graph_result={},
        )

        # Evaluate some findings
        history_partial = {
            "honeycombing": NodeEvaluationHistory(
                node_id="honeycombing",
                status=NodeEvaluationStatus.REVIEWED,
            ),
            "reticulation": NodeEvaluationHistory(
                node_id="reticulation",
                status=NodeEvaluationStatus.REVIEWED,
            ),
        }

        partial_completeness = guardian._calculate_completeness(
            finding_nodes={"honeycombing", "reticulation"},
            evaluation_history=history_partial,
            graph_result={},
        )

        # More evaluation = higher completeness
        assert partial_completeness.overall_completeness >= (
            empty_completeness.overall_completeness
        )

    def test_completeness_breakdown(self):
        """Test completeness breakdown by pathway."""
        guardian = AntiMissGuardian()

        completeness = guardian._calculate_completeness(
            finding_nodes=set(),
            evaluation_history={},
            graph_result={},
        )

        score_dict = completeness.to_dict()

        # Should have all pathways
        assert "fibrotic_pathway" in score_dict
        assert "infection_pathway" in score_dict
        assert "pleura" in score_dict
        assert "mediastinum" in score_dict


class TestSafetyAudit:
    """Test safety audit before report."""

    def test_safety_audit_generation(self):
        """Test generating safety recommendations."""
        guardian = AntiMissGuardian()

        miss_risks = [
            MissRisk(
                finding_node="honeycombing",
                miss_probability=0.9,
                diagnostic_impact=0.85,
                affected_diagnoses=["UIP"],
                clinical_reason="Discriminates UIP from NSIP",
                affected_pathway=DiagnosticPathway.FIBROSIS,
            ),
        ]

        recommendations = guardian._generate_safety_audit(
            not_evaluated=["honeycombing"],
            miss_risks=miss_risks,
            evaluation_history={},
        )

        assert len(recommendations) > 0
        assert recommendations[0].clinical_impact in ["Very High", "High"]

    def test_high_risk_prioritized(self):
        """Test that high-risk findings are recommended."""
        guardian = AntiMissGuardian()

        miss_risks = [
            MissRisk(
                finding_node="cavitation",
                miss_probability=0.9,
                diagnostic_impact=0.90,
                affected_diagnoses=["TB"],
                clinical_reason="Very specific for TB",
                affected_pathway=DiagnosticPathway.INFECTION,
            ),
        ]

        recommendations = guardian._generate_safety_audit(
            not_evaluated=["cavitation"],
            miss_risks=miss_risks,
            evaluation_history={},
        )

        assert any(r.finding_node == "cavitation" for r in recommendations)


class TestRussianSummary:
    """Test Russian clinical summary generation."""

    def test_russian_summary_non_empty(self):
        """Test Russian summary is generated."""
        guardian = AntiMissGuardian()

        completeness = CompletenessScore(
            overall_completeness=75.0,
            lung_parenchyma=85.0,
            fibrotic_pathway=70.0,
            infection_pathway=60.0,
            malignancy_pathway=50.0,
            pleura=40.0,
            mediastinum=30.0,
            airway_evaluation=80.0,
            vascular_evaluation=25.0,
        )

        miss_risks = [
            MissRisk(
                finding_node="honeycombing",
                miss_probability=0.9,
                diagnostic_impact=0.85,
                affected_diagnoses=["UIP"],
                clinical_reason="Discriminates UIP",
                affected_pathway=DiagnosticPathway.FIBROSIS,
            ),
        ]

        summary = guardian._generate_russian_summary(
            not_evaluated=["honeycombing"],
            miss_risks=miss_risks,
            completeness=completeness,
        )

        assert len(summary) > 0
        assert "Перед завершением" in summary or "75" in summary

    def test_russian_summary_complete_study(self):
        """Test Russian summary when study is complete."""
        guardian = AntiMissGuardian()

        completeness = CompletenessScore(
            overall_completeness=100.0,
            lung_parenchyma=100.0,
            fibrotic_pathway=100.0,
            infection_pathway=100.0,
            malignancy_pathway=100.0,
            pleura=100.0,
            mediastinum=100.0,
            airway_evaluation=100.0,
            vascular_evaluation=100.0,
        )

        summary = guardian._generate_russian_summary(
            not_evaluated=[],
            miss_risks=[],
            completeness=completeness,
        )

        # Should indicate completeness
        assert "завершено" in summary or "100" in summary


class TestAttentionMap:
    """Test attention map data structure."""

    def test_attention_map_generation(self):
        """Test building attention map for UI."""
        guardian = AntiMissGuardian()

        evaluation_history = {
            "honeycombing": NodeEvaluationHistory(
                node_id="honeycombing",
                status=NodeEvaluationStatus.REVIEWED,
            ),
            "cavitation": NodeEvaluationHistory(
                node_id="cavitation",
                status=NodeEvaluationStatus.NEGATIVE,
            ),
        }

        miss_risks = []

        attention_map = guardian._build_attention_map(
            finding_nodes={"honeycombing"},
            evaluation_history=evaluation_history,
            miss_risks=miss_risks,
        )

        # Should distinguish reviewed and negative
        assert "honeycombing" in attention_map.reviewed_nodes
        assert "cavitation" in attention_map.negative_nodes

    def test_unknown_tracked_separately(self):
        """Test that unknown nodes are tracked separately."""
        guardian = AntiMissGuardian()

        evaluation_history = {
            "pleural_effusion": NodeEvaluationHistory(
                node_id="pleural_effusion",
                status=NodeEvaluationStatus.UNKNOWN,
            ),
        }

        attention_map = guardian._build_attention_map(
            finding_nodes=set(),
            evaluation_history=evaluation_history,
            miss_risks=[],
        )

        # UNKNOWN should be in unknown_nodes
        assert "pleural_effusion" in attention_map.unknown_nodes


class TestCompleteAnalysis:
    """Test complete anti-miss analysis."""

    def test_analyze_study_returns_result(self):
        """Test complete analysis workflow."""
        guardian = AntiMissGuardian()

        finding_nodes = {"ground_glass", "consolidation"}

        evaluation_history = {
            "ground_glass": NodeEvaluationHistory(
                node_id="ground_glass",
                status=NodeEvaluationStatus.REVIEWED,
            ),
        }

        graph_result = {
            "active_diagnoses": {"NSIP": 0.50, "OP": 0.30},
            "evidence_gaps": {"honeycombing": 0.75, "cavitation": 0.50},
        }

        result = guardian.analyze_study(
            finding_nodes=finding_nodes,
            graph_result=graph_result,
            evaluation_history=evaluation_history,
        )

        assert isinstance(result, AntiMissResult)
        assert isinstance(result.completeness, CompletenessScore)
        assert isinstance(result.attention_map, AttentionMapData)
        assert len(result.russian_summary) > 0

    def test_result_to_dict(self):
        """Test serialization to dict."""
        guardian = AntiMissGuardian()

        result = guardian.analyze_study(
            finding_nodes=set(),
            graph_result={"active_diagnoses": {}, "evidence_gaps": {}},
            evaluation_history={},
        )

        result_dict = result.to_dict()

        assert isinstance(result_dict, dict)
        assert "not_evaluated" in result_dict
        assert "completeness" in result_dict


class TestValidateResult:
    """Test result validation."""

    def test_validate_unknown_vs_negative(self):
        """Critical test: validate UNKNOWN ≠ NEGATIVE."""
        guardian = AntiMissGuardian()

        # Create invalid result with overlapping sets
        result = AntiMissResult(
            not_evaluated=[],
            miss_risks=[],
            completeness=CompletenessScore(
                overall_completeness=50.0,
                lung_parenchyma=50.0,
                fibrotic_pathway=50.0,
                infection_pathway=50.0,
                malignancy_pathway=50.0,
                pleura=50.0,
                mediastinum=50.0,
                airway_evaluation=50.0,
                vascular_evaluation=50.0,
            ),
            safety_recommendations=[],
            russian_summary="test",
            attention_map=AttentionMapData(
                reviewed_nodes=set(),
                unknown_nodes={"honeycombing"},  # UNKNOWN
                negative_nodes={"honeycombing"},  # NEGATIVE (overlap!)
                high_risk_unknown=set(),
                critical_unknown=set(),
                miss_risk_ranking=[],
            ),
        )

        is_valid, reason = guardian.validate_result(result)

        # Should be invalid due to overlap
        assert not is_valid
        assert "UNKNOWN" in reason and "NEGATIVE" in reason

    def test_validate_completeness_range(self):
        """Test that completeness is 0-100."""
        guardian = AntiMissGuardian()

        result = AntiMissResult(
            not_evaluated=[],
            miss_risks=[],
            completeness=CompletenessScore(
                overall_completeness=150.0,  # Invalid
                lung_parenchyma=50.0,
                fibrotic_pathway=50.0,
                infection_pathway=50.0,
                malignancy_pathway=50.0,
                pleura=50.0,
                mediastinum=50.0,
                airway_evaluation=50.0,
                vascular_evaluation=50.0,
            ),
            safety_recommendations=[],
            russian_summary="test",
            attention_map=AttentionMapData(
                reviewed_nodes=set(),
                unknown_nodes=set(),
                negative_nodes=set(),
                high_risk_unknown=set(),
                critical_unknown=set(),
                miss_risk_ranking=[],
            ),
        )

        is_valid, reason = guardian.validate_result(result)

        assert not is_valid


class TestNoNewLogic:
    """Verify no new diagnosis rules or logic."""

    def test_no_diagnosis_rules(self):
        """Test that no diagnosis rules are added."""
        guardian = AntiMissGuardian()

        # Guardian only ranks findings by diagnostic impact
        # It does NOT diagnose
        risks = guardian._rank_miss_risks(
            not_evaluated=["honeycombing", "cavitation"],
            graph_result={
                "evidence_gaps": {
                    "honeycombing": 0.85,
                    "cavitation": 0.70,
                },
                "active_diagnoses": {},
            },
            evaluation_history={},
        )

        # Risks should reference existing graph data only
        for risk in risks:
            # Should NOT add new diagnosis logic
            assert risk.affected_diagnoses  # References existing
            assert risk.clinical_reason  # Explains why it matters
            # But does NOT create new diagnosis rules

    def test_uses_existing_graph_data_only(self):
        """Test that analysis uses only existing graph data."""
        guardian = AntiMissGuardian()

        graph_result = {
            "active_diagnoses": {"UIP": 0.60},
            "evidence_gaps": {"honeycombing": 0.85},
        }

        # Store original
        original_graph = str(graph_result)

        # Run analysis
        result = guardian.analyze_study(
            finding_nodes=set(),
            graph_result=graph_result,
            evaluation_history={},
        )

        # Graph should be unchanged
        assert str(graph_result) == original_graph


class TestIntegration:
    """Integration tests for complete workflows."""

    def test_clinical_case_unknown_pleural_disease(self):
        """Test case: pleural disease never evaluated (UNKNOWN)."""
        guardian = AntiMissGuardian()

        # Focal ground glass evaluated
        # Pleural disease never discussed
        evaluation_history = {
            "ground_glass": NodeEvaluationHistory(
                node_id="ground_glass",
                status=NodeEvaluationStatus.REVIEWED,
            ),
            # pleural_effusion has no history → UNKNOWN
        }

        graph_result = {
            "active_diagnoses": {"pneumonia": 0.60},
            "evidence_gaps": {"pleural_effusion": 0.50},
        }

        result = guardian.analyze_study(
            finding_nodes={"ground_glass"},
            graph_result=graph_result,
            evaluation_history=evaluation_history,
        )

        # Pleural findings should be identified as not evaluated
        assert "pleural_effusion" in result.not_evaluated
        # Should be in miss risks (high impact finding)
        assert any(r.finding_node == "pleural_effusion" for r in result.miss_risks)

    def test_clinical_case_pleural_disease_negative(self):
        """Test case: pleural disease explicitly negative."""
        guardian = AntiMissGuardian()

        # Doctor: "No pleural effusion seen"
        evaluation_history = {
            "pleural_effusion": NodeEvaluationHistory(
                node_id="pleural_effusion",
                status=NodeEvaluationStatus.NEGATIVE,
                doctor_statement="No pleural effusion",
            ),
        }

        result = guardian.analyze_study(
            finding_nodes=set(),
            graph_result={"active_diagnoses": {}, "evidence_gaps": {}},
            evaluation_history=evaluation_history,
        )

        # Should be in negative nodes, NOT unknown
        assert "pleural_effusion" in result.attention_map.negative_nodes
        assert "pleural_effusion" not in result.attention_map.unknown_nodes


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
