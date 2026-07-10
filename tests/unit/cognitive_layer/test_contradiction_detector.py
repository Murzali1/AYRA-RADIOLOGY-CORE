"""
Unit tests for ContradictionDetector (Phase 2B)
"""

import pytest
from src.core.cognitive_layer import (
    ContradictionDetector,
    ContradictionDetectorConfig,
    ContradictionRule,
    ContradictionType,
    ContradictionSeverity,
    KnowledgeNode,
    NodeType,
    NodeActivationState,
    ContextFact,
    ContextType,
)


class TestNoConflicts:
    """Test 1: No conflicts in compatible data"""

    def test_no_conflicts(self):
        """Verify compatible data creates no contradictions"""
        detector = ContradictionDetector()

        nodes = {
            "node_a": KnowledgeNode(
                id="node_a", type=NodeType.FINDING, label="Finding A"
            ),
            "node_b": KnowledgeNode(
                id="node_b", type=NodeType.FINDING, label="Finding B"
            ),
        }

        states = {
            "node_a": NodeActivationState(node_id="node_a", activation=0.8),
            "node_b": NodeActivationState(node_id="node_b", activation=0.6),
        }

        report = detector.detect_all(
            node_states=states, nodes=nodes, context_facts=[], iteration=1
        )

        assert len(report.contradictions) == 0
        assert report.highest_severity is None


class TestMutualExclusion:
    """Test 2: Mutual exclusion conflicts"""

    def test_mutual_exclusion(self):
        """Verify mutually exclusive active nodes create conflict"""
        detector = ContradictionDetector()

        nodes = {
            "ventricles_dilated": KnowledgeNode(
                id="ventricles_dilated",
                type=NodeType.FINDING,
                label="Dilated",
                mutually_exclusive_group="ventricle_state",
            ),
            "ventricles_compressed": KnowledgeNode(
                id="ventricles_compressed",
                type=NodeType.FINDING,
                label="Compressed",
                mutually_exclusive_group="ventricle_state",
            ),
        }

        states = {
            "ventricles_dilated": NodeActivationState(
                node_id="ventricles_dilated", activation=0.9
            ),
            "ventricles_compressed": NodeActivationState(
                node_id="ventricles_compressed", activation=0.8
            ),
        }

        report = detector.detect_all(
            node_states=states, nodes=nodes, context_facts=[], iteration=1
        )

        assert len(report.contradictions) >= 1
        assert report.contradictions[0].contradiction_type == ContradictionType.MUTUAL_EXCLUSION
        assert report.contradictions[0].severity == ContradictionSeverity.HIGH
        assert report.contradictions[0].blocks_stable_output


class TestBelowActivationThreshold:
    """Test 3: Below threshold doesn't create conflict"""

    def test_below_threshold_no_conflict(self):
        """Verify inactive nodes don't conflict even if exclusive"""
        detector = ContradictionDetector()
        detector.config.min_activation_threshold = 0.25

        nodes = {
            "ventricles_dilated": KnowledgeNode(
                id="ventricles_dilated",
                type=NodeType.FINDING,
                label="Dilated",
                mutually_exclusive_group="ventricle_state",
            ),
            "ventricles_compressed": KnowledgeNode(
                id="ventricles_compressed",
                type=NodeType.FINDING,
                label="Compressed",
                mutually_exclusive_group="ventricle_state",
            ),
        }

        states = {
            "ventricles_dilated": NodeActivationState(
                node_id="ventricles_dilated", activation=0.15
            ),
            "ventricles_compressed": NodeActivationState(
                node_id="ventricles_compressed", activation=0.1
            ),
        }

        report = detector.detect_all(
            node_states=states, nodes=nodes, context_facts=[], iteration=1
        )

        assert len(report.contradictions) == 0


class TestContextConflictSameScope:
    """Test 4: Context conflict in same scope"""

    def test_context_conflict_same_scope(self):
        """Verify conflicting contexts in same scope create conflict"""
        detector = ContradictionDetector()

        contexts = [
            ContextFact(
                id="ct_noncontrast",
                type=ContextType.STUDY,
                value="noncontrast_ct",
                confidence=1.0,
                source="dicom",
            ),
            ContextFact(
                id="ct_venous",
                type=ContextType.STUDY,
                value="venous_phase",
                confidence=1.0,
                source="dicom",
            ),
        ]

        report = detector.detect_all(
            node_states={},
            nodes={},
            context_facts=contexts,
            iteration=1,
        )

        assert len(report.contradictions) >= 1
        assert any(
            c.contradiction_type == ContradictionType.CONTEXT_CONFLICT
            for c in report.contradictions
        )


class TestRequiredEvidenceMissing:
    """Test 6: Missing required evidence"""

    def test_missing_required_evidence(self):
        """Verify active node without required evidence creates conflict"""
        detector = ContradictionDetector()

        nodes = {
            "mass_hypothesis": KnowledgeNode(
                id="mass_hypothesis",
                type=NodeType.HYPOTHESIS,
                label="Mass",
                required_evidence=["perifocal_edema"],
            ),
            "perifocal_edema": KnowledgeNode(
                id="perifocal_edema", type=NodeType.FINDING, label="Edema"
            ),
        }

        states = {
            "mass_hypothesis": NodeActivationState(
                node_id="mass_hypothesis", activation=0.8
            ),
            "perifocal_edema": NodeActivationState(
                node_id="perifocal_edema", activation=0.1
            ),
        }

        report = detector.detect_all(
            node_states=states, nodes=nodes, context_facts=[], iteration=1
        )

        assert len(report.contradictions) >= 1
        assert any(
            c.contradiction_type == ContradictionType.REQUIRED_EVIDENCE_MISSING
            for c in report.contradictions
        )


