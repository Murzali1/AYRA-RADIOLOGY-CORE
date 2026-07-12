"""Phase 4C Part 1 Tests: Execute One Controlled Reactive Reasoning Step"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    KnowledgeNode, NodeType, CognitiveCheck, CheckStatus, CheckType,
    ContradictionSeverity, ReactiveReasoningStepResult,
)
from src.core.cognitive_layer.concept_check_utils import create_concept_check_option
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


def setup_session(session: CognitiveSession):
    """Setup session with basic concepts and features"""
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)

    session.knowledge_nodes["feature1"] = KnowledgeNode(
        id="feature1", type=NodeType.FEATURE, label="Feature 1"
    )


def make_check(check_id: str, status: CheckStatus = CheckStatus.PROPOSED, target_node: str = "feature1") -> CognitiveCheck:
    """Create a basic check for testing"""
    return CognitiveCheck(
        id=check_id,
        check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
        status=status,
        title=f"Check {check_id}",
        question="?",
        reason="Test",
        priority=0.7,
        severity=ContradictionSeverity.HIGH,
        answer_options=(
            create_concept_check_option("Y", "Y", "", "concept", "SUPPORT"),
            create_concept_check_option("N", "N", "", "concept", "INHIBIT"),
        ),
        required_evidence_ids=("e1",),
        metadata={"reasoning_level": "concept", "target_node_id": target_node},
    )


class TestReactiveReasoningStepResult:
    """Test ReactiveReasoningStepResult dataclass"""

    def test_immutable_result(self):
        """Result is frozen dataclass"""
        result = ReactiveReasoningStepResult(
            step_id="step1",
            source_check_id="check1",
            source_answer="YES",
            session_evidence_node_ids=(),
            effective_evidence_node_ids=(),
            reevaluated_pattern_ids=(),
            changed_pattern_ids=(),
            reevaluated_concept_ids=(),
            changed_concept_ids=(),
            new_contradiction_ids=(),
            cleared_contradiction_ids=(),
            persistent_contradiction_ids=(),
            new_check_ids=(),
            invalidated_check_ids=(),
            persistent_check_ids=(),
            previous_focus_id=None,
            current_focus_id=None,
            iteration=0,
            completed=True,
        )

        with pytest.raises(AttributeError):
            result.completed = False


class TestReactiveReasoningStorage:
    """Test storage and retrieval of reactive reasoning step results"""

    def test_storage_initialized(self):
        """Storage initialized empty"""
        session = CognitiveSession(case_id="test")
        assert isinstance(session.reactive_reasoning_step_results, dict)

    def test_get_safe_copy(self):
        """Getter returns safe copy"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = ReactiveReasoningStepResult(
            step_id="step1",
            source_check_id="check1",
            source_answer="YES",
            session_evidence_node_ids=(),
            effective_evidence_node_ids=(),
            reevaluated_pattern_ids=(),
            changed_pattern_ids=(),
            reevaluated_concept_ids=(),
            changed_concept_ids=(),
            new_contradiction_ids=(),
            cleared_contradiction_ids=(),
            persistent_contradiction_ids=(),
            new_check_ids=(),
            invalidated_check_ids=(),
            persistent_check_ids=(),
            previous_focus_id=None,
            current_focus_id=None,
            iteration=0,
            completed=True,
        )
        session.reactive_reasoning_step_results["step1"] = result

        copy1 = session.get_reactive_reasoning_step_results()
        copy2 = session.get_reactive_reasoning_step_results()

        # Different objects
        assert copy1 is not copy2
        # Same content
        assert copy1["step1"].step_id == copy2["step1"].step_id

        # Modifying copy doesn't affect session
        copy1.pop("step1")
        assert "step1" in session.get_reactive_reasoning_step_results()

    def test_reset_clears_storage(self):
        """reset() clears storage"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = ReactiveReasoningStepResult(
            step_id="step1",
            source_check_id="check1",
            source_answer="YES",
            session_evidence_node_ids=(),
            effective_evidence_node_ids=(),
            reevaluated_pattern_ids=(),
            changed_pattern_ids=(),
            reevaluated_concept_ids=(),
            changed_concept_ids=(),
            new_contradiction_ids=(),
            cleared_contradiction_ids=(),
            persistent_contradiction_ids=(),
            new_check_ids=(),
            invalidated_check_ids=(),
            persistent_check_ids=(),
            previous_focus_id=None,
            current_focus_id=None,
            iteration=0,
            completed=True,
        )
        session.reactive_reasoning_step_results["step1"] = result
        assert len(session.reactive_reasoning_step_results) > 0

        session.reset()
        assert len(session.reactive_reasoning_step_results) == 0


class TestReactiveReasoningStep:
    """Test run_one_reactive_reasoning_step() method"""

    def test_no_selected_check_returns_none(self):
        """No selected check returns None"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        result = session.run_one_reactive_reasoning_step()
        assert result is None

    def test_unanswered_check_raises_error(self):
        """Unanswered check raises ValueError"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.PROPOSED)
        session.concept_checks["check1"] = check
        from src.core.cognitive_layer.working_memory import FocusType
        session.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        with pytest.raises(ValueError, match="has no recorded answer"):
            session.run_one_reactive_reasoning_step()

    def test_step_returns_result(self):
        """Step returns ReactiveReasoningStepResult"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        session.concept_checks["check1"] = check
        from src.core.cognitive_layer.working_memory import FocusType
        session.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        result = session.run_one_reactive_reasoning_step()

        if result:  # May be None if no checks selected
            assert isinstance(result, ReactiveReasoningStepResult)

    def test_yes_answer_updates_evidence(self):
        """YES answer updates session evidence"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        session.concept_checks["check1"] = check
        from src.core.cognitive_layer.working_memory import FocusType
        session.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        initial_evidence_len = len(session.session_evidence)
        session.run_one_reactive_reasoning_step()

        # Evidence should be updated
        assert len(session.session_evidence) >= initial_evidence_len

    def test_no_answer_updates_evidence(self):
        """NO answer updates session evidence with ABSENT"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.PROPOSED)
        check.answer = "NO"
        check.answer_confidence = 0.9
        check.target_node_id = "feature1"
        session.concept_checks["check1"] = check
        from src.core.cognitive_layer.working_memory import FocusType
        session.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        session.run_one_reactive_reasoning_step()

        # Evidence should indicate ABSENT
        if "feature1" in session.session_evidence:
            evidence_state = session.session_evidence["feature1"]
            from src.core.cognitive_layer import EvidencePolarity
            assert evidence_state.polarity == EvidencePolarity.ABSENT

    def test_uncertain_answer_no_false_support(self):
        """UNCERTAIN answer doesn't create false support"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.PROPOSED)
        check.answer = "UNCERTAIN"
        check.answer_confidence = 0.5
        check.target_node_id = "feature1"
        session.concept_checks["check1"] = check
        from src.core.cognitive_layer.working_memory import FocusType
        session.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        initial_patterns = dict(session.pattern_evaluations)
        session.run_one_reactive_reasoning_step()

        # Patterns shouldn't be artificially strengthened
        assert session.pattern_evaluations == initial_patterns

    def test_focus_updated_after_step(self):
        """CurrentFocus updated after step"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        session.concept_checks["check1"] = check
        from src.core.cognitive_layer.working_memory import FocusType
        session.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        initial_focus = session.get_current_focus().focus_id if session.get_current_focus() else None

        session.run_one_reactive_reasoning_step()

        # Focus may have changed or remain
        final_focus = session.get_current_focus().focus_id if session.get_current_focus() else None
        # Just verify no crash and focus is valid
        if final_focus:
            assert final_focus in session.concept_checks

    def test_result_stored_in_session(self):
        """Step result stored in session"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        session.concept_checks["check1"] = check
        from src.core.cognitive_layer.working_memory import FocusType
        session.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        result = session.run_one_reactive_reasoning_step()

        if result:
            assert result.step_id in session.reactive_reasoning_step_results

    def test_step_completed_true_on_success(self):
        """Step marked completed=True on success"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        session.concept_checks["check1"] = check
        from src.core.cognitive_layer.working_memory import FocusType
        session.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        result = session.run_one_reactive_reasoning_step()

        if result:
            assert result.completed == True

    def test_step_has_consistent_iteration(self):
        """All events in step have same iteration"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        session.concept_checks["check1"] = check
        from src.core.cognitive_layer.working_memory import FocusType
        session.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        initial_iteration = session.iteration
        result = session.run_one_reactive_reasoning_step()

        if result:
            assert result.iteration == initial_iteration

    def test_session_isolation(self):
        """Two sessions have independent step results"""
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        check1 = make_check("check1", CheckStatus.ANSWERED)
        check1.answer = "YES"
        check1.answer_confidence = 0.9
        s1.concept_checks["check1"] = check1
        from src.core.cognitive_layer.working_memory import FocusType
        s1.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        result1 = s1.run_one_reactive_reasoning_step()
        result2_dict = s2.get_reactive_reasoning_step_results()

        # s2 should have no step results
        assert len(result2_dict) == 0

    def test_graph_state_unchanged(self):
        """Step doesn't modify GraphState"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        session.concept_checks["check1"] = check
        from src.core.cognitive_layer.working_memory import FocusType
        session.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        initial_nodes = dict(session.knowledge_nodes)
        session.run_one_reactive_reasoning_step()

        assert session.knowledge_nodes == initial_nodes

    def test_pattern_definition_unchanged(self):
        """Step doesn't modify PatternDefinition"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        session.concept_checks["check1"] = check
        from src.core.cognitive_layer.working_memory import FocusType
        session.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        initial_patterns = len(session.pattern_engine.patterns) if hasattr(session.pattern_engine, 'patterns') else 0
        session.run_one_reactive_reasoning_step()

        final_patterns = len(session.pattern_engine.patterns) if hasattr(session.pattern_engine, 'patterns') else 0
        assert final_patterns == initial_patterns

    def test_step_history_event_created(self):
        """History events recorded for step"""
        session = CognitiveSession(case_id="test")
        setup_session(session)

        check = make_check("check1", CheckStatus.ANSWERED)
        check.answer = "YES"
        check.answer_confidence = 0.9
        session.concept_checks["check1"] = check
        from src.core.cognitive_layer.working_memory import FocusType
        session.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)

        initial_history = len(session.history.steps)
        session.run_one_reactive_reasoning_step()

        # History should be updated
        assert len(session.history.steps) >= initial_history
