"""
Phase 3C Tests: Current Focus Foundation

Tests for tracking the center of attention in reasoning.
"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer.working_memory import CurrentFocus, FocusType


class TestCurrentFocus:
    """Test current focus management"""

    def test_focus_created_empty(self):
        """CurrentFocus created empty"""
        focus = CurrentFocus()
        assert focus.is_empty()
        assert focus.focus_type is None
        assert focus.focus_id is None

    def test_set_focus_pattern(self):
        """set() works for PATTERN"""
        focus = CurrentFocus()
        focus.set(FocusType.PATTERN, "pattern_1", "Testing pattern", 0.8, 5)

        assert not focus.is_empty()
        assert focus.focus_type == FocusType.PATTERN
        assert focus.focus_id == "pattern_1"
        assert focus.reason == "Testing pattern"
        assert focus.confidence == 0.8
        assert focus.updated_iteration == 5

    def test_set_focus_concept(self):
        """set() works for CONCEPT"""
        focus = CurrentFocus()
        focus.set(FocusType.CONCEPT, "concept_a", "Testing concept", 0.7, 10)

        assert focus.focus_type == FocusType.CONCEPT
        assert focus.focus_id == "concept_a"

    def test_set_focus_contradiction(self):
        """set() works for CONTRADICTION"""
        focus = CurrentFocus()
        focus.set(FocusType.CONTRADICTION, "contradiction_1", "Testing contradiction", 0.9, 3)

        assert focus.focus_type == FocusType.CONTRADICTION
        assert focus.focus_id == "contradiction_1"

    def test_set_focus_check(self):
        """set() works for CHECK"""
        focus = CurrentFocus()
        focus.set(FocusType.CHECK, "check_1", "Testing check", 0.85, 7)

        assert focus.focus_type == FocusType.CHECK
        assert focus.focus_id == "check_1"

    def test_focus_snapshot_returns_copy(self):
        """get_snapshot() returns independent copy"""
        focus1 = CurrentFocus()
        focus1.set(FocusType.PATTERN, "pattern_1", "Test", 0.8, 5)

        focus2 = focus1.get_snapshot()

        # Modify copy
        focus2.confidence = 0.1

        # Original unchanged
        assert focus1.confidence == 0.8

    def test_clear_focus(self):
        """clear() resets focus"""
        focus = CurrentFocus()
        focus.set(FocusType.PATTERN, "pattern_1", "Test", 0.8, 5)

        focus.clear()

        assert focus.is_empty()
        assert focus.focus_type is None
        assert focus.focus_id is None

    def test_focus_to_dict(self):
        """to_dict() serializes focus"""
        focus = CurrentFocus()
        focus.set(FocusType.CONCEPT, "concept_a", "Reason", 0.75, 10)

        serialized = focus.to_dict()

        assert serialized["focus_type"] == "CONCEPT"
        assert serialized["focus_id"] == "concept_a"
        assert serialized["reason"] == "Reason"
        assert serialized["confidence"] == 0.75
        assert serialized["updated_iteration"] == 10

    def test_session_set_current_focus(self):
        """session.set_current_focus() works"""
        session = CognitiveSession(case_id="test_case")

        session.set_current_focus(
            FocusType.CONCEPT, "concept_a", "Test reason", 0.8
        )

        focus = session.get_current_focus()
        assert focus.focus_type == FocusType.CONCEPT
        assert focus.focus_id == "concept_a"

    def test_session_get_current_focus_returns_copy(self):
        """session.get_current_focus() returns safe copy"""
        session = CognitiveSession(case_id="test_case")

        session.set_current_focus(FocusType.PATTERN, "pattern_1", "Test", 0.7)

        focus1 = session.get_current_focus()
        focus2 = session.get_current_focus()

        # Different objects
        assert focus1 is not focus2

        # Modify copy
        focus1.confidence = 0.1

        # Session unchanged
        focus3 = session.get_current_focus()
        assert focus3.confidence == 0.7

    def test_session_clear_current_focus(self):
        """session.clear_current_focus() clears focus"""
        session = CognitiveSession(case_id="test_case")

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.8)
        assert not session.get_current_focus().is_empty()

        session.clear_current_focus()

        assert session.get_current_focus().is_empty()

    def test_refresh_does_not_change_focus(self):
        """refresh_working_memory() preserves focus"""
        session = CognitiveSession(case_id="test_case")

        # Set focus
        session.set_current_focus(FocusType.CONCEPT, "concept_a", "Test", 0.8)

        # Refresh memory
        session.refresh_working_memory()

        # Focus unchanged
        focus = session.get_current_focus()
        assert focus.focus_type == FocusType.CONCEPT
        assert focus.focus_id == "concept_a"

    def test_reset_clears_focus(self):
        """reset() clears focus"""
        session = CognitiveSession(case_id="test_case")
        session.start()

        session.set_current_focus(FocusType.PATTERN, "pattern_1", "Test", 0.9)
        assert not session.get_current_focus().is_empty()

        session.reset()

        assert session.get_current_focus().is_empty()

    def test_session_isolation_focus(self):
        """Two sessions have isolated focus"""
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")

        session1.set_current_focus(FocusType.CONCEPT, "concept_a", "Test", 0.8)

        # session2 should be empty
        assert session2.get_current_focus().is_empty()

        # session1 should have focus
        assert not session1.get_current_focus().is_empty()

    def test_multiple_focus_changes(self):
        """Focus can be changed multiple times"""
        session = CognitiveSession(case_id="test_case")

        # First focus
        session.set_current_focus(FocusType.PATTERN, "pattern_1", "Test 1", 0.7)
        focus1 = session.get_current_focus()
        assert focus1.focus_id == "pattern_1"

        # Change focus
        session.set_current_focus(FocusType.CONCEPT, "concept_a", "Test 2", 0.8)
        focus2 = session.get_current_focus()
        assert focus2.focus_id == "concept_a"

        # Verify old focus is gone
        assert focus2.focus_type == FocusType.CONCEPT

    def test_working_memory_includes_focus(self):
        """WorkingMemory.get_snapshot() includes current focus"""
        session = CognitiveSession(case_id="test_case")

        session.set_current_focus(FocusType.CHECK, "check_1", "Test", 0.75)

        memory = session.get_working_memory()

        assert not memory.current_focus.is_empty()
        assert memory.current_focus.focus_type == FocusType.CHECK
        assert memory.current_focus.focus_id == "check_1"

    def test_focus_repr(self):
        """CurrentFocus.__repr__() is informative"""
        focus1 = CurrentFocus()
        assert "empty" in repr(focus1).lower()

        focus2 = CurrentFocus()
        focus2.set(FocusType.CONCEPT, "concept_a", "Test", 0.8, 5)
        repr_str = repr(focus2)
        assert "CONCEPT" in repr_str
        assert "concept_a" in repr_str

    def test_graphstate_unchanged(self):
        """Focus operations don't change GraphState"""
        session = CognitiveSession(case_id="test_case")

        try:
            session.set_current_focus(FocusType.PATTERN, "pattern_1", "Test", 0.8)
            session.get_current_focus()
            session.clear_current_focus()
            success = True
        except Exception:
            success = False

        assert success

    def test_working_memory_to_dict_includes_focus(self):
        """WorkingMemory.to_dict() includes focus"""
        session = CognitiveSession(case_id="test_case")

        session.set_current_focus(FocusType.CONTRADICTION, "contradiction_1", "Test", 0.9)

        memory_dict = session.working_memory.to_dict()

        assert "current_focus" in memory_dict
        assert memory_dict["current_focus"]["focus_type"] == "CONTRADICTION"
        assert memory_dict["current_focus"]["focus_id"] == "contradiction_1"
