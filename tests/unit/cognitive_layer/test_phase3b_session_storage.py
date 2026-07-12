"""
Phase 3B Tests: Concept Reasoning Session Storage

Tests for session-local storage of concept contradictions, checks, and previews.
"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    DetectedContradiction,
    ContradictionType,
    ContradictionSeverity,
    CognitiveCheck,
    CheckType,
    CheckStatus,
    CheckSource,
    CheckEffectPreview,
    ContradictionSeverity as Severity,
)


def make_contradiction(contradiction_id: str) -> DetectedContradiction:
    """Helper to create a test contradiction"""
    return DetectedContradiction(
        id=contradiction_id,
        contradiction_type=ContradictionType.CONCEPT_CONFLICT,
        severity=ContradictionSeverity.MEDIUM,
        left_entity_id="concept_a",
        right_entity_id="concept_b",
        confidence=0.8,
        reason="Test contradiction",
    )


def make_check(check_id: str) -> CognitiveCheck:
    """Helper to create a test check"""
    return CognitiveCheck(
        id=check_id,
        check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
        status=CheckStatus.PROPOSED,
        title="Test Check",
        question="Test question?",
        reason="Test reason",
        priority=0.7,
        severity=Severity.MEDIUM,
        answer_options=(),
    )


def make_preview(preview_id: str) -> CheckEffectPreview:
    """Helper to create a test preview"""
    return CheckEffectPreview(
        check_id=preview_id,
        answer="YES",
        answer_confidence=0.9,
    )


class TestConceptReasoningStorage:
    """Test concept reasoning session storage"""

    def test_storage_created_empty(self):
        """Storage is created empty on session init"""
        session = CognitiveSession(case_id="test_case")

        assert isinstance(session.concept_contradictions, dict)
        assert isinstance(session.concept_checks, dict)
        assert isinstance(session.concept_effect_previews, dict)

        assert len(session.concept_contradictions) == 0
        assert len(session.concept_checks) == 0
        assert len(session.concept_effect_previews) == 0

    def test_contradictions_can_be_stored(self):
        """Contradictions can be stored in session"""
        session = CognitiveSession(case_id="test_case")

        contradiction = make_contradiction("contradiction_1")
        session.concept_contradictions[contradiction.id] = contradiction

        assert len(session.concept_contradictions) == 1
        assert session.concept_contradictions["contradiction_1"].id == "contradiction_1"

    def test_checks_can_be_stored(self):
        """Checks can be stored in session"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks[check.id] = check

        assert len(session.concept_checks) == 1
        assert session.concept_checks["check_1"].id == "check_1"

    def test_previews_can_be_stored(self):
        """Previews can be stored in session"""
        session = CognitiveSession(case_id="test_case")

        preview = make_preview("preview_1")
        session.concept_effect_previews[preview.check_id] = preview

        assert len(session.concept_effect_previews) == 1
        assert session.concept_effect_previews["preview_1"].check_id == "preview_1"

    def test_getter_returns_copy_contradictions(self):
        """get_concept_contradictions() returns copy"""
        session = CognitiveSession(case_id="test_case")

        contradiction = make_contradiction("contradiction_1")
        session.concept_contradictions[contradiction.id] = contradiction

        copied = session.get_concept_contradictions()

        # Copy contains the data
        assert len(copied) == 1
        assert copied["contradiction_1"].id == "contradiction_1"

        # Modifying copy doesn't affect session
        copied["new_entry"] = make_contradiction("contradiction_2")
        assert len(session.concept_contradictions) == 1

    def test_getter_returns_copy_checks(self):
        """get_concept_checks() returns copy"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks[check.id] = check

        copied = session.get_concept_checks()

        # Copy contains the data
        assert len(copied) == 1
        assert copied["check_1"].id == "check_1"

        # Modifying copy doesn't affect session
        copied["new_entry"] = make_check("check_2")
        assert len(session.concept_checks) == 1

    def test_getter_returns_copy_previews(self):
        """get_concept_effect_previews() returns copy"""
        session = CognitiveSession(case_id="test_case")

        preview = make_preview("preview_1")
        session.concept_effect_previews[preview.check_id] = preview

        copied = session.get_concept_effect_previews()

        # Copy contains the data
        assert len(copied) == 1
        assert copied["preview_1"].check_id == "preview_1"

        # Modifying copy doesn't affect session
        copied["new_entry"] = make_preview("preview_2")
        assert len(session.concept_effect_previews) == 1

    def test_reset_clears_storage(self):
        """reset() clears concept reasoning storage"""
        session = CognitiveSession(case_id="test_case")
        session.start()

        # Populate storage
        session.concept_contradictions["c1"] = make_contradiction("c1")
        session.concept_checks["k1"] = make_check("k1")
        session.concept_effect_previews["p1"] = make_preview("p1")

        assert len(session.concept_contradictions) == 1
        assert len(session.concept_checks) == 1
        assert len(session.concept_effect_previews) == 1

        # Reset
        session.reset()

        # Storage cleared
        assert len(session.concept_contradictions) == 0
        assert len(session.concept_checks) == 0
        assert len(session.concept_effect_previews) == 0

    def test_reset_preserves_concept_engine(self):
        """reset() clears storage but preserves concept engine"""
        session = CognitiveSession(case_id="test_case")

        # Store engine reference
        engine_before = session.concept_engine
        concept_evaluations_before = session.concept_evaluations

        # Populate storage and evaluations
        session.concept_contradictions["c1"] = make_contradiction("c1")
        session.concept_evaluations["some_concept"] = None  # Simplified

        # Reset
        session.reset()

        # Engine preserved
        assert session.concept_engine is engine_before

        # Storage cleared but engine preserved
        assert len(session.concept_contradictions) == 0
        assert len(session.concept_evaluations) == 0

    def test_session_isolation(self):
        """Two sessions have isolated storage"""
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")

        # Populate session1
        session1.concept_contradictions["c1"] = make_contradiction("c1")
        session1.concept_checks["k1"] = make_check("k1")

        # session2 should be empty
        assert len(session2.concept_contradictions) == 0
        assert len(session2.concept_checks) == 0

        # Populate session2
        session2.concept_contradictions["c2"] = make_contradiction("c2")

        # session1 unchanged
        assert len(session1.concept_contradictions) == 1
        assert len(session2.concept_contradictions) == 1

        # Different IDs
        assert "c1" in session1.concept_contradictions
        assert "c2" not in session1.concept_contradictions
        assert "c2" in session2.concept_contradictions
        assert "c1" not in session2.concept_contradictions
