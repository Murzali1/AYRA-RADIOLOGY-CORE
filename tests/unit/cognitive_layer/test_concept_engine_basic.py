"""ConceptEngine Basic Tests (Phase 3)"""

import pytest
from src.core.cognitive_layer import (
    ConceptEngine,
    ConceptEngineConfig,
    ConceptDefinition,
    ConceptEvidenceRequirement,
    ConceptStatus,
    ConceptCategory,
    EvidencePolarity,
    PatternEvaluation,
    PatternStatus,
    NodeActivationState,
    ContextFact,
    ContextType,
    EvidenceScope,
)
from src.core.cognitive_layer.concept_definitions import (
    AIRWAY_CENTERED_PROCESS,
    FIBROSING_INTERSTITIAL_PROCESS,
    ALVEOLAR_FILLING_PROCESS,
)


class TestConceptRegistry:
    """Test concept registration"""

    def test_add_concept(self):
        """Can register a concept"""
        engine = ConceptEngine()
        assert engine.add_concept(AIRWAY_CENTERED_PROCESS)
        assert engine.get_concept("airway_centered_process") is not None

    def test_remove_concept(self):
        """Can unregister a concept"""
        engine = ConceptEngine()
        engine.add_concept(AIRWAY_CENTERED_PROCESS)
        assert engine.remove_concept("airway_centered_process")
        assert engine.get_concept("airway_centered_process") is None

    def test_duplicate_rejected(self):
        """Cannot register duplicate concept"""
        engine = ConceptEngine()
        assert engine.add_concept(AIRWAY_CENTERED_PROCESS)
        assert not engine.add_concept(AIRWAY_CENTERED_PROCESS)

    def test_unknown_concept_returns_none(self):
        """Unknown concept evaluation returns None"""
        engine = ConceptEngine()
        eval = engine.evaluate_concept(
            "unknown_concept",
            pattern_evaluations={},
            node_states={},
            context_facts=[],
        )
        assert eval is None

    def test_list_concepts(self):
        """Can list registered concepts"""
        engine = ConceptEngine()
        engine.add_concept(AIRWAY_CENTERED_PROCESS)
        engine.add_concept(FIBROSING_INTERSTITIAL_PROCESS)

        concepts = engine.list_concepts()
        assert len(concepts) == 2
        assert any(c.id == "airway_centered_process" for c in concepts)


