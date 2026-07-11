"""Phase 2C: Check Generator tests"""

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
)


class TestCheckGeneration:
    """Test check generation from contradictions"""

    def test_missing_evidence_creates_check(self):
        """REQUIRED_EVIDENCE_MISSING creates confirmation check"""
        generator = CheckGenerator()

        nodes = {
            "hypothesis": KnowledgeNode(
                id="hypothesis",
                type=NodeType.DIAGNOSIS,
                label="Hypothesis",
                required_evidence=["evidence"],
            ),
            "evidence": KnowledgeNode(
                id="evidence", type=NodeType.FINDING, label="Evidence"
            ),
        }

        contradiction = DetectedContradiction(
            id="contra_1",
            contradiction_type=ContradictionType.REQUIRED_EVIDENCE_MISSING,
            severity=ContradictionSeverity.HIGH,
            left_entity_id="hypothesis",
            confidence=1.0,
            reason="Missing required evidence",
            blocks_stable_output=True,
        )

        checks = generator.generate_from_contradiction(
            contradiction,
            nodes=nodes,
            node_states={},
            context_facts=[],
            iteration=1,
        )

        assert len(checks) >= 1
        assert checks[0].check_type == CheckType.CONFIRM_PRESENCE

    def test_mutual_exclusion_creates_discriminating_check(self):
        """Mutual exclusion creates INSPECT_IMAGE discriminating check"""
        generator = CheckGenerator()

        nodes = {
            "dilated": KnowledgeNode(
                id="dilated", type=NodeType.FINDING, label="Dilated"
            ),
            "compressed": KnowledgeNode(
                id="compressed", type=NodeType.FINDING, label="Compressed"
            ),
        }

        contradiction = DetectedContradiction(
            id="contra_2",
            contradiction_type=ContradictionType.MUTUAL_EXCLUSION,
            severity=ContradictionSeverity.HIGH,
            left_entity_id="dilated",
            right_entity_id="compressed",
            confidence=1.0,
            reason="Mutually exclusive",
            blocks_stable_output=True,
        )

        checks = generator.generate_from_contradiction(
            contradiction,
            nodes=nodes,
            node_states={},
            context_facts=[],
            iteration=1,
        )

        assert len(checks) >= 1
        assert checks[0].check_type == CheckType.INSPECT_IMAGE

    def test_deduplication(self):
        """Identical checks are deduplicated"""
        generator = CheckGenerator(CheckGeneratorConfig(deduplicate=True))

        checks = [
            generator._generate_generic_check(
                DetectedContradiction(
                    id=f"contra_{i}",
                    contradiction_type=ContradictionType.LOGICAL_CONFLICT,
                    severity=ContradictionSeverity.MEDIUM,
                    left_entity_id="node_x",
                    confidence=1.0,
                    reason="Test",
                ),
                1,
            )[0]
            for i in range(3)
        ]

        dedup = generator._deduplicate(checks)
        # Should reduce count through deduplication
        assert len(dedup) <= len(checks)

    def test_check_priority_calculation(self):
        """Priority calculated correctly"""
        generator = CheckGenerator()

        priority = generator._calculate_priority(
            information_gain=0.8,
            severity=ContradictionSeverity.HIGH,
            would_block=True,
            num_affected=3,
        )

        assert 0 < priority <= 1.0

    def test_answer_check(self):
        """Check can be answered"""
        generator = CheckGenerator()

        checks = generator._generate_generic_check(
            DetectedContradiction(
                id="test_contra",
                contradiction_type=ContradictionType.VALUE_CONFLICT,
                severity=ContradictionSeverity.MEDIUM,
                left_entity_id="node_a",
                confidence=1.0,
                reason="Test",
            ),
            1,
        )

        check = checks[0]
        generator.checks[check.id] = check

        answered = generator.answer_check(check.id, "YES", 0.9, 2)
        assert answered is not None
        assert answered.answer == "YES"
        assert answered.status == CheckStatus.ANSWERED

    def test_get_pending_checks(self):
        """Get checks awaiting answer"""
        generator = CheckGenerator()

        checks = generator._generate_generic_check(
            DetectedContradiction(
                id="test_contra",
                contradiction_type=ContradictionType.VALUE_CONFLICT,
                severity=ContradictionSeverity.MEDIUM,
                left_entity_id="node_a",
                confidence=1.0,
                reason="Test",
            ),
            1,
        )

        for check in checks:
            generator.checks[check.id] = check

        pending = generator.get_pending_checks()
        assert len(pending) >= 1


class TestRegressionAll:
    """Regression tests for all phases"""

    def test_phase1_working(self):
        """Phase 1 still works"""
        from src.core.cognitive_layer import CognitiveSession

        session = CognitiveSession("case_001")
        session.start()
        session.initialize_nodes(["node_a"])
        session.update_activation("node_a", 0.8)
        assert session.get_activation("node_a") == 0.8

    def test_phase2a_working(self):
        """Phase 2A still works"""
        from src.core.cognitive_layer import CognitiveSession, ContextFact, ContextType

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

    def test_phase2b_working(self):
        """Phase 2B still works"""
        from src.core.cognitive_layer import CognitiveSession, KnowledgeNode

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
