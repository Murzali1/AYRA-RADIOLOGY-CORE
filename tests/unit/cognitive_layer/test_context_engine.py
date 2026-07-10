"""
Unit tests for ContextEngine (Phase 2A)
"""

import pytest
from src.core.cognitive_layer import (
    ContextEngine,
    ContextFact,
    ContextRule,
    ContextEngineConfig,
    ContextType,
    EvidenceScope,
    KnowledgeEdge,
    KnowledgeNode,
    EdgeType,
    NodeType,
)


class TestContextEngineIsolation:
    """Test 1: Context isolation between sessions"""

    def test_context_isolation(self):
        """Verify context of one engine doesn't affect another"""
        engine1 = ContextEngine()
        engine2 = ContextEngine()

        fact1 = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )

        engine1.add_context(fact1)

        assert len(engine1.get_active_context()) == 1
        assert len(engine2.get_active_context()) == 0


class TestBaseWeightPreservation:
    """Test 2: Base weights are never modified"""

    def test_base_weight_preservation(self):
        """Verify KnowledgeEdge base weight unchanged"""
        edge = KnowledgeEdge(
            id="edge_1",
            source_id="node_a",
            target_id="node_b",
            type=EdgeType.SUPPORTS,
            weight=0.7,
        )

        original_weight = edge.weight
        engine = ContextEngine()

        fact = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )
        engine.add_context(fact)

        # Calculate effective weight (which may differ)
        effective = engine.calculate_effective_weight(edge)

        # Original weight should not change
        assert edge.weight == original_weight
        # Effective weight might differ if rules were applied
        # (in this case, no rules match, so effective == original)


class TestPositiveModulation:
    """Test 3: Context amplifies matching edge"""

    def test_positive_modulation(self):
        """Verify context can amplify edge weight"""
        engine = ContextEngine()

        fact = ContextFact(
            id="ct_noncontrast",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )
        engine.add_context(fact)

        rule = ContextRule(
            id="rule_1",
            context_type=ContextType.STUDY,
            context_value="noncontrast_ct",
            edge_type=EdgeType.SUPPORTS,
            multiplier=1.5,
            priority=100,
            reason="Hyperdensity more specific in noncontrast",
        )
        engine.add_rule(rule)

        edge = KnowledgeEdge(
            id="edge_hyperdensity_hemorrhage",
            source_id="hyperdensity",
            target_id="hemorrhage",
            type=EdgeType.SUPPORTS,
            weight=0.6,
        )

        effective = engine.calculate_effective_weight(edge)
        assert effective == pytest.approx(0.6 * 1.5, abs=1e-6)
        assert effective > edge.weight


class TestNegativeModulation:
    """Test 4: Context weakens matching edge"""

    def test_negative_modulation(self):
        """Verify context can weaken edge weight"""
        engine = ContextEngine()

        fact = ContextFact(
            id="ct_postcontrast",
            type=ContextType.STUDY,
            value="postcontrast_ct",
            confidence=1.0,
            source="imaging",
        )
        engine.add_context(fact)

        rule = ContextRule(
            id="rule_1",
            context_type=ContextType.STUDY,
            context_value="postcontrast_ct",
            edge_type=EdgeType.SUPPORTS,
            multiplier=0.6,
            priority=100,
            reason="Contrast can mimic hyperdensity",
        )
        engine.add_rule(rule)

        edge = KnowledgeEdge(
            id="edge_hyperdensity_hemorrhage",
            source_id="hyperdensity",
            target_id="hemorrhage",
            type=EdgeType.SUPPORTS,
            weight=0.6,
        )

        effective = engine.calculate_effective_weight(edge)
        assert effective == pytest.approx(0.6 * 0.6, abs=1e-6)
        assert effective < edge.weight


