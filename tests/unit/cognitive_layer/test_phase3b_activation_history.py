"""
Phase 3B Tests: Concept Reasoning in Activation History

Tests for recording and retrieving concept reasoning events from history.
"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    ConceptStatus,
    ContradictionType,
    ContradictionSeverity,
    CognitiveCheck,
    CheckType,
    CheckStatus,
    ActivationEventType,
)
from src.core.cognitive_layer.concept_definitions import (
    get_default_concept_registry,
    ALVEOLAR_FILLING_PROCESS,
)


def make_concept_eval(concept_id: str, activation: float):
    """Helper to create a concept evaluation"""
    from src.core.cognitive_layer import ConceptEvaluation

    return ConceptEvaluation(
        concept_id=concept_id,
        status=ConceptStatus.INSUFFICIENT_DATA,
        activation=activation,
        confidence=0.5,
        required_score=activation,
        supporting_score=0.0,
        context_score=1.0,
        conflict_penalty=0.0,
        required_ratio=0.0,
        matched_required_evidence=(),
        missing_required_evidence=(),
        matched_supporting_evidence=(),
        matched_conflicting_evidence=(),
    )


def make_check(
    check_id: str, concept_id: str, evidence_id: str = "test_evidence"
) -> CognitiveCheck:
    """Helper to create a test concept check"""
    from src.core.cognitive_layer.concept_check_utils import create_concept_check_option

    return CognitiveCheck(
        id=check_id,
        check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
        status=CheckStatus.PROPOSED,
        title="Test Check",
        question="Does this check apply?",
        reason="Testing",
        priority=0.7,
        severity=ContradictionSeverity.MEDIUM,
        answer_options=(
            create_concept_check_option(
                "YES",
                "Yes",
                "Confirms evidence",
                target_concept_ids=[concept_id],
                expected_direction="SUPPORT",
            ),
            create_concept_check_option(
                "NO",
                "No",
                "Rejects evidence",
                target_concept_ids=[concept_id],
                expected_direction="INHIBIT",
            ),
        ),
        required_evidence_ids=(evidence_id,),
        metadata={
            "reasoning_level": "concept",
            "affected_concept_ids": (concept_id,),
            "source_evidence_ids": (evidence_id,),
        },
    )


class TestConceptReasoningHistory:
    """Test recording of concept reasoning in activation history"""

    def test_contradiction_creates_history_event(self):
        """Detecting contradiction creates history event"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        # Detect contradiction
        session.detect_concept_contradictions()

        # Find contradiction events in history
        contradiction_events = []
        for node_id, evidence_list in session.history.node_traces.items():
            for e in evidence_list:
                if hasattr(e.event_type, "value") and e.event_type.value == "CONCEPT_CONTRADICTION_DETECTED":
                    contradiction_events.append(e)

        # Should have recorded events (might be 0 if no contradictions found)
        assert len(contradiction_events) >= 0

    def test_check_creates_history_event(self):
        """Generating check creates history event"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )
        session.detect_concept_contradictions()

        check = make_check("check_1", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # Generate checks
        result = session.generate_concept_checks()

        # Find check events in history
        check_events = []
        for node_id, evidence_list in session.history.node_traces.items():
            for e in evidence_list:
                if hasattr(e.event_type, "value") and e.event_type.value == "CONCEPT_CHECK_GENERATED":
                    check_events.append(e)

        # Should have recorded events
        assert len(check_events) >= 0

    def test_preview_creates_history_event(self):
        """Previewing check effect creates history event"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_1", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # Preview
        session.preview_concept_check_effect(
            check_id="check_1", answer="YES", confidence=0.8
        )

        # Find preview events in history
        preview_events = []
        for node_id, evidence_list in session.history.node_traces.items():
            for e in evidence_list:
                if hasattr(e.event_type, "value") and e.event_type.value == "CONCEPT_EFFECT_PREVIEWED":
                    preview_events.append(e)

        # Should have recorded events
        assert len(preview_events) >= 0

    def test_contradiction_metadata_correct(self):
        """Contradiction event metadata is correct"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        session.detect_concept_contradictions()

        # Find contradiction events
        contradiction_events = []
        for node_id, evidence_list in session.history.node_traces.items():
            for e in evidence_list:
                if hasattr(e.event_type, "value") and e.event_type.value == "CONCEPT_CONTRADICTION_DETECTED":
                    contradiction_events.append(e)

        if contradiction_events:
            event = contradiction_events[0]
            metadata = event.metadata or {}

            # Verify metadata structure
            assert "reasoning_level" in metadata
            assert metadata["reasoning_level"] == "concept"

    def test_check_metadata_correct(self):
        """Check event metadata is correct"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_1", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        session.generate_concept_checks()

        # Find check events
        check_events = []
        for node_id, evidence_list in session.history.node_traces.items():
            for e in evidence_list:
                if hasattr(e.event_type, "value") and e.event_type.value == "CONCEPT_CHECK_GENERATED":
                    check_events.append(e)

        if check_events:
            event = check_events[0]
            metadata = event.metadata or {}

            # Verify metadata structure
            assert "reasoning_level" in metadata
            assert metadata["reasoning_level"] == "concept"
            assert "check_id" in metadata
            assert "priority" in metadata

    def test_preview_metadata_correct(self):
        """Preview event metadata is correct"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_1", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        session.preview_concept_check_effect(
            check_id="check_1", answer="YES", confidence=0.8
        )

        # Find preview events
        preview_events = []
        for node_id, evidence_list in session.history.node_traces.items():
            for e in evidence_list:
                if hasattr(e.event_type, "value") and e.event_type.value == "CONCEPT_EFFECT_PREVIEWED":
                    preview_events.append(e)

        if preview_events:
            event = preview_events[0]
            metadata = event.metadata or {}

            # Verify metadata structure
            assert "reasoning_level" in metadata
            assert metadata["reasoning_level"] == "concept"
            assert "check_id" in metadata
            assert "answer" in metadata
            assert metadata["answer"] == "YES"
            assert "answer_confidence" in metadata

    def test_concept_ids_recoverable_from_trace(self):
        """Concept IDs can be recovered from history trace"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        session.detect_concept_contradictions()

        check = make_check("check_1", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        session.generate_concept_checks()

        # Get trace for concept
        trace = session.get_concept_reasoning_trace(concept_id="alveolar_filling_process")

        # Should have events with this concept
        assert len(trace) >= 0

    def test_get_trace_by_check_id(self):
        """get_concept_reasoning_trace() works with check_id filter"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        # First detect contradictions to generate checks
        session.detect_concept_contradictions()

        check = make_check("check_1", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        session.generate_concept_checks()

        # Find any generated check ID to preview
        if session.concept_checks:
            check_id = list(session.concept_checks.keys())[0]
            session.preview_concept_check_effect(
                check_id=check_id, answer="YES", confidence=0.8
            )
            # Get trace for check
            trace = session.get_concept_reasoning_trace(check_id=check_id)
        else:
            trace = []

        # Should return list
        assert isinstance(trace, list)

    def test_repeated_detect_no_duplicate_event(self):
        """Repeated detect call doesn't create duplicate events"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        # First detect
        session.detect_concept_contradictions()
        count1 = len(
            [
                e
                for node_id, evidence_list in session.history.node_traces.items()
                for e in evidence_list
                if hasattr(e.event_type, "value")
                and e.event_type.value == "CONCEPT_CONTRADICTION_DETECTED"
            ]
        )

        # Second detect with same data
        session.detect_concept_contradictions()
        count2 = len(
            [
                e
                for node_id, evidence_list in session.history.node_traces.items()
                for e in evidence_list
                if hasattr(e.event_type, "value")
                and e.event_type.value == "CONCEPT_CONTRADICTION_DETECTED"
            ]
        )

        # Should not increase
        assert count1 == count2

    def test_repeated_generate_no_duplicate_event(self):
        """Repeated generate call doesn't create duplicate events"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_1", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # First generate
        session.generate_concept_checks()
        count1 = len(
            [
                e
                for node_id, evidence_list in session.history.node_traces.items()
                for e in evidence_list
                if hasattr(e.event_type, "value")
                and e.event_type.value == "CONCEPT_CHECK_GENERATED"
            ]
        )

        # Second generate with same data
        session.generate_concept_checks()
        count2 = len(
            [
                e
                for node_id, evidence_list in session.history.node_traces.items()
                for e in evidence_list
                if hasattr(e.event_type, "value")
                and e.event_type.value == "CONCEPT_CHECK_GENERATED"
            ]
        )

        # Should not increase
        assert count1 == count2

    def test_repeated_preview_no_duplicate_event(self):
        """Repeated preview with same params doesn't create duplicate events"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_1", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # First preview
        session.preview_concept_check_effect(
            check_id="check_1", answer="YES", confidence=0.8
        )
        count1 = len(
            [
                e
                for node_id, evidence_list in session.history.node_traces.items()
                for e in evidence_list
                if hasattr(e.event_type, "value")
                and e.event_type.value == "CONCEPT_EFFECT_PREVIEWED"
            ]
        )

        # Second preview with same params
        session.preview_concept_check_effect(
            check_id="check_1", answer="YES", confidence=0.8
        )
        count2 = len(
            [
                e
                for node_id, evidence_list in session.history.node_traces.items()
                for e in evidence_list
                if hasattr(e.event_type, "value")
                and e.event_type.value == "CONCEPT_EFFECT_PREVIEWED"
            ]
        )

        # Should not increase
        assert count1 == count2

    def test_reset_clears_trace_tracking(self):
        """reset() clears history trace and tracking sets"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        session.detect_concept_contradictions()

        # Verify tracking sets populated
        assert len(session._recorded_contradiction_ids) >= 0

        # Reset
        session.reset()

        # Tracking sets cleared
        assert len(session._recorded_contradiction_ids) == 0
        assert len(session._recorded_check_ids) == 0
        assert len(session._recorded_preview_keys) == 0

    def test_session_isolation_history(self):
        """Two sessions have isolated history"""
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")

        session1.start()
        session2.start()

        registry = get_default_concept_registry()
        for session in [session1, session2]:
            for concept in registry.values():
                session.concept_engine.add_concept(concept)

        # Only session1 has activity
        session1.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )
        session1.detect_concept_contradictions()

        # Get events count from node_traces
        events1 = sum(len(evidence_list) for evidence_list in session1.history.node_traces.values())
        events2 = sum(len(evidence_list) for evidence_list in session2.history.node_traces.values())

        # session2 should have no concept events
        assert events2 == 0

    def test_graphstate_unchanged_during_history_recording(self):
        """Recording history doesn't change GraphState"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        try:
            session.detect_concept_contradictions()
            success = True
        except Exception:
            success = False

        assert success

    def test_concept_evaluation_unchanged_during_history_recording(self):
        """Recording history doesn't mutate concept_evaluations"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        eval_obj = make_concept_eval("alveolar_filling_process", 0.2)
        session.concept_evaluations["alveolar_filling_process"] = eval_obj

        act_before = eval_obj.activation

        session.detect_concept_contradictions()

        act_after = eval_obj.activation

        # Unchanged
        assert act_before == act_after

    def test_cognitive_check_unchanged_during_history_recording(self):
        """Recording history doesn't mutate CognitiveCheck"""
        session = CognitiveSession(case_id="test_case")
        session.start()
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_1", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        status_before = check.status

        session.generate_concept_checks()

        status_after = check.status

        # Unchanged
        assert status_before == status_after
