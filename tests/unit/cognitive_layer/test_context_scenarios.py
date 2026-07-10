"""
Demonstration scenarios for Phase 2A Context Engine

Three real-world scenarios showing context-based weight modulation.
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
    KnowledgeEdge,
    ActivationEventType,
)


class TestScenarioA_NoncontrastCT:
    """
    Scenario A: Noncontrast CT with hyperdensity

    Context:
    - Finding: hyperdensity on noncontrast CT
    - Context: noncontrast_ct study type

    Expected behavior:
    - Hyperdensity is more specific for acute hemorrhage in noncontrast
    - weight(hyperdensity → hemorrhage) should be amplified
    """

    def test_scenario_a_noncontrast_hyperdensity(self):
        """Demonstrate noncontrast CT context amplifies hemorrhage hypothesis"""
        session = CognitiveSession("case_hemorrhage_001")
        session.start()

        # Initialize nodes for this scenario
        session.initialize_nodes([
            "hyperdensity",
            "acute_hemorrhage",
            "contrast_enhancement",
            "vascular_malformation",
        ])

        # Add context: noncontrast CT study
        noncontrast_context = ContextFact(
            id="study_noncontrast",
            type=ContextType.STUDY,
            value="noncontrast_ct",
            confidence=1.0,
            source="imaging_protocol",
            scope=EvidenceScope.LOCAL,
        )
        session.add_context(noncontrast_context)

        # Add context rule: noncontrast CT amplifies hemorrhage specificity
        hemorrhage_rule = ContextRule(
            id="noncontrast_hemorrhage_rule",
            context_type=ContextType.STUDY,
            context_value="noncontrast_ct",
            edge_type=EdgeType.SUPPORTS,
            target_node_type=NodeType.DIAGNOSIS,
            multiplier=1.8,  # Strong amplification
            priority=100,
            reason="Hyperdensity is highly specific for acute blood in noncontrast CT",
        )
        session.add_context_rule(hemorrhage_rule)

        # Simulate finding activation
        session.update_activation(
            "hyperdensity",
            1.0,
            reason="Radiologist identified hyperdense lesion",
            event_type=ActivationEventType.INITIAL_INPUT,
        )
        session.step()

        # Check that context is active
        context = session.get_context()
        assert len(context) == 1
        assert context[0]["value"] == "noncontrast_ct"

        # Simulate edge weight calculation
        edge_hyper_to_hemorrhage = KnowledgeEdge(
            id="edge_hyperdensity_hemorrhage",
            source_id="hyperdensity",
            target_id="acute_hemorrhage",
            type=EdgeType.SUPPORTS,
            weight=0.65,  # Base weight
        )

        # With context engine
        effective_weight = session.context_engine.calculate_effective_weight(
            edge_hyper_to_hemorrhage
        )

        # Expected: 0.65 × 1.8 = 1.17 (amplified)
        assert effective_weight == pytest.approx(0.65 * 1.8, abs=1e-6)
        assert effective_weight > edge_hyper_to_hemorrhage.weight

        print(f"\n[Scenario A] Noncontrast CT + hyperdensity")
        print(f"  Base weight (hyper → hemorrhage): {edge_hyper_to_hemorrhage.weight}")
        print(f"  Effective weight with context: {effective_weight:.3f}")
        print(f"  Amplification: {effective_weight / edge_hyper_to_hemorrhage.weight:.2f}×")
        print(f"  Reason: Hyperdensity more specific in noncontrast CT")


class TestScenarioB_PostContrastCT:
    """
    Scenario B: Postcontrast CT with hyperdensity

    Context:
    - Finding: hyperdensity on postcontrast CT
    - Context: postcontrast_ct study type

    Expected behavior:
    - Hyperdensity specificity for hemorrhage is reduced (could be contrast)
    - weight(hyperdensity → hemorrhage) should be weakened
    - weight(hyperdensity → contrast_enhancement) should increase
    """

    def test_scenario_b_postcontrast_hyperdensity(self):
        """Demonstrate postcontrast CT context weakens hemorrhage hypothesis"""
        session = CognitiveSession("case_contrast_001")
        session.start()

        session.initialize_nodes([
            "hyperdensity",
            "acute_hemorrhage",
            "contrast_enhancement",
            "enhanced_lesion",
        ])

        # Add context: postcontrast CT study
        postcontrast_context = ContextFact(
            id="study_postcontrast",
            type=ContextType.STUDY,
            value="postcontrast_ct",
            confidence=1.0,
            source="imaging_protocol",
        )
        session.add_context(postcontrast_context)

        # Rule 1: Postcontrast weakens hemorrhage support
        weaken_hemorrhage = ContextRule(
            id="postcontrast_weakens_hemorrhage",
            context_type=ContextType.STUDY,
            context_value="postcontrast_ct",
            edge_type=EdgeType.SUPPORTS,
            target_node_id="acute_hemorrhage",
            multiplier=0.55,  # Significant weakening
            priority=100,
            reason="Hyperdensity could be contrast, not blood in postcontrast CT",
        )
        session.add_context_rule(weaken_hemorrhage)

        # Rule 2: Postcontrast amplifies contrast enhancement support
        enhance_contrast = ContextRule(
            id="postcontrast_enhances_contrast",
            context_type=ContextType.STUDY,
            context_value="postcontrast_ct",
            edge_type=EdgeType.SUPPORTS,
            target_node_id="enhanced_lesion",
            multiplier=1.6,
            priority=99,
            reason="Hyperdensity likely represents contrast enhancement",
        )
        session.add_context_rule(enhance_contrast)

        session.update_activation(
            "hyperdensity",
            1.0,
            reason="Hyperdense lesion seen after contrast injection",
            event_type=ActivationEventType.INITIAL_INPUT,
        )
        session.step()

        # Edge 1: hyperdensity → hemorrhage (should be weakened)
        edge_to_hemorrhage = KnowledgeEdge(
            id="edge_hyper_hemorrhage",
            source_id="hyperdensity",
            target_id="acute_hemorrhage",
            type=EdgeType.SUPPORTS,
            weight=0.65,
        )

        # Edge 2: hyperdensity → contrast enhancement (should be amplified)
        edge_to_contrast = KnowledgeEdge(
            id="edge_hyper_contrast",
            source_id="hyperdensity",
            target_id="enhanced_lesion",
            type=EdgeType.SUPPORTS,
            weight=0.5,
        )

        effective_hemorrhage = session.context_engine.calculate_effective_weight(
            edge_to_hemorrhage
        )
        effective_contrast = session.context_engine.calculate_effective_weight(
            edge_to_contrast
        )

        # Verify weakening of hemorrhage
        assert effective_hemorrhage == pytest.approx(0.65 * 0.55, abs=1e-6)
        assert effective_hemorrhage < edge_to_hemorrhage.weight

        # Verify amplification of contrast
        assert effective_contrast == pytest.approx(0.5 * 1.6, abs=1e-6)
        assert effective_contrast > edge_to_contrast.weight

        print(f"\n[Scenario B] Postcontrast CT + hyperdensity")
        print(f"  Finding: hyperdensity on postcontrast CT")
        print(f"  ")
        print(f"  Effect on hemorrhage hypothesis:")
        print(f"    Base weight: {edge_to_hemorrhage.weight}")
        print(f"    Effective weight: {effective_hemorrhage:.3f}")
        print(f"    Weakening: {effective_hemorrhage / edge_to_hemorrhage.weight:.2f}×")
        print(f"    Reason: Contrast can mimic acute blood")
        print(f"  ")
        print(f"  Effect on contrast enhancement hypothesis:")
        print(f"    Base weight: {edge_to_contrast.weight}")
        print(f"    Effective weight: {effective_contrast:.3f}")
        print(f"    Amplification: {effective_contrast / edge_to_contrast.weight:.2f}×")
        print(f"    Reason: Hyperdensity likely represents contrast")


class TestScenarioC_LocalVsBackgroundEdema:
    """
    Scenario C: Perifocal edema vs chronic background changes

    Context A (LOCAL):
    - Finding: edema adjacent to focal lesion
    - Scope: LOCAL
    - Expected: Strong support for mass hypothesis

    Context B (BACKGROUND):
    - Finding: diffuse chronic brain changes
    - Scope: BACKGROUND
    - Expected: No automatic support for focal mass

    Key insight:
    - Same morphology (edema/changes)
    - Different scope (LOCAL vs BACKGROUND)
    - Different diagnostic implications
    """

    def test_scenario_c_local_vs_background_edema(self):
        """Demonstrate LOCAL and BACKGROUND evidence have different effects"""
        session = CognitiveSession("case_edema_001")
        session.start()

        session.initialize_nodes([
            "perifocal_edema",
            "focal_mass",
            "chronic_changes",
            "chronic_disease",
        ])

        # Scenario C1: LOCAL evidence (perifocal edema)
        print("\n[Scenario C1] LOCAL evidence: perifocal edema adjacent to mass")

        session_local = CognitiveSession("case_local_edema")
        session_local.start()
        session_local.initialize_nodes(["perifocal_edema", "focal_mass"])

        local_edema = ContextFact(
            id="perifocal_adjacent",
            type=ContextType.LOCAL,
            value="perifocal_edema_adjacent_to_lesion",
            confidence=1.0,
            source="imaging",
            scope=EvidenceScope.LOCAL,
        )
        session_local.add_context(local_edema)

        local_rule = ContextRule(
            id="local_edema_supports_mass",
            context_type=ContextType.LOCAL,
            context_value="perifocal_edema_adjacent_to_lesion",
            multiplier=2.0,
            priority=100,
            reason="Local edema around lesion strongly suggests mass effect",
        )
        session_local.add_context_rule(local_rule)

        edge_local = KnowledgeEdge(
            id="edge_perifocal_mass",
            source_id="perifocal_edema",
            target_id="focal_mass",
            type=EdgeType.SUPPORTS,
            weight=0.5,
        )

        effective_local = session_local.context_engine.calculate_effective_weight(
            edge_local
        )

        print(f"  Base weight (edema → mass): {edge_local.weight}")
        print(f"  Effective weight with LOCAL context: {effective_local:.3f}")
        print(f"  Amplification: {effective_local / edge_local.weight:.2f}×")

        # Scenario C2: BACKGROUND evidence (chronic changes)
        print(f"\n[Scenario C2] BACKGROUND evidence: diffuse chronic changes")

        session_bg = CognitiveSession("case_bg_changes")
        session_bg.start()
        session_bg.initialize_nodes(["chronic_changes", "chronic_disease"])

        background_changes = ContextFact(
            id="chronic_diffuse",
            type=ContextType.BACKGROUND,
            value="diffuse_chronic_changes",
            confidence=1.0,
            source="imaging",
            scope=EvidenceScope.BACKGROUND,
        )
        session_bg.add_context(background_changes)

        # Note: BACKGROUND evidence does NOT get a rule that amplifies mass hypothesis
        # because it's not locally related to the current focal finding

        edge_bg = KnowledgeEdge(
            id="edge_chronic_mass",
            source_id="chronic_changes",
            target_id="focal_mass",
            type=EdgeType.SUPPORTS,
            weight=0.3,
        )

        effective_bg = session_bg.context_engine.calculate_effective_weight(edge_bg)

        print(f"  Base weight (chronic → mass): {edge_bg.weight}")
        print(f"  Effective weight with BACKGROUND context: {effective_bg:.3f}")
        print(f"  Change: {effective_bg / edge_bg.weight:.2f}×")
        print(f"  (No amplification because BACKGROUND doesn't match LOCAL rules)")

        # Verification
        assert effective_local > edge_local.weight  # LOCAL amplifies
        assert effective_bg == pytest.approx(edge_bg.weight)  # BACKGROUND doesn't

        print(f"\n[Scenario C - Summary]")
        print(f"  LOCAL edema: {effective_local:.3f} (strong support for mass)")
        print(f"  BACKGROUND changes: {effective_bg:.3f} (no automatic support)")
        print(f"  Key principle: Same morphology, different scope = different meaning")


class TestScenarioCombination:
    """
    Test combining multiple contexts and rules together
    """

    def test_complex_scenario_with_multiple_contexts(self):
        """Demonstrate complex scenario with clinical + imaging context"""
        session = CognitiveSession("case_complex")
        session.start()

        session.initialize_nodes([
            "consolidation",
            "acute_infection",
            "aspiration",
            "pulmonary_edema",
        ])

        # Multiple contexts
        contexts = [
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
                value="fever_acute",
                confidence=0.95,
                source="clinical",
            ),
            ContextFact(
                id="patient_1",
                type=ContextType.PATIENT,
                value="immunocompromised",
                confidence=0.8,
                source="demographics",
            ),
            ContextFact(
                id="temporal_1",
                type=ContextType.TEMPORAL,
                value="acute_onset_24h",
                confidence=0.9,
                source="history",
            ),
        ]

        for ctx in contexts:
            session.add_context(ctx)

        # Rules for infection
        infection_rules = [
            ContextRule(
                id="fever_supports_infection",
                context_type=ContextType.CLINICAL,
                context_value="fever_acute",
                multiplier=1.6,
                priority=100,
                reason="Acute fever supports infection",
            ),
            ContextRule(
                id="immunocompromised_infection",
                context_type=ContextType.PATIENT,
                context_value="immunocompromised",
                multiplier=1.4,
                priority=99,
                reason="Immunocompromised increases infection risk",
            ),
            ContextRule(
                id="acute_temporal",
                context_type=ContextType.TEMPORAL,
                context_value="acute_onset_24h",
                multiplier=1.3,
                priority=98,
                reason="Acute onset fits infection pattern",
            ),
        ]

        for rule in infection_rules:
            session.add_context_rule(rule)

        # Edge: consolidation → acute_infection
        edge = KnowledgeEdge(
            id="edge_consolidation_infection",
            source_id="consolidation",
            target_id="acute_infection",
            type=EdgeType.SUPPORTS,
            weight=0.6,
        )

        # Calculate effective weight
        effective = session.context_engine.calculate_effective_weight(edge)

        # Should be amplified (due to applicable rules)
        # Exact calculation depends on which rules match the edge
        assert effective > edge.weight  # Should be amplified by context

        print(f"\n[Complex Scenario]")
        print(f"  Finding: consolidation")
        print(f"  Context factors: {len(contexts)} active")
        print(f"  Applicable rules: 3")
        print(f"  Base weight: {edge.weight}")
        print(f"  Effective weight: {effective:.3f}")
        print(f"  Total amplification: {effective / edge.weight:.2f}×")
        print(f"  Explanation: Fever + immunocompromised + acute onset all support infection")
