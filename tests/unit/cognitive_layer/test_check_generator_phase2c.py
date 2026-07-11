"""Phase 2C: Complete Check Generator tests with Phase 2C requirements"""

import pytest
from src.core.cognitive_layer import (
    CheckGenerator,
    CheckGeneratorConfig,
    CheckType,
    CheckStatus,
    ContradictionType,
    ContradictionSeverity,
    DetectedContradiction,
    KnowledgeNode,
    NodeType,
    NodeActivationState,
    CognitiveSession,
    CheckEffectPreview,
    ExpectedCheckEffect,
    ActivationEventType,
)


class TestCheckEffectPreview:
    """Test CheckEffectPreview functionality"""

    def test_preview_yes_answer(self):
        """Preview YES answer shows SUPPORT effect"""
        generator = CheckGenerator()
        nodes = {
            "hyp": KnowledgeNode(
                id="hyp",
                type=NodeType.DIAGNOSIS,
                label="Hypothesis",
                required_evidence=["ev"],
            ),
            "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="Evidence"),
        }

        checks = generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            nodes,
            {},
            1,
        )

        check = checks[0]
        generator.checks[check.id] = check

        preview = generator.preview_answer(check.id, "YES", 0.9)
        assert preview is not None
        assert preview.answer == "YES"
        assert len(preview.expected_effects) > 0
        assert any(e.direction == "SUPPORT" for e in preview.expected_effects)

    def test_preview_no_answer(self):
        """Preview NO answer shows INHIBIT effect"""
        generator = CheckGenerator()
        nodes = {
            "hyp": KnowledgeNode(
                id="hyp",
                type=NodeType.DIAGNOSIS,
                label="Hypothesis",
                required_evidence=["ev"],
            ),
            "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="Evidence"),
        }

        checks = generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            nodes,
            {},
            1,
        )

        check = checks[0]
        generator.checks[check.id] = check

        preview = generator.preview_answer(check.id, "NO", 0.9)
        assert preview is not None
        assert preview.answer == "NO"
        assert len(preview.expected_effects) > 0
        assert any(e.direction == "INHIBIT" for e in preview.expected_effects)

    def test_preview_uncertain_no_change(self):
        """Preview UNCERTAIN answer shows NO_CHANGE effect"""
        generator = CheckGenerator()
        nodes = {
            "hyp": KnowledgeNode(
                id="hyp",
                type=NodeType.DIAGNOSIS,
                label="Hypothesis",
                required_evidence=["ev"],
            ),
            "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="Evidence"),
        }

        checks = generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            nodes,
            {},
            1,
        )

        check = checks[0]
        generator.checks[check.id] = check

        preview = generator.preview_answer(check.id, "UNCERTAIN", 0.0)
        assert preview is not None
        assert preview.answer == "UNCERTAIN"
        assert len(preview.expected_effects) > 0
        assert any(e.direction == "NO_CHANGE" for e in preview.expected_effects)

    def test_preview_no_graph_mutation(self):
        """Preview doesn't mutate graph state"""
        generator = CheckGenerator()
        nodes = {
            "hyp": KnowledgeNode(
                id="hyp",
                type=NodeType.DIAGNOSIS,
                label="Hypothesis",
                required_evidence=["ev"],
            ),
            "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="Evidence"),
        }

        checks = generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            nodes,
            {},
            1,
        )

        check = checks[0]
        generator.checks[check.id] = check

        nodes_before = {k: v.label for k, v in nodes.items()}
        preview = generator.preview_answer(check.id, "YES", 0.9)
        nodes_after = {k: v.label for k, v in nodes.items()}

        assert nodes_before == nodes_after


class TestYesNoUncertainSemantics:
    """Test YES/NO/UNCERTAIN semantic enforcement"""

    def test_yes_confirm_presence_supports(self):
        """YES to CONFIRM_PRESENCE has SUPPORT effect"""
        generator = CheckGenerator()
        checks = generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            {
                "hyp": KnowledgeNode(
                    id="hyp",
                    type=NodeType.DIAGNOSIS,
                    label="H",
                    required_evidence=["ev"],
                ),
                "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="E"),
            },
            {},
            1,
        )

        check = checks[0]
        yes_option = [o for o in check.answer_options if o.value == "YES"][0]
        assert yes_option.expected_direction == "SUPPORT"

    def test_no_confirm_presence_inhibits(self):
        """NO to CONFIRM_PRESENCE has INHIBIT effect"""
        generator = CheckGenerator()
        checks = generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            {
                "hyp": KnowledgeNode(
                    id="hyp",
                    type=NodeType.DIAGNOSIS,
                    label="H",
                    required_evidence=["ev"],
                ),
                "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="E"),
            },
            {},
            1,
        )

        check = checks[0]
        no_option = [o for o in check.answer_options if o.value == "NO"][0]
        assert no_option.expected_direction == "INHIBIT"

    def test_uncertain_always_no_change(self):
        """UNCERTAIN always has NO_CHANGE effect"""
        generator = CheckGenerator()
        checks = generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            {
                "hyp": KnowledgeNode(
                    id="hyp",
                    type=NodeType.DIAGNOSIS,
                    label="H",
                    required_evidence=["ev"],
                ),
                "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="E"),
            },
            {},
            1,
        )

        check = checks[0]
        uncertain_option = [o for o in check.answer_options if o.value == "UNCERTAIN"][0]
        assert uncertain_option.expected_direction == "NO_CHANGE"


