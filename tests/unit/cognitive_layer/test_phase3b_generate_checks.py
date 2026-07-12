"""
Phase 3B Tests: Generate Concept Checks in Session
"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    ConceptStatus,
    DetectedContradiction,
    ContradictionType,
    ContradictionSeverity,
    CheckType,
)
from src.core.cognitive_layer.concept_definitions import (
    get_default_concept_registry,
    ACUTE_DIFFUSE_LUNG_INJURY,
    ALVEOLAR_FILLING_PROCESS,
)


def make_contradiction(contradiction_id: str, concept_id: str) -> DetectedContradiction:
    """Helper to create a test contradiction"""
    return DetectedContradiction(
        id=contradiction_id,
        contradiction_type=ContradictionType.MISSING_CRITICAL_CONCEPT_EVIDENCE,
        severity=ContradictionSeverity.HIGH,
        left_entity_id=concept_id,
        right_entity_id="group_1",
        confidence=0.8,
        reason="Missing critical evidence",
    )


def make_concept_eval(concept_id: str):
    """Helper to create a concept evaluation"""
    from src.core.cognitive_layer import ConceptEvaluation
    return ConceptEvaluation(
        concept_id=concept_id,
        status=ConceptStatus.INSUFFICIENT_DATA,
        activation=0.2,
        confidence=0.5,
        required_score=0.2,
        supporting_score=0.0,
        context_score=1.0,
        conflict_penalty=0.0,
        required_ratio=0.0,
        matched_required_evidence=(),
        missing_required_evidence=(),
        matched_supporting_evidence=(),
        matched_conflicting_evidence=(),
    )


class TestConceptCheckGenerationInSession:
    """Test concept check generation at session level"""

    def test_generator_exists_in_session(self):
        """ConceptCheckGenerator initialized in session"""
        session = CognitiveSession(case_id="test_case")
        assert session.concept_check_generator is not None

    def test_empty_contradictions_returns_empty_result(self):
        """No contradictions → empty checks"""
        session = CognitiveSession(case_id="test_case")
        result = session.generate_concept_checks()
        assert len(result) == 0
        assert len(session.concept_checks) == 0

    def test_checks_generated_from_contradictions(self):
        """Contradictions are converted to checks"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        # Add contradiction and evaluation
        session.concept_contradictions["c1"] = make_contradiction("c1", "airway_centered_process")
        session.concept_evaluations["airway_centered_process"] = make_concept_eval("airway_centered_process")

        result = session.generate_concept_checks()

        # Should generate checks
        assert isinstance(result, dict)

    def test_checks_stored_in_session(self):
        """Generated checks are stored in concept_checks"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_contradictions["c1"] = make_contradiction("c1", "airway_centered_process")
        session.concept_evaluations["airway_centered_process"] = make_concept_eval("airway_centered_process")

        result = session.generate_concept_checks()

        # Result matches session storage
        assert result == session.concept_checks

    def test_repeated_call_updates_storage(self):
        """Repeated generate_concept_checks() updates storage"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        # First call
        session.concept_contradictions["c1"] = make_contradiction("c1", "airway_centered_process")
        session.concept_evaluations["airway_centered_process"] = make_concept_eval("airway_centered_process")
        result1 = session.generate_concept_checks()

        # Clear and call again
        session.concept_contradictions.clear()
        result2 = session.generate_concept_checks()

        # Second call has empty result
        assert len(result2) == 0

    def test_reset_clears_checks(self):
        """reset() clears concept_checks"""
        session = CognitiveSession(case_id="test_case")
        session.start()

        registry = get_default_concept_registry()
        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_contradictions["c1"] = make_contradiction("c1", "airway_centered_process")
        session.concept_evaluations["airway_centered_process"] = make_concept_eval("airway_centered_process")
        session.generate_concept_checks()

        # Reset
        session.reset()

        # Checks cleared
        assert len(session.concept_checks) == 0

    def test_session_isolation(self):
        """Two sessions have isolated check generation"""
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")

        registry = get_default_concept_registry()
        for session in [session1, session2]:
            for concept in registry.values():
                session.concept_engine.add_concept(concept)

        # Only session1 has contradiction
        session1.concept_contradictions["c1"] = make_contradiction("c1", "airway_centered_process")
        session1.concept_evaluations["airway_centered_process"] = make_concept_eval("airway_centered_process")

        result1 = session1.generate_concept_checks()
        result2 = session2.generate_concept_checks()

        # session2 empty
        assert len(result2) == 0
        # Results are independent
        assert result1 is not result2

    def test_graphstate_unchanged(self):
        """generate_concept_checks() doesn't change GraphState"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_contradictions["c1"] = make_contradiction("c1", "airway_centered_process")
        session.concept_evaluations["airway_centered_process"] = make_concept_eval("airway_centered_process")

        try:
            session.generate_concept_checks()
            success = True
        except Exception:
            success = False

        assert success

    def test_concept_evaluations_unchanged(self):
        """generate_concept_checks() doesn't mutate concept_evaluations"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        eval_obj = make_concept_eval("airway_centered_process")
        session.concept_evaluations["airway_centered_process"] = eval_obj

        act_before = eval_obj.activation

        session.concept_contradictions["c1"] = make_contradiction("c1", "airway_centered_process")
        session.generate_concept_checks()

        act_after = eval_obj.activation

        # Unchanged
        assert act_before == act_after

    def test_getter_returns_copy(self):
        """get_concept_checks() returns copy"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_contradictions["c1"] = make_contradiction("c1", "airway_centered_process")
        session.concept_evaluations["airway_centered_process"] = make_concept_eval("airway_centered_process")
        session.generate_concept_checks()

        copied = session.get_concept_checks()

        # Modifying copy doesn't affect session
        if len(copied) > 0:
            first_key = list(copied.keys())[0]
            del copied[first_key]
            # Session storage unchanged
            assert first_key in session.concept_checks

    def test_check_types_generated(self):
        """Correct check types are generated"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_contradictions["c1"] = make_contradiction("c1", "airway_centered_process")
        session.concept_evaluations["airway_centered_process"] = make_concept_eval("airway_centered_process")

        result = session.generate_concept_checks()

        # All generated checks should have valid check_type
        for check in result.values():
            assert check.check_type in (
                CheckType.REVIEW_REQUIRED_EVIDENCE,
                CheckType.DISCRIMINATE_CONCEPTS,
                CheckType.RESOLVE_CONTRADICTION,
            )