class TestLowConfidenceContext:
    """Test 5: Low-confidence context not applied"""

    def test_low_confidence_context_skipped(self):
        """Verify context below confidence threshold is skipped"""
        engine = ContextEngine()
        engine.config.require_context_confidence = 0.5

        fact = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=0.3,  # Below threshold
            source="imaging",
        )
        engine.add_context(fact)

        rule = ContextRule(
            id="rule_1",
            context_type=ContextType.STUDY,
            context_value="noncontrast_ct",
            multiplier=2.0,
            priority=100,
            reason="Strong amplification",
        )
        engine.add_rule(rule)

        edge = KnowledgeEdge(
            id="edge_1",
            source_id="node_a",
            target_id="node_b",
            type=EdgeType.SUPPORTS,
            weight=0.5,
        )

        effective = engine.calculate_effective_weight(edge)
        # Should not apply multiplier (no rules matched due to low confidence)
        assert effective == pytest.approx(0.5)


class TestConfidenceWeightedMultiplier:
    """Test 6: Multiplier proportional to confidence"""

    def test_confidence_weighted_multiplier(self):
        """Verify applied_multiplier = 1 + (rule.multiplier - 1) × confidence"""
        engine = ContextEngine()

        fact = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=0.8,
            source="imaging",
        )
        engine.add_context(fact)

        rule = ContextRule(
            id="rule_1",
            context_type=ContextType.STUDY,
            context_value="noncontrast_ct",
            edge_type=None,  # Explicitly no type restriction
            multiplier=1.5,
            priority=100,
            reason="Test",
        )
        engine.add_rule(rule)

        edge = KnowledgeEdge(
            id="edge_1",
            source_id="node_a",
            target_id="node_b",
            type=EdgeType.SUPPORTS,
            weight=1.0,
        )

        # Expected: 1 + (1.5 - 1) × 0.8 = 1.4
        effective = engine.calculate_effective_weight(edge)
        assert effective == pytest.approx(1.0 * 1.4, abs=1e-6)


class TestMultipleContextRules:
    """Test 7: Multiple rules applied predictably"""

    def test_multiple_context_rules(self):
        """Verify multiple rules multiply correctly"""
        engine = ContextEngine()

        fact1 = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )
        fact2 = ContextFact(
            id="fact_2",
            type=ContextType.CLINICAL,
            value="acute_onset",
            confidence=1.0,
            source="clinical",
        )
        engine.add_context(fact1)
        engine.add_context(fact2)

        rule1 = ContextRule(
            id="rule_1",
            context_type=ContextType.STUDY,
            context_value="noncontrast_ct",
            edge_type=None,
            multiplier=1.5,
            priority=100,
            reason="Test 1",
        )
        rule2 = ContextRule(
            id="rule_2",
            context_type=ContextType.CLINICAL,
            context_value="acute_onset",
            edge_type=None,
            multiplier=1.2,
            priority=99,
            reason="Test 2",
        )
        engine.add_rule(rule1)
        engine.add_rule(rule2)

        edge = KnowledgeEdge(
            id="edge_1",
            source_id="node_a",
            target_id="node_b",
            type=EdgeType.SUPPORTS,
            weight=1.0,
        )

        effective = engine.calculate_effective_weight(edge)
        # Should multiply both: 1.0 × 1.5 × 1.2 = 1.8
        assert effective == pytest.approx(1.8, abs=1e-6)