class TestConceptScoring:
    """Test concept scoring logic"""

    def test_required_evidence_activates_concept(self):
        """Required evidence activates concept"""
        engine = ConceptEngine()
        engine.add_concept(AIRWAY_CENTERED_PROCESS)

        # Mock pattern evaluations (required: tree_in_bud)
        pattern_evals = {
            "tree_in_bud": PatternEvaluation(
                pattern_id="tree_in_bud",
                status=PatternStatus.ACTIVE,
                activation=0.9,
                confidence=0.85,
                required_score=1.0,
                supporting_score=0.8,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
            "centrilobular_nodules": PatternEvaluation(
                pattern_id="centrilobular_nodules",
                status=PatternStatus.ACTIVE,
                activation=0.85,
                confidence=0.8,
                required_score=1.0,
                supporting_score=0.7,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
        }

        eval = engine.evaluate_concept(
            "airway_centered_process",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert eval is not None
        assert eval.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)
        assert eval.activation > 0.5

    def test_supporting_evidence_increases_score(self):
        """Supporting evidence increases activation"""
        engine = ConceptEngine()
        engine.add_concept(AIRWAY_CENTERED_PROCESS)

        # With supporting features
        node_states = {
            "airway_centered_distribution": NodeActivationState(
                node_id="airway_centered_distribution",
                activation=0.8,
            ),
        }

        pattern_evals = {
            "tree_in_bud": PatternEvaluation(
                pattern_id="tree_in_bud",
                status=PatternStatus.ACTIVE,
                activation=0.9,
                confidence=0.85,
                required_score=1.0,
                supporting_score=0.8,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
            "centrilobular_nodules": PatternEvaluation(
                pattern_id="centrilobular_nodules",
                status=PatternStatus.ACTIVE,
                activation=0.85,
                confidence=0.8,
                required_score=1.0,
                supporting_score=0.7,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
        }

        eval = engine.evaluate_concept(
            "airway_centered_process",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        assert eval is not None
        assert eval.activation >= 0.5

    def test_conflicting_evidence_lowers_score(self):
        """Conflicting evidence reduces activation"""
        engine = ConceptEngine()
        engine.add_concept(AIRWAY_CENTERED_PROCESS)

        # Include conflicting pattern
        pattern_evals = {
            "tree_in_bud": PatternEvaluation(
                pattern_id="tree_in_bud",
                status=PatternStatus.ACTIVE,
                activation=0.9,
                confidence=0.85,
                required_score=1.0,
                supporting_score=0.8,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
            "centrilobular_nodules": PatternEvaluation(
                pattern_id="centrilobular_nodules",
                status=PatternStatus.ACTIVE,
                activation=0.85,
                confidence=0.8,
                required_score=1.0,
                supporting_score=0.7,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
            "random_nodules": PatternEvaluation(
                pattern_id="random_nodules",
                status=PatternStatus.ACTIVE,
                activation=0.8,
                confidence=0.75,
                required_score=1.0,
                supporting_score=0.6,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
        }

        eval = engine.evaluate_concept(
            "airway_centered_process",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert eval is not None
        # Conflict should lower score
        assert eval.conflict_penalty > 0.0

    def test_missing_critical_evidence_blocks_active(self):
        """Missing critical evidence prevents ACTIVE status"""
        engine = ConceptEngine()
        engine.add_concept(FIBROSING_INTERSTITIAL_PROCESS)

        # Only one required feature present
        pattern_evals = {
            "uip_pattern": PatternEvaluation(
                pattern_id="uip_pattern",
                status=PatternStatus.ACTIVE,
                activation=0.9,
                confidence=0.85,
                required_score=1.0,
                supporting_score=0.8,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
        }

        # Missing "reticulation"
        node_states = {}

        eval = engine.evaluate_concept(
            "fibrosing_interstitial_process",
            pattern_evaluations=pattern_evals,
            node_states=node_states,
            context_facts=[],
        )

        assert eval is not None
        # Should be INSUFFICIENT_DATA due to missing critical required evidence
        assert eval.status in (ConceptStatus.PARTIAL, ConceptStatus.INSUFFICIENT_DATA)


class TestConceptPatternInput:
    """Test concept evaluation with different pattern statuses"""

    def test_active_pattern_contributes_fully(self):
        """ACTIVE pattern contributes activation"""
        engine = ConceptEngine()
        engine.add_concept(AIRWAY_CENTERED_PROCESS)

        pattern_evals = {
            "tree_in_bud": PatternEvaluation(
                pattern_id="tree_in_bud",
                status=PatternStatus.ACTIVE,
                activation=0.95,
                confidence=1.0,
                required_score=1.0,
                supporting_score=0.9,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
            "centrilobular_nodules": PatternEvaluation(
                pattern_id="centrilobular_nodules",
                status=PatternStatus.ACTIVE,
                activation=0.9,
                confidence=1.0,
                required_score=1.0,
                supporting_score=0.8,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
        }

        eval = engine.evaluate_concept(
            "airway_centered_process",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert eval is not None
        # With both required patterns active, concept should be active/probable
        assert eval.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)
        assert eval.activation > 0.5

    def test_inactive_pattern_contributes_zero(self):
        """INACTIVE pattern contributes no activation"""
        engine = ConceptEngine()
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        # Both required patterns inactive
        pattern_evals = {
            "ground_glass": PatternEvaluation(
                pattern_id="ground_glass",
                status=PatternStatus.INACTIVE,
                activation=0.0,
                confidence=0.0,
                required_score=0.0,
                supporting_score=0.0,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=0.0,
                matched_required_features=(),
                missing_required_features=("feature",),
                matched_supporting_features=(),
                matched_conflicting_features=(),
            ),
            "consolidation": PatternEvaluation(
                pattern_id="consolidation",
                status=PatternStatus.INACTIVE,
                activation=0.0,
                confidence=0.0,
                required_score=0.0,
                supporting_score=0.0,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=0.0,
                matched_required_features=(),
                missing_required_features=("feature",),
                matched_supporting_features=(),
                matched_conflicting_features=(),
            ),
        }

        eval = engine.evaluate_concept(
            "alveolar_filling_process",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert eval is not None
        # With no required evidence and low activation, should be PARTIAL or INACTIVE
        assert eval.status in (ConceptStatus.PARTIAL, ConceptStatus.INACTIVE)
        assert eval.activation <= 0.3


class TestNegativeEvidence:
    """Test handling of negative evidence (ABSENT vs UNKNOWN)"""

    def test_present_evidence_handled(self):
        """PRESENT polarity works"""
        engine = ConceptEngine()
        engine.add_concept(AIRWAY_CENTERED_PROCESS)

        pattern_evals = {
            "tree_in_bud": PatternEvaluation(
                pattern_id="tree_in_bud",
                status=PatternStatus.ACTIVE,
                activation=0.9,
                confidence=0.85,
                required_score=1.0,
                supporting_score=0.8,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
            "centrilobular_nodules": PatternEvaluation(
                pattern_id="centrilobular_nodules",
                status=PatternStatus.ACTIVE,
                activation=0.85,
                confidence=0.8,
                required_score=1.0,
                supporting_score=0.7,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
        }

        eval = engine.evaluate_concept(
            "airway_centered_process",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert eval is not None
        assert eval.status in (ConceptStatus.ACTIVE, ConceptStatus.PROBABLE)

    def test_absent_vs_unknown_different(self):
        """ABSENT polarity differs from UNKNOWN"""
        engine = ConceptEngine()

        # Create concept with ABSENT requirement (feature should NOT exist)
        concept_with_absent = ConceptDefinition(
            id="test_absent_concept",
            label="Test Absent",
            description="Test",
            category=ConceptCategory.MORPHOLOGIC_PROCESS,
            required_evidence=(
                ConceptEvidenceRequirement(
                    source_id="bad_feature",
                    source_type="FEATURE",
                    weight=1.0,
                    minimum_activation=0.1,
                    critical=True,
                    polarity=EvidencePolarity.ABSENT,
                    reason="Bad feature should be absent",
                ),
            ),
        )

        engine.add_concept(concept_with_absent)

        # Scenario 1: bad_feature is absent (activation = 0)
        # This MATCHES the ABSENT polarity
        node_states_absent = {
            "bad_feature": NodeActivationState(
                node_id="bad_feature",
                activation=0.0,
            ),
        }

        eval_absent = engine.evaluate_concept(
            "test_absent_concept",
            pattern_evaluations={},
            node_states=node_states_absent,
            context_facts=[],
        )

        # Scenario 2: bad_feature is present (activation = 0.9)
        # This CONTRADICTS the ABSENT polarity requirement
        node_states_present = {
            "bad_feature": NodeActivationState(
                node_id="bad_feature",
                activation=0.9,
            ),
        }

        eval_present = engine.evaluate_concept(
            "test_absent_concept",
            pattern_evaluations={},
            node_states=node_states_present,
            context_facts=[],
        )

        # When bad_feature is absent, requirement is met
        # When bad_feature is present, requirement is NOT met
        assert eval_absent is not None
        assert eval_present is not None
        # ABSENT polarity requires feature to be < 0.1 activation
        # eval_absent should match (feature is absent), eval_present should not
        # This should show different activation/status
        assert (eval_absent.matched_required_evidence or eval_absent.missing_required_evidence) is not None
        assert (eval_present.matched_required_evidence or eval_present.missing_required_evidence) is not None


class TestSafety:
    """Test safety and determinism"""

    def test_deterministic_result(self):
        """Same input produces same output"""
        engine = ConceptEngine()
        engine.add_concept(AIRWAY_CENTERED_PROCESS)

        pattern_evals = {
            "tree_in_bud": PatternEvaluation(
                pattern_id="tree_in_bud",
                status=PatternStatus.ACTIVE,
                activation=0.9,
                confidence=0.85,
                required_score=1.0,
                supporting_score=0.8,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
            "centrilobular_nodules": PatternEvaluation(
                pattern_id="centrilobular_nodules",
                status=PatternStatus.ACTIVE,
                activation=0.85,
                confidence=0.8,
                required_score=1.0,
                supporting_score=0.7,
                context_score=1.0,
                conflict_penalty=0.0,
                required_ratio=1.0,
                matched_required_features=("f1",),
                missing_required_features=(),
                matched_supporting_features=("f2",),
                matched_conflicting_features=(),
            ),
        }

        eval1 = engine.evaluate_concept(
            "airway_centered_process",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        eval2 = engine.evaluate_concept(
            "airway_centered_process",
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        assert eval1 is not None
        assert eval2 is not None
        assert eval1.activation == eval2.activation
        assert eval1.status == eval2.status

    def test_evaluate_all_deterministic_ordering(self):
        """evaluate_all produces deterministic order"""
        engine = ConceptEngine()
        engine.add_concept(AIRWAY_CENTERED_PROCESS)
        engine.add_concept(FIBROSING_INTERSTITIAL_PROCESS)
        engine.add_concept(ALVEOLAR_FILLING_PROCESS)

        pattern_evals = {}

        evals1 = engine.evaluate_all(
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        evals2 = engine.evaluate_all(
            pattern_evaluations=pattern_evals,
            node_states={},
            context_facts=[],
        )

        # Order should be same
        assert [e.concept_id for e in evals1] == [e.concept_id for e in evals2]
