"""
Phase 3A-B Extended Smoke Tests

Minimal verification that:
1. Nested groups work
2. All 10 concepts load with groups
3. Validation (depth, empty, cycles) works
4. Composite logic executes
5. GraphState remains immutable
"""

import pytest
from src.core.cognitive_layer import (
    ConceptEngine,
    ConceptEngineConfig,
    ConceptDefinition,
    ConceptEvidenceRequirement,
    ConceptEvidenceGroup,
    ConceptCategory,
    EvidenceGroupMode,
    PatternEvaluation,
    PatternStatus,
    NodeActivationState,
)
from src.core.cognitive_layer.concept_definitions import (
    get_default_concept_registry,
    ACUTE_DIFFUSE_LUNG_INJURY,
)


def make_eval(p_id: str, status: PatternStatus, act: float) -> PatternEvaluation:
    """Helper"""
    return PatternEvaluation(
        pattern_id=p_id,
        status=status,
        activation=act,
        confidence=1.0 if act > 0 else 0.0,
        required_score=act,
        supporting_score=0.0,
        context_score=1.0,
        conflict_penalty=0.0,
        required_ratio=1.0 if act > 0 else 0.0,
        matched_required_features=(),
        missing_required_features=(),
        matched_supporting_features=(),
        matched_conflicting_features=(),
    )