class TestConflictingContext:
    """Test 8: Conflicting rules combine correctly"""

    def test_conflicting_context_rules(self):
        """Verify amplifying and weakening rules multiply"""
        engine = ContextEngine()

        fact_amplify = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )
        fact_weaken = ContextFact(
            id="fact_2",
            type=ContextType.TECHNICAL,
            value="motion_artifact",
            confidence=1.0,
            source="imaging",
        )
        engine.add_context(fact_amplify)
        engine.add_context(fact_weaken)

        rule_amplify = ContextRule(
            id="rule_1",
            context_type=ContextType.STUDY,
            context_value="noncontrast_ct",
            multiplier=1.5,
            priority=100,
            reason="Amplify",
        )
        rule_weaken = ContextRule(
            id="rule_2",
            context_type=ContextType.TECHNICAL,
            context_value="motion_artifact",
            multiplier=0.5,
            priority=99,
            reason="Weaken",
        )
        engine.add_rule(rule_amplify)
        engine.add_rule(rule_weaken)

        edge = KnowledgeEdge(
            id="edge_1",
            source_id="node_a",
            target_id="node_b",
            type=EdgeType.SUPPORTS,
            weight=1.0,
        )

        effective = engine.calculate_effective_weight(edge)
        # 1.0 × 1.5 × 0.5 = 0.75
        assert effective == pytest.approx(0.75, abs=1e-6)


class TestRulePriority:
    """Test 9: More specific rules have priority"""

    def test_rule_priority_order(self):
        """Verify specific rules matched before general rules"""
        engine = ContextEngine()

        fact = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )
        engine.add_context(fact)

        # Specific rule (higher priority)
        specific_rule = ContextRule(
            id="specific",
            context_type=ContextType.STUDY,
            context_value="noncontrast_ct",
            edge_type=EdgeType.SUPPORTS,
            target_node_id="hemorrhage",
            multiplier=2.0,
            priority=1000,
            reason="Specific rule",
        )

        # General rule (lower priority)
        general_rule = ContextRule(
            id="general",
            context_type=ContextType.STUDY,
            context_value="noncontrast_ct",
            multiplier=1.2,
            priority=100,
            reason="General rule",
        )

        engine.add_rule(specific_rule)
        engine.add_rule(general_rule)

        edge = KnowledgeEdge(
            id="edge_1",
            source_id="node_a",
            target_id="hemorrhage",
            type=EdgeType.SUPPORTS,
            weight=1.0,
        )

        # Get matching rules to verify priority
        rules = engine._get_matching_rules(edge)
        assert rules[0].id == "specific"


class TestLocalEvidence:
    """Test 10: LOCAL evidence affects related hypothesis"""

    def test_local_evidence_amplification(self):
        """Verify local evidence amplifies related hypothesis"""
        engine = ContextEngine()

        # Local evidence: perifocal edema next to finding
        local_fact = ContextFact(
            id="perifocal_edema",
            type=ContextType.LOCAL,
            value="perifocal_edema_adjacent",
            confidence=1.0,
            source="imaging",
            scope=EvidenceScope.LOCAL,
        )
        engine.add_context(local_fact)

        # Rule: local edema supports mass hypothesis
        rule = ContextRule(
            id="rule_1",
            context_type=ContextType.LOCAL,
            context_value="perifocal_edema_adjacent",
            multiplier=1.8,
            priority=100,
            reason="Local edema supports focal mass",
        )
        engine.add_rule(rule)

        edge = KnowledgeEdge(
            id="edge_edema_to_mass",
            source_id="perifocal_edema",
            target_id="focal_mass",
            type=EdgeType.SUPPORTS,
            weight=0.5,
        )

        effective = engine.calculate_effective_weight(edge)
        assert effective == pytest.approx(0.5 * 1.8, abs=1e-6)


class TestBackgroundEvidence:
    """Test 11: BACKGROUND evidence doesn't auto-amplify local hypothesis"""

    def test_background_evidence_isolation(self):
        """Verify background evidence doesn't affect local diagnosis"""
        engine = ContextEngine()

        # Background evidence: chronic diffuse changes
        background_fact = ContextFact(
            id="chronic_changes",
            type=ContextType.BACKGROUND,
            value="diffuse_chronic_fibrosis",
            confidence=1.0,
            source="imaging",
            scope=EvidenceScope.BACKGROUND,
        )
        engine.add_context(background_fact)

        # Rule for LOCAL scope (should not apply to BACKGROUND)
        rule = ContextRule(
            id="rule_1",
            context_type=ContextType.LOCAL,
            context_value="perifocal_edema_adjacent",
            multiplier=2.0,
            priority=100,
            reason="Local edema effect",
        )
        engine.add_rule(rule)

        edge = KnowledgeEdge(
            id="edge_1",
            source_id="node_a",
            target_id="node_b",
            type=EdgeType.SUPPORTS,
            weight=0.5,
        )

        effective = engine.calculate_effective_weight(edge)
        # Background fact doesn't match LOCAL rule, so no amplification
        assert effective == pytest.approx(0.5)


