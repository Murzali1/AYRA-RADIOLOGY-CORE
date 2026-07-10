"""
Integration tests for ContradictionDetector with CognitiveSession (Phase 2B)
"""

import pytest
from src.core.cognitive_layer import (
    CognitiveSession,
    ContradictionRule,
    ContradictionType,
    ContradictionSeverity,
    KnowledgeNode,
    NodeType,
    ActivationEventType,
)


class TestContradictionInSession:
    """Test contradiction detection in session"""

    def test_add_contradiction_rule_to_session(self):
        """Verify rules can be added to session"""
        session = CognitiveSession("case_001")
        session.start()

        rule = ContradictionRule(
            id="rule_1",
            contradiction_type=ContradictionType.MUTUAL_EXCLUSION,
            severity=ContradictionSeverity.HIGH,
        )

        assert session.add_contradiction_rule(rule)

    def test_detect_contradictions_in_session(self):
        """Verify contradictions can be detected in session"""
        session = CognitiveSession("case_001")
        session.start()

        knowledge = {
            "dilated": KnowledgeNode(
                id="dilated",
                type=NodeType.FINDING,
                label="Dilated",
                mutually_exclusive_group="state",
            ),
            "compressed": KnowledgeNode(
                id="compressed",
                type=NodeType.FINDING,
                label="Compressed",
                mutually_exclusive_group="state",
            ),
        }
        session.knowledge_nodes = knowledge

        session.initialize_nodes(["dilated", "compressed"])
        session.update_activation("dilated", 0.9)
        session.update_activation("compressed", 0.8)
        session.step()

        report = session.detect_contradictions()

        assert report is not None
        assert len(report.contradictions) >= 1

    def test_get_active_contradictions(self):
        """Verify can get active contradictions"""
        session = CognitiveSession("case_001")
        session.start()

        knowledge = {
            "dilated": KnowledgeNode(
                id="dilated",
                type=NodeType.FINDING,
                label="Dilated",
                mutually_exclusive_group="state",
            ),
            "compressed": KnowledgeNode(
                id="compressed",
                type=NodeType.FINDING,
                label="Compressed",
                mutually_exclusive_group="state",
            ),
        }
        session.knowledge_nodes = knowledge

        session.initialize_nodes(["dilated", "compressed"])
        session.update_activation("dilated", 0.9)
        session.update_activation("compressed", 0.8)

        contradictions = session.get_active_contradictions()
        assert isinstance(contradictions, list)

    def test_resolve_contradiction(self):
        """Verify contradictions can be resolved"""
        session = CognitiveSession("case_001")
        session.start()

        knowledge = {
            "dilated": KnowledgeNode(
                id="dilated",
                type=NodeType.FINDING,
                label="Dilated",
                mutually_exclusive_group="state",
            ),
            "compressed": KnowledgeNode(
                id="compressed",
                type=NodeType.FINDING,
                label="Compressed",
                mutually_exclusive_group="state",
            ),
        }
        session.knowledge_nodes = knowledge

        session.initialize_nodes(["dilated", "compressed"])
        session.update_activation("dilated", 0.9)
        session.update_activation("compressed", 0.8)

        report = session.detect_contradictions()

        if report.contradictions:
            contradiction_id = report.contradictions[0].id
            assert session.resolve_contradiction(contradiction_id)


class TestContradictionWithRequiredEvidence:
    """Test required evidence conflicts"""

    def test_required_evidence_missing(self):
        """Verify missing required evidence creates conflict"""
        session = CognitiveSession("case_002")
        session.start()

        knowledge = {
            "mass": KnowledgeNode(
                id="mass",
                type=NodeType.DIAGNOSIS,
                label="Mass",
                required_evidence=["edema"],
            ),
            "edema": KnowledgeNode(
                id="edema",
                type=NodeType.FINDING,
                label="Edema",
            ),
        }
        session.knowledge_nodes = knowledge

        session.initialize_nodes(["mass", "edema"])
        session.update_activation("mass", 0.8)
        session.update_activation("edema", 0.1)

        report = session.detect_contradictions()

        assert len(report.contradictions) >= 1
        assert any(
            c.contradiction_type == ContradictionType.REQUIRED_EVIDENCE_MISSING
            for c in report.contradictions
        )


