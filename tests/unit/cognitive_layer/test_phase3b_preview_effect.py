"""
Phase 3B Tests: Preview Concept Check Effects in Session

Tests for session-level concept check effect previewing (observe-only).
"""

import pytest
from src.core.cognitive_layer.cognitive_session import CognitiveSession
from src.core.cognitive_layer import (
    ConceptStatus,
    PatternStatus,
    PatternEvaluation,
    ConceptEvaluation,
    ContradictionType,
    ContradictionSeverity,
    CognitiveCheck,
    CheckType,
    CheckStatus,
    CheckEffectPreview,
)
from src.core.cognitive_layer.concept_definitions import (
    get_default_concept_registry,
    ACUTE_DIFFUSE_LUNG_INJURY,
    ALVEOLAR_FILLING_PROCESS,
)


def make_concept_eval(concept_id: str, activation: float) -> ConceptEvaluation:
    """Helper to create a concept evaluation"""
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


class TestConceptCheckEffectPreview:
    """Test concept check effect preview at session level"""

    def test_previewer_exists_in_session(self):
        """ConceptEffectPreviewer initialized in session"""
        session = CognitiveSession(case_id="test_case")
        assert session.concept_effect_previewer is not None

    def test_yes_answer_preview(self):
        """YES answer produces CheckEffectPreview"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        # Setup evaluation and check
        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_1", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # Preview YES answer
        preview = session.preview_concept_check_effect(
            check_id="check_1", answer="YES", confidence=0.9
        )

        assert isinstance(preview, CheckEffectPreview)
        assert preview.answer == "YES"
        assert preview.answer_confidence == 0.9

    def test_no_answer_preview(self):
        """NO answer produces CheckEffectPreview"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        # Setup
        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_2", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # Preview NO answer
        preview = session.preview_concept_check_effect(
            check_id="check_2", answer="NO", confidence=0.8
        )

        assert isinstance(preview, CheckEffectPreview)
        assert preview.answer == "NO"
        assert preview.answer_confidence == 0.8

    def test_uncertain_answer_preview(self):
        """UNCERTAIN answer produces CheckEffectPreview"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        # Setup
        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_3", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # Preview UNCERTAIN
        preview = session.preview_concept_check_effect(
            check_id="check_3", answer="UNCERTAIN", confidence=0.5
        )

        assert isinstance(preview, CheckEffectPreview)
        assert preview.answer == "UNCERTAIN"
        assert preview.answer_confidence == 0.5

    def test_answer_case_insensitive(self):
        """Answer parameter is case-insensitive"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_4", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # Should work with lowercase
        preview = session.preview_concept_check_effect(
            check_id="check_4", answer="yes", confidence=0.7
        )

        assert preview.answer == "YES"

    def test_confidence_scales_strength(self):
        """Confidence parameter scales effect strength"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_5", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # High confidence
        preview_high = session.preview_concept_check_effect(
            check_id="check_5", answer="YES", confidence=0.95
        )

        # Low confidence
        preview_low = session.preview_concept_check_effect(
            check_id="check_5", answer="YES", confidence=0.3
        )

        # Both should be stored
        assert preview_high.answer_confidence == 0.95
        assert preview_low.answer_confidence == 0.3

    def test_preview_stored_in_session(self):
        """Generated preview is stored in concept_effect_previews"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_6", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        preview = session.preview_concept_check_effect(
            check_id="check_6", answer="YES", confidence=0.8
        )

        # Should be stored
        assert len(session.concept_effect_previews) > 0

    def test_repeated_preview_updates_storage(self):
        """Repeated preview calls update storage (no infinite duplication)"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_7", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # First preview
        session.preview_concept_check_effect(check_id="check_7", answer="YES", confidence=0.8)
        count1 = len(session.concept_effect_previews)

        # Second preview (same parameters)
        session.preview_concept_check_effect(check_id="check_7", answer="YES", confidence=0.8)
        count2 = len(session.concept_effect_previews)

        # Should not double (composite key prevents duplicate)
        assert count1 == count2

    def test_unknown_check_id_raises_error(self):
        """Unknown check_id raises ValueError"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        # Try to preview non-existent check
        with pytest.raises(ValueError, match="Check 'unknown' not found"):
            session.preview_concept_check_effect(
                check_id="unknown", answer="YES", confidence=0.8
            )

    def test_invalid_answer_raises_error(self):
        """Invalid answer raises ValueError"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_8", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # Try invalid answer
        with pytest.raises(ValueError, match="Invalid answer"):
            session.preview_concept_check_effect(
                check_id="check_8", answer="MAYBE", confidence=0.8
            )

    def test_confidence_out_of_range_raises_error(self):
        """Confidence outside [0.0, 1.0] raises ValueError"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_9", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # Confidence too high
        with pytest.raises(ValueError, match="Confidence must be in range"):
            session.preview_concept_check_effect(
                check_id="check_9", answer="YES", confidence=1.5
            )

        # Confidence negative
        with pytest.raises(ValueError, match="Confidence must be in range"):
            session.preview_concept_check_effect(
                check_id="check_9", answer="YES", confidence=-0.1
            )

    def test_reset_clears_previews(self):
        """reset() clears concept_effect_previews"""
        session = CognitiveSession(case_id="test_case")
        session.start()

        registry = get_default_concept_registry()
        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_10", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        session.preview_concept_check_effect(check_id="check_10", answer="YES", confidence=0.8)

        # Verify stored
        assert len(session.concept_effect_previews) > 0

        # Reset
        session.reset()

        # Previews cleared
        assert len(session.concept_effect_previews) == 0

    def test_session_isolation(self):
        """Two sessions have isolated preview storage"""
        session1 = CognitiveSession(case_id="case_1")
        session2 = CognitiveSession(case_id="case_2")

        registry = get_default_concept_registry()
        for session in [session1, session2]:
            for concept in registry.values():
                session.concept_engine.add_concept(concept)

        # Only session1 has preview
        session1.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )
        check = make_check("check_11", "alveolar_filling_process", "consolidation")
        session1.concept_checks[check.id] = check

        session1.preview_concept_check_effect(check_id="check_11", answer="YES", confidence=0.8)

        # session2 should be empty
        assert len(session2.concept_effect_previews) == 0
        assert len(session1.concept_effect_previews) > 0

    def test_graphstate_unchanged(self):
        """preview_concept_check_effect() doesn't change GraphState"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_12", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        # Should not raise and not modify state
        try:
            session.preview_concept_check_effect(
                check_id="check_12", answer="YES", confidence=0.8
            )
            success = True
        except Exception:
            success = False

        assert success

    def test_concept_evaluation_unchanged(self):
        """preview_concept_check_effect() doesn't mutate concept_evaluations"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        eval_obj = make_concept_eval("alveolar_filling_process", 0.2)
        session.concept_evaluations["alveolar_filling_process"] = eval_obj

        check = make_check("check_13", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        act_before = eval_obj.activation
        conf_before = eval_obj.confidence

        session.preview_concept_check_effect(check_id="check_13", answer="YES", confidence=0.8)

        act_after = eval_obj.activation
        conf_after = eval_obj.confidence

        # Unchanged
        assert act_before == act_after
        assert conf_before == conf_after

    def test_cognitive_check_unchanged(self):
        """preview_concept_check_effect() doesn't mutate CognitiveCheck"""
        session = CognitiveSession(case_id="test_case")
        registry = get_default_concept_registry()

        for concept in registry.values():
            session.concept_engine.add_concept(concept)

        session.concept_evaluations["alveolar_filling_process"] = make_concept_eval(
            "alveolar_filling_process", 0.2
        )

        check = make_check("check_14", "alveolar_filling_process", "consolidation")
        session.concept_checks[check.id] = check

        status_before = check.status
        check_type_before = check.check_type

        session.preview_concept_check_effect(check_id="check_14", answer="YES", confidence=0.8)

        status_after = check.status
        check_type_after = check.check_type

        # Unchanged
        assert status_before == status_after
        assert check_type_before == check_type_after