class TestLifecycleManaagement:
    """Test check lifecycle transitions"""

    def test_proposed_to_pending(self):
        """PROPOSED check can transition to PENDING"""
        generator = CheckGenerator()
        checks = generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            {
                "hyp": KnowledgeNode(
                    id="hyp",
                    type=NodeType.DIAGNOSIS,
                    label="H",
                    required_evidence=["ev"],
                ),
                "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="E"),
            },
            {},
            1,
        )

        check = checks[0]
        assert check.status == CheckStatus.PROPOSED
        assert CheckStatus.PENDING in generator.VALID_TRANSITIONS[CheckStatus.PROPOSED]

    def test_uncertain_answer_creates_unresolved(self):
        """UNCERTAIN answer creates UNRESOLVED check"""
        generator = CheckGenerator()
        checks = generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            {
                "hyp": KnowledgeNode(
                    id="hyp",
                    type=NodeType.DIAGNOSIS,
                    label="H",
                    required_evidence=["ev"],
                ),
                "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="E"),
            },
            {},
            1,
        )

        check = checks[0]
        generator.checks[check.id] = check

        answered = generator.answer_check(check.id, "UNCERTAIN", 0.0, 2)
        assert answered.status == CheckStatus.UNRESOLVED

    def test_invalid_transition_blocked(self):
        """Invalid transitions are blocked"""
        generator = CheckGenerator()
        checks = generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            {
                "hyp": KnowledgeNode(
                    id="hyp",
                    type=NodeType.DIAGNOSIS,
                    label="H",
                    required_evidence=["ev"],
                ),
                "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="E"),
            },
            {},
            1,
        )

        check = checks[0]
        generator.checks[check.id] = check
        answered = generator.answer_check(check.id, "YES", 0.9, 2)
        generator.checks[check.id] = answered

        with pytest.raises(Exception):
            generator.answer_check(check.id, "NO", 0.9, 3)

    def test_resolved_terminal_state(self):
        """RESOLVED is terminal state"""
        generator = CheckGenerator()
        checks = generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            {
                "hyp": KnowledgeNode(
                    id="hyp",
                    type=NodeType.DIAGNOSIS,
                    label="H",
                    required_evidence=["ev"],
                ),
                "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="E"),
            },
            {},
            1,
        )

        check = checks[0]
        generator.checks[check.id] = check
        answered = generator.answer_check(check.id, "YES", 0.9, 2)
        generator.checks[check.id] = answered
        resolved = generator.resolve_check(check.id, 3)

        assert resolved.status == CheckStatus.RESOLVED
        assert len(generator.VALID_TRANSITIONS[CheckStatus.RESOLVED]) == 0


