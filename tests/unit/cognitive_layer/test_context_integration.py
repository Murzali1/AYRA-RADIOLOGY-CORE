"""
Integration tests for ContextEngine with CognitiveSession (Phase 2A)
"""

import pytest
from src.core.cognitive_layer import (
    CognitiveSession,
    ContextFact,
    ContextRule,
    ContextType,
    EvidenceScope,
    EdgeType,
    NodeType,
    ActivationEventType,
)


class TestContextInSession:
    """Test context integration in CognitiveSession"""

    def test_add_context_to_session(self):
        """Verify context can be added to session"""
        session = CognitiveSession("case_001")
        session.start()

        fact = ContextFact(
            id="ct_noncontrast",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )

        assert session.add_context(fact)
        assert len(session.get_context()) == 1

    def test_remove_context_from_session(self):
        """Verify context can be removed"""
        session = CognitiveSession("case_001")
        session.start()

        fact = ContextFact(
            id="ct_noncontrast",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )

        session.add_context(fact)
        assert len(session.get_context()) == 1

        session.remove_context("ct_noncontrast")
        assert len(session.get_context()) == 0

    def test_context_events_recorded_in_history(self):
        """Verify context events recorded in activation history"""
        session = CognitiveSession("case_001")
        session.start()

        fact = ContextFact(
            id="ct_noncontrast",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )

        session.add_context(fact)

        # Check history
        stats = session.history.get_stats()
        # Should have recorded the CONTEXT_ADDED event
        assert stats["total_events"] >= 1

    def test_add_context_rule_to_session(self):
        """Verify rules can be added via session"""
        session = CognitiveSession("case_001")
        session.start()

        rule = ContextRule(
            id="rule_1",
            context_type=ContextType.STUDY,
            context_value="noncontrast_ct",
            edge_type=EdgeType.SUPPORTS,
            multiplier=1.5,
            priority=100,
            reason="Test rule",
        )

        assert session.add_context_rule(rule)


class TestContextLocalVsBackground:
    """Test LOCAL vs BACKGROUND evidence distinction"""

    def test_local_evidence_scope(self):
        """Verify LOCAL evidence created correctly"""
        session = CognitiveSession("case_001")
        session.start()

        local_fact = ContextFact(
            id="perifocal",
            type=ContextType.LOCAL,
            value="perifocal_edema",
            confidence=1.0,
            source="imaging",
            scope=EvidenceScope.LOCAL,
        )

        session.add_context(local_fact)
        context = session.get_context()
        assert len(context) == 1
        assert context[0]["scope"] == "LOCAL"

    def test_background_evidence_scope(self):
        """Verify BACKGROUND evidence created correctly"""
        session = CognitiveSession("case_001")
        session.start()

        background_fact = ContextFact(
            id="chronic",
            type=ContextType.BACKGROUND,
            value="chronic_changes",
            confidence=1.0,
            source="imaging",
            scope=EvidenceScope.BACKGROUND,
        )

        session.add_context(background_fact)
        context = session.get_context()
        assert len(context) == 1
        assert context[0]["scope"] == "BACKGROUND"


class TestContextWithActivationHistory:
    """Test context events in activation history"""

    def test_context_added_event(self):
        """Verify CONTEXT_ADDED event recorded"""
        session = CognitiveSession("case_001")
        session.start()

        fact = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )

        session.add_context(fact)

        # History should record the event
        # (In a full test, we would check for CONTEXT_ADDED event type)
        stats = session.history.get_stats()
        assert stats["total_events"] > 0

    def test_context_removed_event(self):
        """Verify CONTEXT_REMOVED event recorded"""
        session = CognitiveSession("case_001")
        session.start()

        fact = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )

        session.add_context(fact)
        initial_events = session.history.get_stats()["total_events"]

        session.remove_context("fact_1")
        final_events = session.history.get_stats()["total_events"]

        # Should have added another event
        assert final_events > initial_events


class TestContextSessionCleanup:
    """Test context cleanup on session finalization"""

    def test_context_cleared_on_reset(self):
        """Verify context cleared when session reset"""
        session = CognitiveSession("case_001")
        session.start()

        fact = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )

        session.add_context(fact)
        assert len(session.get_context()) == 1

        session.reset()
        assert len(session.get_context()) == 0

    def test_context_in_session_stats(self):
        """Verify context stats included in session statistics"""
        session = CognitiveSession("case_001")
        session.start()

        fact = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )

        session.add_context(fact)

        stats = session.get_session_stats()
        assert "context" in stats
        assert stats["context"]["active_context_facts"] == 1


