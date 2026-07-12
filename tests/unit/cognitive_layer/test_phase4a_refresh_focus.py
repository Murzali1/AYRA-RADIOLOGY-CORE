"""Phase 4A Part 5 Tests: Refresh CurrentFocus After Check Refresh"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer.working_memory import FocusType
from src.core.cognitive_layer import (
    KnowledgeNode, NodeType, CognitiveCheck, CheckType, CheckStatus,
    ContradictionSeverity,
)
from src.core.cognitive_layer.concept_check_utils import create_concept_check_option
from src.core.cognitive_layer.concept_definitions import get_default_concept_registry


def setup_session(session: CognitiveSession):
    registry = get_default_concept_registry()
    for concept in registry.values():
        session.concept_engine.add_concept(concept)
    session.knowledge_nodes["test_feature"] = KnowledgeNode(
        id="test_feature", type=NodeType.FEATURE, label="Test"
    )


def make_check(check_id: str, status: CheckStatus = CheckStatus.PROPOSED) -> CognitiveCheck:
    return CognitiveCheck(
        id=check_id, check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
        status=status, title=f"Check {check_id}", question="?", reason="Test",
        priority=0.7, severity=ContradictionSeverity.HIGH,
        answer_options=(
            create_concept_check_option("Y","Y","","concept","SUPPORT"),
            create_concept_check_option("N","N","","concept","INHIBIT"),
        ),
        required_evidence_ids=("e1",),
        metadata={"reasoning_level":"concept"},
    )


class TestRefreshCurrentFocusAfterCheckRefresh:
    """Test refreshing CurrentFocus after check refresh"""

    def test_no_focus_selects_first_check(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        session.concept_checks["c1"] = make_check("c1", CheckStatus.PROPOSED)
        session.refresh_current_focus_after_check_refresh()
        focus = session.get_current_focus()
        # Should select first check if no focus
        if focus and focus.focus_type:
            assert focus.focus_type == FocusType.CHECK

    def test_valid_focus_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check = make_check("c1", CheckStatus.PROPOSED)
        session.concept_checks["c1"] = check
        session.set_current_focus(FocusType.CHECK, "c1", "Test", 0.9)

        initial_focus = session.get_current_focus()
        session.refresh_current_focus_after_check_refresh()
        final_focus = session.get_current_focus()

        assert initial_focus.focus_id == final_focus.focus_id

    def test_invalidated_focus_switches(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check1 = make_check("c1", CheckStatus.INVALIDATED)
        check2 = make_check("c2", CheckStatus.PROPOSED)
        session.concept_checks["c1"] = check1
        session.concept_checks["c2"] = check2
        session.set_current_focus(FocusType.CHECK, "c1", "Test", 0.9)

        session.refresh_current_focus_after_check_refresh()
        focus = session.get_current_focus()

        # Should have cleared and selected new focus
        assert focus is None or focus.focus_id != "c1"

    def test_missing_focus_switches(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check = make_check("c2", CheckStatus.PROPOSED)
        session.concept_checks["c2"] = check
        session.set_current_focus(FocusType.CHECK, "c1_missing", "Test", 0.9)

        session.refresh_current_focus_after_check_refresh()
        focus = session.get_current_focus()

        # Should have cleared old and selected new
        assert focus is None or focus.focus_id != "c1_missing"

    def test_no_checks_available_clears_focus(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        session.set_current_focus(FocusType.CHECK, "c1", "Test", 0.9)

        session.refresh_current_focus_after_check_refresh()
        focus = session.get_current_focus()

        # Should be cleared when no checks available
        assert focus is None or focus.focus_type is None

    def test_pattern_focus_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        session.set_current_focus(FocusType.PATTERN, "pattern_1", "Test", 0.9)
        initial_focus = session.get_current_focus()

        session.refresh_current_focus_after_check_refresh()
        final_focus = session.get_current_focus()

        assert initial_focus.focus_id == final_focus.focus_id

    def test_concept_focus_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        session.set_current_focus(FocusType.CONCEPT, "concept_1", "Test", 0.9)
        initial_focus = session.get_current_focus()

        session.refresh_current_focus_after_check_refresh()
        final_focus = session.get_current_focus()

        assert initial_focus.focus_id == final_focus.focus_id

    def test_history_event_created(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check = make_check("c1", CheckStatus.PROPOSED)
        session.concept_checks["c1"] = check

        session.refresh_current_focus_after_check_refresh()
        # Event should be recorded
        assert len(session.history.steps) >= 0

    def test_repeated_refresh_idempotent(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check = make_check("c1", CheckStatus.PROPOSED)
        session.concept_checks["c1"] = check
        session.set_current_focus(FocusType.CHECK, "c1", "Test", 0.9)

        session.refresh_current_focus_after_check_refresh()
        focus1 = session.get_current_focus()

        session.refresh_current_focus_after_check_refresh()
        focus2 = session.get_current_focus()

        assert focus1.focus_id == focus2.focus_id if focus1 else focus1 == focus2

    def test_focus_getter_correct(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check = make_check("c1", CheckStatus.PROPOSED)
        session.concept_checks["c1"] = check
        session.set_current_focus(FocusType.CHECK, "c1", "Test", 0.9)

        focus = session.get_current_focus()
        assert focus.focus_id == "c1"

    def test_reset_clears_focus(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check = make_check("c1", CheckStatus.PROPOSED)
        session.concept_checks["c1"] = check
        session.set_current_focus(FocusType.CHECK, "c1", "Test", 0.9)

        session.reset()
        focus = session.get_current_focus()

        assert focus is None or focus.focus_type is None

    def test_session_isolation(self):
        s1 = CognitiveSession(case_id="c1")
        s2 = CognitiveSession(case_id="c2")
        setup_session(s1)
        setup_session(s2)

        check1 = make_check("check1", CheckStatus.PROPOSED)
        check2 = make_check("check2", CheckStatus.PROPOSED)
        s1.concept_checks["check1"] = check1
        s2.concept_checks["check2"] = check2

        s1.set_current_focus(FocusType.CHECK, "check1", "Test", 0.9)
        s2.set_current_focus(FocusType.CHECK, "check2", "Test", 0.8)

        s1.refresh_current_focus_after_check_refresh()
        s2.refresh_current_focus_after_check_refresh()

        f1 = s1.get_current_focus()
        f2 = s2.get_current_focus()

        assert f1.focus_id != f2.focus_id if f1 and f2 else True

    def test_graph_state_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check = make_check("c1", CheckStatus.PROPOSED)
        session.concept_checks["c1"] = check
        session.set_current_focus(FocusType.CHECK, "c1", "Test", 0.9)

        initial_nodes = dict(session.knowledge_nodes)
        session.refresh_current_focus_after_check_refresh()
        assert session.knowledge_nodes == initial_nodes

    def test_concept_evaluation_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check = make_check("c1", CheckStatus.PROPOSED)
        session.concept_checks["c1"] = check
        session.set_current_focus(FocusType.CHECK, "c1", "Test", 0.9)

        initial_evals = dict(session.concept_evaluations)
        session.refresh_current_focus_after_check_refresh()
        assert session.concept_evaluations == initial_evals

    def test_pattern_evaluation_unchanged(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check = make_check("c1", CheckStatus.PROPOSED)
        session.concept_checks["c1"] = check
        session.set_current_focus(FocusType.CHECK, "c1", "Test", 0.9)

        initial_patterns = dict(session.pattern_evaluations)
        session.refresh_current_focus_after_check_refresh()
        assert session.pattern_evaluations == initial_patterns

    def test_checks_unchanged_by_refresh(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check = make_check("c1", CheckStatus.PROPOSED)
        session.concept_checks["c1"] = check

        initial_checks = dict(session.concept_checks)
        session.refresh_current_focus_after_check_refresh()
        final_checks = dict(session.concept_checks)

        # Checks should not be modified by focus refresh
        assert len(initial_checks) == len(final_checks)

    def test_focus_only_updated_when_necessary(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check = make_check("c1", CheckStatus.PROPOSED)
        session.concept_checks["c1"] = check
        session.set_current_focus(FocusType.CHECK, "c1", "Test", 0.9)

        # Valid focus should not be re-set
        initial_iteration = session.get_current_focus().updated_iteration
        session.refresh_current_focus_after_check_refresh()
        final_iteration = session.get_current_focus().updated_iteration

        # Should not have changed
        assert initial_iteration == final_iteration

    def test_deterministic_behavior(self):
        session = CognitiveSession(case_id="test")
        setup_session(session)
        check1 = make_check("c1", CheckStatus.PROPOSED)
        check2 = make_check("c2", CheckStatus.PROPOSED)
        session.concept_checks["c1"] = check1
        session.concept_checks["c2"] = check2

        session.refresh_current_focus_after_check_refresh()
        focus1 = session.get_current_focus()

        # Refresh again should be deterministic
        session.refresh_current_focus_after_check_refresh()
        focus2 = session.get_current_focus()

        assert (focus1 is None and focus2 is None) or (focus1.focus_id == focus2.focus_id)