class TestContradictionWithForbiddenEvidence:
    """Test forbidden evidence conflicts"""

    def test_forbidden_evidence_present(self):
        """Verify forbidden evidence creates conflict"""
        session = CognitiveSession("case_003")
        session.start()

        knowledge = {
            "infection": KnowledgeNode(
                id="infection",
                type=NodeType.DIAGNOSIS,
                label="Infection",
                forbidden_evidence=["chronic"],
            ),
            "chronic": KnowledgeNode(
                id="chronic",
                type=NodeType.FINDING,
                label="Chronic",
            ),
        }
        session.knowledge_nodes = knowledge

        session.initialize_nodes(["infection", "chronic"])
        session.update_activation("infection", 0.7)
        session.update_activation("chronic", 0.8)

        report = session.detect_contradictions()

        assert len(report.contradictions) >= 1
        assert any(
            c.contradiction_type == ContradictionType.FORBIDDEN_EVIDENCE_PRESENT
            for c in report.contradictions
        )


class TestContradictionSessionCleanup:
    """Test cleanup on session reset"""

    def test_contradictions_cleared_on_reset(self):
        """Verify contradictions cleared when session reset"""
        session = CognitiveSession("case_004")
        session.start()

        knowledge = {
            "dilated": KnowledgeNode(
                id="dilated",
                type=NodeType.FINDING,
                label="Dilated",
                mutually_exclusive_group="state",
            ),
            "compressed": KnowledgeNode(
                id="compressed",
                type=NodeType.FINDING,
                label="Compressed",
                mutually_exclusive_group="state",
            ),
        }
        session.knowledge_nodes = knowledge

        session.initialize_nodes(["dilated", "compressed"])
        session.update_activation("dilated", 0.9)
        session.update_activation("compressed", 0.8)

        report1 = session.detect_contradictions()
        assert len(report1.contradictions) > 0

        session.reset()
        session.start()
        session.knowledge_nodes = knowledge
        report2 = session.detect_contradictions()
        assert len(report2.contradictions) == 0


class TestContradictionStats:
    """Test contradiction statistics"""

    def test_contradictions_in_session_stats(self):
        """Verify contradiction stats in session statistics"""
        session = CognitiveSession("case_005")
        session.start()

        knowledge = {
            "dilated": KnowledgeNode(
                id="dilated",
                type=NodeType.FINDING,
                label="Dilated",
                mutually_exclusive_group="state",
            ),
            "compressed": KnowledgeNode(
                id="compressed",
                type=NodeType.FINDING,
                label="Compressed",
                mutually_exclusive_group="state",
            ),
        }
        session.knowledge_nodes = knowledge

        session.initialize_nodes(["dilated", "compressed"])
        session.update_activation("dilated", 0.9)
        session.update_activation("compressed", 0.8)

        stats = session.get_session_stats()
        assert "contradictions" in stats
        assert "active_contradictions" in stats["contradictions"]


class TestContradictionReportSerialization:
    """Test report serialization"""

    def test_contradiction_report_to_dict(self):
        """Verify contradiction report can be serialized"""
        session = CognitiveSession("case_006")
        session.start()

        knowledge = {
            "dilated": KnowledgeNode(
                id="dilated",
                type=NodeType.FINDING,
                label="Dilated",
                mutually_exclusive_group="state",
            ),
            "compressed": KnowledgeNode(
                id="compressed",
                type=NodeType.FINDING,
                label="Compressed",
                mutually_exclusive_group="state",
            ),
        }
        session.knowledge_nodes = knowledge

        session.initialize_nodes(["dilated", "compressed"])
        session.update_activation("dilated", 0.9)
        session.update_activation("compressed", 0.8)

        report_dict = session.get_contradiction_report()

        assert isinstance(report_dict, dict)
        assert "count" in report_dict
        assert "highest_severity" in report_dict
        assert "blocks_output" in report_dict


class TestRegressionPhase1:
    """Test Phase 1 regression"""

    def test_phase1_still_works(self):
        """Verify Phase 1 activation history still works"""
        session = CognitiveSession("case_007")
        session.start()

        session.initialize_nodes(["node_a", "node_b"])
        session.update_activation(
            "node_a",
            0.8,
            reason="TEST",
            event_type=ActivationEventType.INITIAL_INPUT,
        )
        session.step()

        assert session.get_activation("node_a") == 0.8
        assert len(session.activations) == 2


class TestRegressionPhase2A:
    """Test Phase 2A regression"""

    def test_phase2a_context_still_works(self):
        """Verify Phase 2A context engine still works"""
        from src.core.cognitive_layer import ContextFact, ContextType

        session = CognitiveSession("case_008")
        session.start()

        fact = ContextFact(
            id="ctx_1",
            type=ContextType.STUDY,
            value="noncontrast",
            confidence=1.0,
            source="imaging",
        )

        assert session.add_context(fact)
        assert len(session.get_context()) == 1