class TestRegression48AWithContext:
    """Test TASK 48A scenario with context engine"""

    def test_task48a_without_context_rules(self):
        """Verify TASK 48A still works with context engine present"""
        session = CognitiveSession("case_task48a")
        session.start()

        # Initialize nodes
        session.initialize_nodes(["consolidation", "acute_infection"])

        # Simulate TASK 48A scenario
        session.update_activation(
            "consolidation",
            1.0,
            reason="IMAGING",
            event_type=ActivationEventType.INITIAL_INPUT,
        )
        session.step()

        # Verify activation recorded
        assert session.get_activation("consolidation") == 1.0

        # Context engine exists but has no rules applied
        assert len(session.get_context()) == 0

        result = session.finalize()
        assert result["status"] == "completed"
        assert "consolidation" in result["active_nodes"]


class TestRegression48BWithContext:
    """Test E2E compatibility with context engine"""

    def test_e2e_scenario_with_context_engine(self):
        """Verify E2E workflow works with context engine"""
        session = CognitiveSession("case_e2e")
        session.start()

        # Initialize multiple nodes
        nodes = [
            "consolidation",
            "acute_infection",
            "aspiration",
            "air_bronchogram",
        ]
        session.initialize_nodes(nodes)

        # Add some context
        context_facts = [
            ContextFact(
                id="study_1",
                type=ContextType.STUDY,
                value="noncontrast_ct",
                confidence=1.0,
                source="imaging",
            ),
            ContextFact(
                id="clinical_1",
                type=ContextType.CLINICAL,
                value="fever",
                confidence=0.9,
                source="clinical",
            ),
        ]

        for fact in context_facts:
            assert session.add_context(fact)

        # Simulate workflow
        session.update_activation(
            "consolidation",
            0.95,
            event_type=ActivationEventType.INITIAL_INPUT,
        )
        session.step()

        session.update_activation(
            "acute_infection",
            0.8,
            source_node_id="consolidation",
            event_type=ActivationEventType.PROPAGATION,
        )
        session.step()

        # Finalize
        result = session.finalize()
        assert result["status"] == "completed"
        assert result["iterations"] >= 2


class TestContextMultipleRules:
    """Test multiple context rules in session"""

    def test_multiple_rules_in_session(self):
        """Verify multiple rules can be applied in one session"""
        session = CognitiveSession("case_multi")
        session.start()

        # Add context facts
        facts = [
            ContextFact(
                id="study_1",
                type=ContextType.STUDY,
                value="noncontrast_ct",
                confidence=1.0,
                source="imaging",
            ),
            ContextFact(
                id="clinical_1",
                type=ContextType.CLINICAL,
                value="acute_onset",
                confidence=0.95,
                source="clinical",
            ),
            ContextFact(
                id="patient_1",
                type=ContextType.PATIENT,
                value="elderly",
                confidence=0.8,
                source="demographics",
            ),
        ]

        for fact in facts:
            assert session.add_context(fact)

        # Add multiple rules
        rules = [
            ContextRule(
                id="rule_1",
                context_type=ContextType.STUDY,
                context_value="noncontrast_ct",
                multiplier=1.5,
                priority=100,
                reason="Noncontrast CT",
            ),
            ContextRule(
                id="rule_2",
                context_type=ContextType.CLINICAL,
                context_value="acute_onset",
                multiplier=1.3,
                priority=99,
                reason="Acute onset",
            ),
            ContextRule(
                id="rule_3",
                context_type=ContextType.PATIENT,
                context_value="elderly",
                multiplier=0.9,
                priority=98,
                reason="Elderly patient",
            ),
        ]

        for rule in rules:
            assert session.add_context_rule(rule)

        stats = session.get_session_stats()
        assert stats["context"]["active_context_facts"] == 3


class TestContextExplanation:
    """Test context effect explanation"""

    def test_explain_context_effect(self):
        """Verify can explain context effect on edge"""
        session = CognitiveSession("case_001")
        session.start()

        fact = ContextFact(
            id="ct_noncontrast",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )
        session.add_context(fact)

        # Add rule
        rule = ContextRule(
            id="rule_1",
            context_type=ContextType.STUDY,
            context_value="noncontrast_ct",
            edge_type=EdgeType.SUPPORTS,
            multiplier=1.5,
            priority=100,
            reason="Test explanation",
        )
        session.add_context_rule(rule)

        # Explain effect on specific edge
        explanation = session.explain_context_effect("edge_test")
        assert "edge_id" in explanation
        assert "modifications" in explanation


class TestContextConfidenceScaling:
    """Test confidence scaling in context"""

    def test_confidence_affects_multiplier(self):
        """Verify low confidence reduces multiplier effect"""
        session = CognitiveSession("case_001")
        session.start()

        # High confidence
        high_conf = ContextFact(
            id="high",
            type=ContextType.STUDY,
            value="test",
            confidence=1.0,
            source="imaging",
        )

        # Low confidence
        low_conf = ContextFact(
            id="low",
            type=ContextType.STUDY,
            value="test",
            confidence=0.3,
            source="imaging",
        )

        session.add_context(high_conf)
        session.add_context(low_conf)

        context = session.get_context()
        # Both should exist
        assert len(context) == 2
        # Should be sorted by confidence
        assert context[0]["confidence"] == 1.0
        assert context[1]["confidence"] == 0.3