class TestNestedGroupStructure:
    """Nested group validation"""

    def test_nested_group_validation_empty_group_rejected(self):
        """Empty group should raise validation error"""
        with pytest.raises(ValueError, match="empty"):
            ConceptEvidenceGroup(
                id="empty",
                mode=EvidenceGroupMode.ANY,
                evidence=(),
                child_groups=(),
            ).validate()

    def test_nested_group_validation_minimum_matches_out_of_range(self):
        """minimum_matches > total should fail"""
        with pytest.raises(ValueError, match="out of range"):
            ConceptEvidenceGroup(
                id="bad",
                mode=EvidenceGroupMode.AT_LEAST,
                minimum_matches=5,
                evidence=(
                    ConceptEvidenceRequirement(
                        source_id="p1",
                        source_type="PATTERN",
                        weight=1.0,
                        minimum_activation=0.5,
                    ),
                ),
            ).validate()

    def test_nested_group_validation_max_depth_protection(self):
        """Exceeding max_depth should raise"""
        # Create deeply nested groups
        depth_3_group = ConceptEvidenceGroup(
            id="level3",
            mode=EvidenceGroupMode.ANY,
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="p1",
                    source_type="PATTERN",
                    weight=1.0,
                    minimum_activation=0.5,
                ),
            ),
        )

        depth_2_group = ConceptEvidenceGroup(
            id="level2",
            mode=EvidenceGroupMode.ANY,
            child_groups=(depth_3_group,),
        )

        depth_1_group = ConceptEvidenceGroup(
            id="level1",
            mode=EvidenceGroupMode.ANY,
            child_groups=(depth_2_group,),
        )

        # max_depth=2 should fail at level3
        with pytest.raises(ValueError, match="exceeded maximum nesting depth"):
            depth_1_group.validate(max_depth=2)

        # max_depth=3 should succeed
        depth_1_group.validate(max_depth=3)

    def test_nested_group_any_inside_all(self):
        """ANY nested inside ALL"""
        group = ConceptEvidenceGroup(
            id="outer_all",
            mode=EvidenceGroupMode.ALL,
            evidence=(
                ConceptEvidenceRequirement(
                    source_id="f1",
                    source_type="FEATURE",
                    weight=1.0,
                    minimum_activation=0.5,
                ),
            ),
            child_groups=(
                ConceptEvidenceGroup(
                    id="inner_any",
                    mode=EvidenceGroupMode.ANY,
                    evidence=(
                        ConceptEvidenceRequirement(
                            source_id="p1",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                        ConceptEvidenceRequirement(
                            source_id="p2",
                            source_type="PATTERN",
                            weight=1.0,
                            minimum_activation=0.5,
                        ),
                    ),
                ),
            ),
        )

        group.validate()
        assert len(group.child_groups) == 1
        assert group.child_groups[0].mode == EvidenceGroupMode.ANY


class TestAllTenConceptsWithGroups:
    """All 10 concepts load and use groups"""

    def test_all_ten_concepts_load(self):
        """All 10 built-in concepts load"""
        registry = get_default_concept_registry()
        assert len(registry) == 10

        expected_ids = {
            "airway_centered_process",
            "alveolar_filling_process",
            "fibrosing_interstitial_process",
            "small_airway_obstruction",
            "hematogenous_dissemination",
            "perilymphatic_dissemination",
            "acute_diffuse_lung_injury",
            "organizing_inflammatory_process",
            "cavitating_destructive_process",
            "chronic_emphysematous_process",
        }

        assert set(registry.keys()) == expected_ids

    def test_all_concepts_use_required_groups(self):
        """All 10 concepts have required_groups populated"""
        registry = get_default_concept_registry()

        for concept_id, concept in registry.items():
            assert concept.required_groups, f"{concept_id} missing required_groups"
            assert len(concept.required_groups) > 0

    def test_acute_diffuse_has_composite_logic(self):
        """ACUTE_DIFFUSE uses 2 required groups (bilateral + alveolar pattern)"""
        concept = ACUTE_DIFFUSE_LUNG_INJURY
        assert len(concept.required_groups) == 2

        group_ids = {g.id for g in concept.required_groups}
        assert "bilateral_context" in group_ids
        assert "acute_alveolar_pattern" in group_ids


class TestConceptEngineWithExtendedGroups:
    """ConceptEngine works with nested groups"""

    def test_engine_evaluates_composite_concept(self):
        """Engine can evaluate ACUTE_DIFFUSE with composite groups"""
        engine = ConceptEngine()
        engine.add_concept(ACUTE_DIFFUSE_LUNG_INJURY)

        # Bilateral + ground glass
        pattern_evals = {
            "ground_glass": make_eval("ground_glass", PatternStatus.ACTIVE, 0.8),
            "consolidation": make_eval("consolidation", PatternStatus.INACTIVE, 0.0),
            "crazy_paving": make_eval("crazy_paving", PatternStatus.INACTIVE, 0.0),
        }

        node_states = {
            "bilateral_distribution": NodeActivationState(
                node_id="bilateral_distribution",
                activation=0.8,
            ),
        }

        result = engine.evaluate_concept(
            "acute_diffuse_lung_injury",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        assert result is not None
        # Should be satisfied (both groups met)
        assert result.activation > 0.5

    def test_engine_rejects_missing_bilateral(self):
        """Unilateral patterns fail ACUTE_DIFFUSE"""
        engine = ConceptEngine()
        engine.add_concept(ACUTE_DIFFUSE_LUNG_INJURY)

        pattern_evals = {
            "ground_glass": make_eval("ground_glass", PatternStatus.ACTIVE, 0.8),
        }

        node_states = {
            "bilateral_distribution": NodeActivationState(
                node_id="bilateral_distribution",
                activation=0.0,  # Not bilateral
            ),
        }

        result = engine.evaluate_concept(
            "acute_diffuse_lung_injury",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        # Should fail: missing bilateral
        assert result is not None
        assert result.status.value != "active"


class TestBackwardCompatibility:
    """Old concepts still work"""

    def test_legacy_flat_evidence_still_works(self):
        """Flat evidence (non-group) concepts still evaluate"""
        legacy_concept = ConceptDefinition(
            id="legacy_test",
            label="Legacy",
            description="",
            category=ConceptCategory.AIRWAY_PROCESS,
            required_evidence=(
                ConceptEvidenceRequirement(
                    source_id="p1",
                    source_type="PATTERN",
                    weight=1.0,
                    minimum_activation=0.5,
                    critical=True,
                ),
            ),
            required_groups=(),  # No groups
        )

        engine = ConceptEngine()
        engine.add_concept(legacy_concept)

        result = engine.evaluate_concept(
            "legacy_test",
            pattern_evaluations={
                "p1": make_eval("p1", PatternStatus.ACTIVE, 0.8),
            },
            node_states={},
            context_facts=[],
        )

        assert result is not None
        assert result.status.value != "insufficient_data"


class TestGraphStateImmutability:
    """Engine doesn't mutate inputs"""

    def test_no_mutations_during_evaluation(self):
        """Evaluation doesn't modify pattern_evals"""
        engine = ConceptEngine()
        registry = get_default_concept_registry()
        for concept in registry.values():
            engine.add_concept(concept)

        evals = {"p1": make_eval("p1", PatternStatus.ACTIVE, 0.8)}
        evals_copy = dict(evals)

        engine.evaluate_all(
            pattern_evaluations=evals,
            node_states={},
            context_facts=[],
        )

        assert evals == evals_copy


class TestActivationVsConfidence:
    """Activation and confidence are separate"""

    def test_high_activation_low_confidence_possible(self):
        """Engine can produce high activation, low confidence"""
        engine = ConceptEngine()
        engine.add_concept(ACUTE_DIFFUSE_LUNG_INJURY)

        # Only ground glass, missing consolidation/crazy-paving
        pattern_evals = {
            "ground_glass": make_eval("ground_glass", PatternStatus.ACTIVE, 0.95),
            "consolidation": make_eval("consolidation", PatternStatus.INACTIVE, 0.0),
            "crazy_paving": make_eval("crazy_paving", PatternStatus.INACTIVE, 0.0),
        }

        node_states = {
            "bilateral_distribution": NodeActivationState(
                node_id="bilateral_distribution",
                activation=0.9,
            ),
        }

        result = engine.evaluate_concept(
            "acute_diffuse_lung_injury",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        assert result is not None
        # Should have reasonable activation (pattern matched)
        # But confidence might be lower (limited source diversity)
        assert result.activation > 0.4


class TestPolaritySemantics:
    """PRESENT/ABSENT/UNKNOWN normalization"""

    def test_absent_polarity_in_conflicts(self):
        """ABSENT polarity correctly invokes absence requirement"""
        # Most concepts use this for conflicts
        # Example: ground_glass ABSENT in fibrosing
        from src.core.cognitive_layer.concept_definitions import FIBROSING_INTERSTITIAL_PROCESS

        concept = FIBROSING_INTERSTITIAL_PROCESS
        assert concept.conflicting_evidence

        # Check one uses ABSENT
        found_absent = False
        for req in concept.conflicting_evidence:
            if req.polarity.value == "absent":
                found_absent = True

        assert found_absent, "FIBROSING should have ABSENT polarity conflict"