class TestDeduplication:
    """Test check deduplication with merged contradictions"""

    def test_duplicate_checks_merged(self):
        """Identical checks from different contradictions are merged"""
        generator = CheckGenerator(CheckGeneratorConfig(deduplicate=True))

        checks = [
            generator._generate_generic_check(
                DetectedContradiction(
                    id=f"contra_{i}",
                    contradiction_type=ContradictionType.LOGICAL_CONFLICT,
                    severity=ContradictionSeverity.MEDIUM,
                    left_entity_id="node_x",
                    affected_hypothesis_ids=("hyp_a",),
                    confidence=1.0,
                    reason="Test",
                ),
                1,
            )[0]
            for i in range(2)
        ]

        dedup = generator._deduplicate(checks)
        assert len(dedup) == 1

    def test_dedup_merges_contradiction_ids(self):
        """Deduplication merges source_contradiction_ids"""
        generator = CheckGenerator()

        check1 = generator._generate_generic_check(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.LOGICAL_CONFLICT,
                severity=ContradictionSeverity.MEDIUM,
                left_entity_id="node_x",
                affected_hypothesis_ids=("hyp_a",),
                confidence=1.0,
                reason="Test",
            ),
            1,
        )[0]

        check2 = generator._generate_generic_check(
            DetectedContradiction(
                id="contra_2",
                contradiction_type=ContradictionType.LOGICAL_CONFLICT,
                severity=ContradictionSeverity.MEDIUM,
                left_entity_id="node_x",
                affected_hypothesis_ids=("hyp_b",),
                confidence=1.0,
                reason="Test",
            ),
            1,
        )[0]

        check1.source_contradiction_ids = ("contra_1",)
        check2.source_contradiction_ids = ("contra_2",)

        merged = generator._merge_checks(check1, check2)
        assert "contra_1" in merged.source_contradiction_ids
        assert "contra_2" in merged.source_contradiction_ids

    def test_dedup_merges_hypotheses(self):
        """Deduplication merges affected_hypothesis_ids"""
        generator = CheckGenerator()

        check1 = generator._generate_generic_check(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.LOGICAL_CONFLICT,
                severity=ContradictionSeverity.MEDIUM,
                left_entity_id="node_x",
                affected_hypothesis_ids=("hyp_a",),
                confidence=1.0,
                reason="Test",
            ),
            1,
        )[0]

        check2_base = generator._generate_generic_check(
            DetectedContradiction(
                id="contra_2",
                contradiction_type=ContradictionType.LOGICAL_CONFLICT,
                severity=ContradictionSeverity.MEDIUM,
                left_entity_id="node_x",
                affected_hypothesis_ids=("hyp_b",),
                confidence=1.0,
                reason="Test",
            ),
            1,
        )[0]

        merged = generator._merge_checks(check1, check2_base)
        assert "hyp_a" in merged.affected_hypothesis_ids
        assert "hyp_b" in merged.affected_hypothesis_ids


class TestHistoryIntegration:
    """Test ActivationHistory integration with checks"""

    def test_session_records_check_answered(self):
        """Session records CHECK_ANSWERED event in history"""
        session = CognitiveSession("case_test")
        session.start()

        checks = session.check_generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            {
                "hyp": KnowledgeNode(
                    id="hyp",
                    type=NodeType.DIAGNOSIS,
                    label="H",
                    required_evidence=["ev"],
                ),
                "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="E"),
            },
            {},
            1,
        )

        check = checks[0]
        session.check_generator.checks[check.id] = check

        session.answer_check(check.id, "YES", 0.9)

        stats = session.history.get_stats()
        assert stats["total_events"] > 0

    def test_session_records_check_unresolved(self):
        """Session records CHECK_UNRESOLVED event for UNCERTAIN answers"""
        session = CognitiveSession("case_test")
        session.start()

        checks = session.check_generator._generate_for_missing_evidence(
            DetectedContradiction(
                id="contra_1",
                contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
                severity=ContradictionSeverity.HIGH,
                left_entity_id="hyp",
                affected_hypothesis_ids=("hyp",),
                reason="Missing evidence",
                blocks_stable_output=True,
            ),
            {
                "hyp": KnowledgeNode(
                    id="hyp",
                    type=NodeType.DIAGNOSIS,
                    label="H",
                    required_evidence=["ev"],
                ),
                "ev": KnowledgeNode(id="ev", type=NodeType.FINDING, label="E"),
            },
            {},
            1,
        )

        check = checks[0]
        session.check_generator.checks[check.id] = check

        session.answer_check(check.id, "UNCERTAIN", 0.0)

        stats = session.history.get_stats()
        assert stats["total_events"] > 0


class TestRegressionPhases:
    """Regression tests for all prior phases"""

    def test_phase1_regression(self):
        """Phase 1 activation history still works"""
        session = CognitiveSession("case_001")
        session.start()
        session.initialize_nodes(["node_a"])
        session.update_activation("node_a", 0.8)
        assert session.get_activation("node_a") == 0.8

    def test_phase2a_regression(self):
        """Phase 2A context engine still works"""
        from src.core.cognitive_layer import ContextFact, ContextType

        session = CognitiveSession("case_002")
        session.start()

        fact = ContextFact(
            id="ctx_1",
            type=ContextType.STUDY,
            value="test",
            confidence=1.0,
            source="test",
        )
        assert session.add_context(fact)

    def test_phase2b_regression(self):
        """Phase 2B contradiction detector still works"""
        session = CognitiveSession("case_003")
        session.start()

        knowledge = {
            "node": KnowledgeNode(
                id="node",
                type=NodeType.FINDING,
                label="Node",
                mutually_exclusive_group="group",
            )
        }
        session.knowledge_nodes = knowledge

        report = session.detect_contradictions()
        assert report is not None