class TestPreviewMode:
    """Test 12: Preview mode calculates without modifying GraphState"""

    def test_preview_mode_no_graph_modification(self):
        """Verify context calculations don't affect external state"""
        engine = ContextEngine()

        # Add context and rule
        fact = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )
        engine.add_context(fact)

        rule = ContextRule(
            id="rule_1",
            context_type=ContextType.STUDY,
            context_value="noncontrast_ct",
            multiplier=1.5,
            priority=100,
            reason="Test",
        )
        engine.add_rule(rule)

        edge = KnowledgeEdge(
            id="edge_1",
            source_id="node_a",
            target_id="node_b",
            type=EdgeType.SUPPORTS,
            weight=0.5,
        )

        # Calculate effective weight (preview)
        effective = engine.calculate_effective_weight(edge)

        # Edge's base weight should never change
        assert edge.weight == 0.5
        # Effective weight was calculated
        assert effective == pytest.approx(0.75)


class TestHistoryIntegration:
    """Test 13: Context events recorded in history"""

    def test_context_events_in_history(self):
        """Verify context events recorded (would be in CognitiveSession)"""
        # This test is in test_cognitive_session.py as it requires
        # full integration with ActivationHistory
        pass


class TestClearLifecycle:
    """Test 14: Context cleared after session finalization"""

    def test_context_cleanup(self):
        """Verify context cleared on reset"""
        engine = ContextEngine()

        fact = ContextFact(
            id="fact_1",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging",
        )
        engine.add_context(fact)

        assert len(engine.context_facts) == 1
        engine.clear()
        assert len(engine.context_facts) == 0


class TestRegressionTask48A:
    """Test 15: TASK 48A scenario still works"""

    def test_task48a_compatibility(self):
        """Verify YES/NO feedback works without context"""
        engine = ContextEngine()

        # No context - engine should not affect weights
        edge = KnowledgeEdge(
            id="edge_1",
            source_id="consolidation",
            target_id="acute_infection",
            type=EdgeType.SUPPORTS,
            weight=0.7,
        )

        effective = engine.calculate_effective_weight(edge)
        # Without context, effective = base
        assert effective == pytest.approx(0.7, abs=1e-9)


class TestRegressionTask48B:
    """Test 16: E2E test not affected"""

    def test_task48b_compatibility(self):
        """Verify E2E scenarios work with context engine present"""
        engine = ContextEngine()

        # Simulate a complete workflow
        facts = [
            ContextFact(
                id="imaging_1",
                type=ContextType.STUDY,
                value="noncontrast_ct",
                confidence=1.0,
                source="imaging",
            ),
            ContextFact(
                id="clinical_1",
                type=ContextType.CLINICAL,
                value="trauma_history",
                confidence=0.9,
                source="clinical",
            ),
        ]

        for fact in facts:
            engine.add_context(fact)

        # Multiple edges should all work
        edges = [
            KnowledgeEdge(
                id="edge_1",
                source_id="consolidation",
                target_id="acute_infection",
                type=EdgeType.SUPPORTS,
                weight=0.7,
            ),
            KnowledgeEdge(
                id="edge_2",
                source_id="consolidation",
                target_id="aspiration",
                type=EdgeType.SUPPORTS,
                weight=0.5,
            ),
        ]

        for edge in edges:
            effective = engine.calculate_effective_weight(edge)
            # Should not fail regardless of context
            assert 0.0 <= effective <= 3.0  # Within clamped bounds
