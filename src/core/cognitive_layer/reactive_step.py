"""Phase 4C Part 1: One Controlled Reactive Reasoning Step Orchestration

Orchestrates all Phase 4A-4B methods into a single coherent reactive step
after a doctor answers a check question.

This is pure orchestration - no new logic, only calling existing methods
in the correct order.
"""

import uuid
from typing import Optional, Dict, Any

from .types import (
    ReactiveReasoningStepResult,
    CognitiveCheck,
    CheckStatus,
    ActivationEventType,
    ActivationEvidence,
)


def run_one_reactive_reasoning_step(
    session: "CognitiveSession",  # noqa: F821
    check_id: Optional[str] = None,
) -> Optional[ReactiveReasoningStepResult]:
    """Execute one controlled reactive reasoning step (Phase 4C Part 1)

    Orchestrates the complete evidence→pattern→concept→contradiction→check→focus
    cycle after a doctor answers a check.

    One call = one full pass through all update stages.
    No automatic loop, no convergence detection, no auto-next-check.

    Args:
        session: CognitiveSession instance
        check_id: Specific check to process, or None (uses CurrentFocus selected check)

    Returns:
        ReactiveReasoningStepResult with complete step outcome, or None if no check selected
    """
    # Determine which check to process
    if check_id is None:
        current_focus = session.get_current_focus()
        if current_focus is None or current_focus.focus_id is None:
            return None
        check_id = current_focus.focus_id

    # Validate check exists and has answer
    check = session.concept_checks.get(check_id)
    if check is None:
        raise ValueError(f"Check {check_id} not found")

    if check.answer is None:
        raise ValueError(f"Check {check_id} has no recorded answer")

    # Start step
    step_id = str(uuid.uuid4())
    iteration_at_start = session.iteration

    # Record step start event
    evidence = ActivationEvidence(
        edge_id=f"step:{step_id}",
        reason=f"Starting reactive step for check {check_id}",
        iteration=session.iteration,
        event_type=ActivationEventType.REACTIVE_REASONING_STEP_STARTED,
        contribution=0.0,
        metadata={
            "step_id": step_id,
            "check_id": check_id,
            "answer": check.answer,
            "reasoning_level": "reactive",
        },
    )
    session.history.record_activation_event(f"_step_{step_id}", evidence)

    try:
        # A. Apply answer to session evidence
        session.apply_answer_to_session_evidence(check_id)
        session_evidence_nodes = list(session.session_evidence.keys())

        # B. Build/update effective evidence for affected nodes
        effective_evidence_nodes = []
        for node_id in session_evidence_nodes:
            try:
                session.build_effective_evidence(node_id, None, None)
                effective_evidence_nodes.append(node_id)
            except ValueError:
                # Node not found, skip
                pass

        # C. Re-evaluate patterns from effective evidence
        pattern_results = session.reevaluate_patterns_from_effective_evidence()
        reevaluated_patterns = tuple(sorted(pattern_results.keys()))
        changed_patterns = tuple(
            sorted([pid for pid, r in pattern_results.items() if abs(r.score_delta) > 0.0001])
        )

        # D. Re-evaluate concepts from updated patterns
        concept_results = session.reevaluate_concepts_from_pattern_evaluations()
        reevaluated_concepts = tuple(sorted(concept_results.keys()))
        changed_concepts = tuple(
            sorted([cid for cid, r in concept_results.items() if abs(r.activation_delta) > 0.0001])
        )

        # E. Refresh contradictions after concept re-evaluation
        contradiction_refresh_result = session.refresh_concept_contradictions_after_reevaluation()
        new_contradictions = ()
        cleared_contradictions = ()
        persistent_contradictions = ()

        if contradiction_refresh_result:
            new_contradictions = contradiction_refresh_result.new_contradiction_ids
            cleared_contradictions = contradiction_refresh_result.resolved_contradiction_ids
            persistent_contradictions = contradiction_refresh_result.persistent_contradiction_ids

        # F. Refresh checks after contradiction changes
        check_refresh_result = session.refresh_concept_checks_after_contradiction_refresh()
        new_checks = ()
        invalidated_checks = ()
        persistent_checks = ()

        if check_refresh_result:
            new_checks = check_refresh_result.new_check_ids
            invalidated_checks = check_refresh_result.invalidated_check_ids
            persistent_checks = check_refresh_result.persistent_check_ids

        # G. Refresh current focus after checks changed
        previous_focus_id = session.get_current_focus().focus_id if session.get_current_focus() else None
        session.refresh_current_focus_after_check_refresh()
        current_focus_id = session.get_current_focus().focus_id if session.get_current_focus() else None

        # H. Refresh working memory
        session.refresh_working_memory()

        # Create result
        result = ReactiveReasoningStepResult(
            step_id=step_id,
            source_check_id=check_id,
            source_answer=check.answer,
            session_evidence_node_ids=tuple(session_evidence_nodes),
            effective_evidence_node_ids=tuple(effective_evidence_nodes),
            reevaluated_pattern_ids=reevaluated_patterns,
            changed_pattern_ids=changed_patterns,
            reevaluated_concept_ids=reevaluated_concepts,
            changed_concept_ids=changed_concepts,
            new_contradiction_ids=new_contradictions,
            cleared_contradiction_ids=cleared_contradictions,
            persistent_contradiction_ids=persistent_contradictions,
            new_check_ids=new_checks,
            invalidated_check_ids=invalidated_checks,
            persistent_check_ids=persistent_checks,
            previous_focus_id=previous_focus_id,
            current_focus_id=current_focus_id,
            iteration=iteration_at_start,
            completed=True,
            explanation=f"Completed reactive step from answer to check {check_id}",
        )

        # Store result
        session.reactive_reasoning_step_results[step_id] = result

        # Record step complete event
        evidence = ActivationEvidence(
            edge_id=f"step:{step_id}:complete",
            reason="Reactive step completed successfully",
            iteration=session.iteration,
            event_type=ActivationEventType.REACTIVE_REASONING_STEP_COMPLETED,
            contribution=0.0,
            metadata={
                "step_id": step_id,
                "source_check_id": check_id,
                "source_answer": check.answer,
                "session_evidence_node_ids": list(session_evidence_nodes),
                "changed_pattern_ids": list(changed_patterns),
                "changed_concept_ids": list(changed_concepts),
                "new_contradiction_ids": list(new_contradictions),
                "cleared_contradiction_ids": list(cleared_contradictions),
                "new_check_ids": list(new_checks),
                "invalidated_check_ids": list(invalidated_checks),
                "previous_focus_id": previous_focus_id,
                "current_focus_id": current_focus_id,
                "reasoning_level": "reactive",
            },
        )
        session.history.record_activation_event(f"_step_{step_id}", evidence)

        return result

    except Exception as e:
        # Record failed step event
        evidence = ActivationEvidence(
            edge_id=f"step:{step_id}:failed",
            reason=f"Reactive step failed: {str(e)}",
            iteration=session.iteration,
            event_type=ActivationEventType.REACTIVE_REASONING_STEP_FAILED,
            contribution=0.0,
            metadata={
                "step_id": step_id,
                "check_id": check_id,
                "error_type": type(e).__name__,
                "error_message": str(e),
                "reasoning_level": "reactive",
            },
        )
        session.history.record_activation_event(f"_step_{step_id}", evidence)

        # Return incomplete result on error
        return ReactiveReasoningStepResult(
            step_id=step_id,
            source_check_id=check_id,
            source_answer=check.answer,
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
            iteration=iteration_at_start,
            completed=False,
            explanation=f"Failed at stage: {str(e)}",
            metadata={
                "failed_stage": "unknown",
                "error_type": type(e).__name__,
                "error_message": str(e),
            },
        )