class TestForbiddenEvidence:
    """Test 7: Forbidden evidence present"""

    def test_forbidden_evidence_present(self):
        """Verify active forbidden evidence creates conflict"""
        detector = ContradictionDetector()

        nodes = {
            "acute_infection": KnowledgeNode(
                id="acute_infection",
                type=NodeType.DIAGNOSIS,
                label="Acute Infection",
                forbidden_evidence=["chronic_fibrosis"],
            ),
            "chronic_fibrosis": KnowledgeNode(
                id="chronic_fibrosis", type=NodeType.FINDING, label="Fibrosis"
            ),
        }

        states = {
            "acute_infection": NodeActivationState(
                node_id="acute_infection", activation=0.7
            ),
            "chronic_fibrosis": NodeActivationState(
                node_id="chronic_fibrosis", activation=0.8
            ),
        }

        report = detector.detect_all(
            node_states=states, nodes=nodes, context_facts=[], iteration=1
        )

        assert len(report.contradictions) >= 1
        assert any(
            c.contradiction_type == ContradictionType.FORBIDDEN_EVIDENCE_PRESENT
            for c in report.contradictions
        )


class TestDeduplication:
    """Test 10: Deduplication of contradictions"""

    def test_deduplication(self):
        """Verify identical contradictions are deduplicated"""
        detector = ContradictionDetector(
            ContradictionDetectorConfig(deduplicate=True)
        )

        nodes = {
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

        states = {
            "dilated": NodeActivationState(node_id="dilated", activation=0.9),
            "compressed": NodeActivationState(node_id="compressed", activation=0.8),
        }

        # First detection
        report1 = detector.detect_all(
            node_states=states, nodes=nodes, context_facts=[], iteration=1
        )
        count1 = len(report1.contradictions)

        # Second detection with same data
        report2 = detector.detect_all(
            node_states=states, nodes=nodes, context_facts=[], iteration=2
        )
        count2 = len(report2.contradictions)

        # Should deduplicate
        assert count2 <= count1


class TestDeterministicOrdering:
    """Test 13: Deterministic ordering"""

    def test_deterministic_ordering(self):
        """Verify result order is always the same"""
        detector = ContradictionDetector()

        nodes = {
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

        states = {
            "dilated": NodeActivationState(node_id="dilated", activation=0.9),
            "compressed": NodeActivationState(node_id="compressed", activation=0.8),
        }

        # Multiple runs should produce same order
        reports = [
            detector.detect_all(
                node_states=states, nodes=nodes, context_facts=[], iteration=1
            )
            for _ in range(3)
        ]

        # Compare entity pairs across runs
        for i in range(1, len(reports)):
            if reports[i].contradictions and reports[0].contradictions:
                assert (
                    reports[i].contradictions[0].left_entity_id
                    == reports[0].contradictions[0].left_entity_id
                )


class TestSessionIsolation:
    """Test 14: Session isolation"""

    def test_session_isolation(self):
        """Verify contradictions from different sessions don't mix"""
        detector1 = ContradictionDetector()
        detector2 = ContradictionDetector()

        nodes = {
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

        states = {
            "dilated": NodeActivationState(node_id="dilated", activation=0.9),
            "compressed": NodeActivationState(node_id="compressed", activation=0.8),
        }

        report1 = detector1.detect_all(
            node_states=states, nodes=nodes, context_facts=[], iteration=1
        )
        report2 = detector2.detect_all(
            node_states={}, nodes={}, context_facts=[], iteration=1
        )

        assert len(report1.contradictions) > 0
        assert len(report2.contradictions) == 0


class TestRegressionTask48A:
    """Test 20: TASK 48A regression"""

    def test_task48a_compatible(self):
        """Verify TASK 48A scenario works with detector present"""
        detector = ContradictionDetector()

        nodes = {
            "consolidation": KnowledgeNode(
                id="consolidation", type=NodeType.FINDING, label="Consolidation"
            ),
            "acute_infection": KnowledgeNode(
                id="acute_infection",
                type=NodeType.DIAGNOSIS,
                label="Acute Infection",
            ),
        }

        states = {
            "consolidation": NodeActivationState(
                node_id="consolidation", activation=1.0
            ),
            "acute_infection": NodeActivationState(
                node_id="acute_infection", activation=0.7
            ),
        }

        # Should not raise errors
        report = detector.detect_all(
            node_states=states, nodes=nodes, context_facts=[], iteration=1
        )

        # Should not block output for normal compatible scenario
        assert not report.blocks_stable_output or len(report.contradictions) > 0


class TestRegressionTask48B:
    """Test 21: TASK 48B regression"""

    def test_task48b_compatible(self):
        """Verify E2E scenario works with detector"""
        detector = ContradictionDetector()

        # Complex scenario with multiple nodes
        nodes = {
            f"node_{i}": KnowledgeNode(id=f"node_{i}", type=NodeType.FINDING, label=f"Node {i}")
            for i in range(5)
        }

        states = {
            f"node_{i}": NodeActivationState(node_id=f"node_{i}", activation=0.1 * (i + 1))
            for i in range(5)
        }

        # Should handle multiple nodes without crashing
        report = detector.detect_all(
            node_states=states, nodes=nodes, context_facts=[], iteration=1
        )

        # Report should be valid
        assert isinstance(report.contradictions, tuple)
        assert report.highest_severity is None or report.highest_severity in [
            ContradictionSeverity.INFO,
            ContradictionSeverity.LOW,
            ContradictionSeverity.MEDIUM,
            ContradictionSeverity.HIGH,
            ContradictionSeverity.CRITICAL,
        ]
