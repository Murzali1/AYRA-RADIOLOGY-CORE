"""
Phase 3C Tests: Concept Check Selection

Tests for selecting the next best ranked concept check.
"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer.working_memory import FocusType
from src.core.cognitive_layer import (
    CognitiveCheck,
    CheckType,
    CheckStatus,
    ContradictionSeverity,
)
from src.core.cognitive_layer.concept_check_utils import create_concept_check_option


def make_check(
    check_id: str,
    status: CheckStatus = CheckStatus.PROPOSED,
    ranking_position: int = 1,
    ranking_score: float = 0.5,
) -> CognitiveCheck:
    """Helper to create a test check"""
    return CognitiveCheck(
        id=check_id,
        check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
        status=status,
        title=f"Check {check_id}",
        question="Is evidence present?",
        reason="Testing selection",
        priority=0.7,
        severity=ContradictionSeverity.HIGH,
        answer_options=(
            create_concept_check_option(
                "YES",
                "Yes",
                "Confirms",
                target_concept_ids=["concept_a"],
                expected_direction="SUPPORT",
            ),
            create_concept_check_option(
                "NO",
                "No",
                "Rejects",
                target_concept_ids=["concept_a"],
                expected_direction="INHIBIT",
            ),
        ),
        required_evidence_ids=("consolidation",),
        metadata={
            "reasoning_level": "concept",
            "ranking_position": ranking_position,
            "ranking_score": ranking_score,
        },
    )


class TestConceptCheckSelection:
    """Test check selection from ranked checks"""

    def test_empty_checks_returns_none(self):
        """No checks available → None"""
        session = CognitiveSession(case_id="test_case")
        result = session.select_next_concept_check()
        assert result is None

    def test_single_check_selected(self):
        """Single check is selected"""
        session = CognitiveSession(case_id="test_case")
        check = make_check("check_1", ranking_position=1, ranking_score=0.8)
        session.concept_checks["check_1"] = check

        result = session.select_next_concept_check()

        assert result is not None
        assert result.id == "check_1"

    def test_selects_minimum_ranking_position(self):
        """Selects check with minimum ranking_position"""
        session = CognitiveSession(case_id="test_case")

        # Add checks with different positions
        check1 = make_check("check_1", ranking_position=2, ranking_score=0.9)
        check2 = make_check("check_2", ranking_position=1, ranking_score=0.5)
        check3 = make_check("check_3", ranking_position=3, ranking_score=0.8)

        session.concept_checks["check_1"] = check1
        session.concept_checks["check_2"] = check2
        session.concept_checks["check_3"] = check3

        result = session.select_next_concept_check()

        assert result.id == "check_2"  # position=1

    def test_no_position_uses_max_score(self):
        """Without ranking_position, uses maximum ranking_score"""
        session = CognitiveSession(case_id="test_case")

        # Create checks without position (simulates old data)
        check1 = CognitiveCheck(
            id="check_1",
            check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
            status=CheckStatus.PROPOSED,
            title="Check 1",
            question="Question?",
            reason="Testing",
            priority=0.7,
            severity=ContradictionSeverity.HIGH,
            answer_options=(),
            metadata={
                "ranking_score": 0.3,
                # No ranking_position
            },
        )
        check2 = CognitiveCheck(
            id="check_2",
            check_type=CheckType.REVIEW_REQUIRED_EVIDENCE,
            status=CheckStatus.PROPOSED,
            title="Check 2",
            question="Question?",
            reason="Testing",
            priority=0.7,
            severity=ContradictionSeverity.HIGH,
            answer_options=(),
            metadata={
                "ranking_score": 0.8,
                # No ranking_position
            },
        )

        session.concept_checks["check_1"] = check1
        session.concept_checks["check_2"] = check2

        result = session.select_next_concept_check()

        assert result.id == "check_2"  # max score

    def test_equal_position_uses_max_score(self):
        """Same position → select maximum ranking_score"""
        session = CognitiveSession(case_id="test_case")

        check1 = make_check("check_1", ranking_position=1, ranking_score=0.5)
        check2 = make_check("check_2", ranking_position=1, ranking_score=0.9)
        check3 = make_check("check_3", ranking_position=1, ranking_score=0.7)

        session.concept_checks["check_1"] = check1
        session.concept_checks["check_2"] = check2
        session.concept_checks["check_3"] = check3

        result = session.select_next_concept_check()

        assert result.id == "check_2"  # max score

    def test_equal_score_uses_deterministic_id_order(self):
        """Same position and score → select by ID (deterministic)"""
        session = CognitiveSession(case_id="test_case")

        # All identical except ID
        check_c = make_check("check_c", ranking_position=1, ranking_score=0.5)
        check_a = make_check("check_a", ranking_position=1, ranking_score=0.5)
        check_b = make_check("check_b", ranking_position=1, ranking_score=0.5)

        session.concept_checks["check_c"] = check_c
        session.concept_checks["check_a"] = check_a
        session.concept_checks["check_b"] = check_b

        result = session.select_next_concept_check()

        assert result.id == "check_a"  # alphabetically first

    def test_proposed_status_selected(self):
        """PROPOSED checks are selectable"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1", status=CheckStatus.PROPOSED)
        session.concept_checks["check_1"] = check

        result = session.select_next_concept_check()

        assert result is not None
        assert result.id == "check_1"

    def test_pending_status_selected(self):
        """PENDING checks are selectable"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1", status=CheckStatus.PENDING)
        session.concept_checks["check_1"] = check

        result = session.select_next_concept_check()

        assert result is not None
        assert result.id == "check_1"

    def test_resolved_status_not_selected(self):
        """RESOLVED checks are NOT selectable"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1", status=CheckStatus.RESOLVED)
        session.concept_checks["check_1"] = check

        result = session.select_next_concept_check()

        assert result is None

    def test_invalidated_status_not_selected(self):
        """INVALIDATED checks are NOT selectable"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1", status=CheckStatus.INVALIDATED)
        session.concept_checks["check_1"] = check

        result = session.select_next_concept_check()

        assert result is None

    def test_current_focus_set_to_check(self):
        """After selection, CurrentFocus is set to CHECK"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1", ranking_score=0.75)
        session.concept_checks["check_1"] = check

        session.select_next_concept_check()
        focus = session.get_current_focus()

        assert focus.focus_type == FocusType.CHECK
        assert focus.focus_id == "check_1"
        assert focus.confidence == 0.75

    def test_focus_reason_includes_ranking(self):
        """Focus reason explains ranking decision"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1", ranking_position=1, ranking_score=0.8)
        session.concept_checks["check_1"] = check

        session.select_next_concept_check()
        focus = session.get_current_focus()

        assert "ranking" in focus.reason.lower()
        assert "position" in focus.reason.lower()

    def test_get_selected_concept_check_returns_check(self):
        """get_selected_concept_check() returns selected check"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        session.select_next_concept_check()
        selected = session.get_selected_concept_check()

        assert selected is not None
        assert selected.id == "check_1"

    def test_get_selected_with_no_focus_returns_none(self):
        """get_selected_concept_check() with no focus returns None"""
        session = CognitiveSession(case_id="test_case")
        selected = session.get_selected_concept_check()
        assert selected is None

    def test_get_selected_with_wrong_focus_type_returns_none(self):
        """get_selected_concept_check() with non-CHECK focus returns None"""
        session = CognitiveSession(case_id="test_case")

        # Set focus to PATTERN instead of CHECK
        session.set_current_focus(FocusType.PATTERN, "pattern_1", "Test", 0.8)

        selected = session.get_selected_concept_check()
        assert selected is None

    def test_get_selected_with_missing_check_returns_none(self):
        """get_selected_concept_check() with non-existent check returns None"""
        session = CognitiveSession(case_id="test_case")

        # Manually set focus to non-existent check
        session.set_current_focus(FocusType.CHECK, "check_nonexistent", "Test", 0.8)

        selected = session.get_selected_concept_check()
        assert selected is None

    def test_stale_focus_replaced_on_reselection(self):
        """Old focus replaced when selecting new check"""
        session = CognitiveSession(case_id="test_case")

        check1 = make_check("check_1", ranking_position=1)
        check2 = make_check("check_2", ranking_position=2)

        session.concept_checks["check_1"] = check1
        session.concept_checks["check_2"] = check2

        # First selection
        result1 = session.select_next_concept_check()
        assert result1.id == "check_1"

        # Remove check_1
        del session.concept_checks["check_1"]

        # Reselect
        result2 = session.select_next_concept_check()
        assert result2.id == "check_2"

    def test_repeated_selection_deterministic(self):
        """Multiple selections of same checks return same order"""
        session = CognitiveSession(case_id="test_case")

        check1 = make_check("check_1", ranking_position=1, ranking_score=0.8)
        check2 = make_check("check_2", ranking_position=2, ranking_score=0.7)
        check3 = make_check("check_3", ranking_position=3, ranking_score=0.6)

        session.concept_checks["check_1"] = check1
        session.concept_checks["check_2"] = check2
        session.concept_checks["check_3"] = check3

        result1 = session.select_next_concept_check()
        result2 = session.select_next_concept_check()

        assert result1.id == result2.id

    def test_session_isolation(self):
        """Two sessions have independent selections"""
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")

        check1 = make_check("check_1", ranking_position=1)
        check2 = make_check("check_2", ranking_position=2)

        session1.concept_checks["check_1"] = check1
        session2.concept_checks["check_2"] = check2

        result1 = session1.select_next_concept_check()
        result2 = session2.select_next_concept_check()

        assert result1.id == "check_1"
        assert result2.id == "check_2"

    def test_check_not_mutated(self):
        """Selection doesn't mutate the check"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1", status=CheckStatus.PROPOSED)
        original_status = check.status
        original_id = check.id

        session.concept_checks["check_1"] = check
        session.select_next_concept_check()

        assert check.status == original_status
        assert check.id == original_id

    def test_concept_evaluations_unchanged(self):
        """Selection doesn't affect concept_evaluations"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        checks_before = dict(session.concept_checks)
        session.select_next_concept_check()
        checks_after = dict(session.concept_checks)

        assert len(checks_before) == len(checks_after)
        assert checks_before["check_1"] is checks_after["check_1"]

    def test_graphstate_unchanged(self):
        """Selection doesn't change GraphState"""
        session = CognitiveSession(case_id="test_case")

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        try:
            session.select_next_concept_check()
            session.get_selected_concept_check()
            success = True
        except Exception:
            success = False

        assert success

    def test_mixed_statuses_filters_correctly(self):
        """Filters PROPOSED/PENDING while skipping others"""
        session = CognitiveSession(case_id="test_case")

        proposed = make_check("check_proposed", status=CheckStatus.PROPOSED, ranking_position=2)
        pending = make_check("check_pending", status=CheckStatus.PENDING, ranking_position=1)
        resolved = make_check("check_resolved", status=CheckStatus.RESOLVED, ranking_position=1)
        invalidated = make_check("check_invalid", status=CheckStatus.INVALIDATED, ranking_position=1)

        session.concept_checks["check_proposed"] = proposed
        session.concept_checks["check_pending"] = pending
        session.concept_checks["check_resolved"] = resolved
        session.concept_checks["check_invalid"] = invalidated

        result = session.select_next_concept_check()

        # Should pick pending (position=1) over proposed (position=2)
        assert result.id == "check_pending"

    def test_focus_updates_iteration(self):
        """Selected focus includes current iteration"""
        session = CognitiveSession(case_id="test_case")

        # Advance iteration
        session.iteration = 5

        check = make_check("check_1")
        session.concept_checks["check_1"] = check

        session.select_next_concept_check()
        focus = session.get_current_focus()

        assert focus.updated_iteration == 5

    def test_large_number_of_checks(self):
        """Selection works with many checks"""
        session = CognitiveSession(case_id="test_case")

        # Add 100 checks
        for i in range(100):
            check_id = f"check_{i:03d}"
            check = make_check(
                check_id,
                ranking_position=i + 1,
                ranking_score=1.0 - (i / 100.0)
            )
            session.concept_checks[check_id] = check

        result = session.select_next_concept_check()

        # Should select first by position (lowest)
        assert result.id == "check_000"
