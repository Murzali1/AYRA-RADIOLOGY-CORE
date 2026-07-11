"""
CFR Integration API

Endpoints for recording and replaying graph-based reasoning cases.
Read-only replay to prevent data corruption.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime

from src.core.cognitive_flight_recorder import (
    get_cfr,
    CaseMetadata,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/cfr", tags=["cognitive_flight_recorder"])

# ===== Request Models =====


class CaseInitRequest(BaseModel):
    """Initialize a new case in CFR"""

    kernel_mode: str = "graph-alpha"
    graph_file: str
    graph_hash: str
    graph_nodes: int
    graph_edges: int
    spectral_radius_original: float
    spectral_radius_normalized: float
    normalization_factor: float
    deep_trace: bool = False
    source: str = "ui"


class EventLogRequest(BaseModel):
    """Log an event"""

    case_id: str
    event_type: str
    payload: Dict[str, Any]


class SnapshotRequest(BaseModel):
    """Save a snapshot"""

    case_id: str
    sequence_number: int
    event_type: str
    graph_state: Dict[str, Any]


class FeedbackRequest(BaseModel):
    """Add physician feedback"""

    case_id: str
    event_id: str
    feedback_type: str  # GOOD_QUESTION, WOULD_ASK_DIFFERENTLY
    question_id: str
    expected_question_id: Optional[str] = None
    comment: Optional[str] = None


# ===== Endpoints =====


@router.post("/cases/initialize")
async def initialize_case(request: CaseInitRequest):
    """Initialize a new case in CFR and return case_id."""
    try:
        cfr = get_cfr()

        metadata = CaseMetadata(
            case_id="",  # Will be generated
            started_at=datetime.now().isoformat(),
            kernel_mode=request.kernel_mode,
            graph_file=request.graph_file,
            graph_hash=request.graph_hash,
            graph_nodes=request.graph_nodes,
            graph_edges=request.graph_edges,
            spectral_radius_original=request.spectral_radius_original,
            spectral_radius_normalized=request.spectral_radius_normalized,
            normalization_factor=request.normalization_factor,
            deep_trace=request.deep_trace,
            source=request.source,
        )

        case_id = cfr.initialize_case(metadata)

        logger.info(f"[CFR API] Case initialized: {case_id}")

        return {
            "status": "success",
            "case_id": case_id,
            "message": f"Case {case_id} initialized in CFR",
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to initialize case: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/events/log")
async def log_event(request: EventLogRequest):
    """Log an event for a case."""
    try:
        cfr = get_cfr()
        event_id = cfr.log_event(request.case_id, request.event_type, request.payload)

        return {
            "status": "success",
            "event_id": event_id,
            "message": f"Event {request.event_type} logged for case {request.case_id}",
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to log event: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/snapshots")
async def save_snapshot(request: SnapshotRequest):
    """Save graph state snapshot."""
    try:
        cfr = get_cfr()
        snapshot_id = cfr.save_snapshot(
            request.case_id,
            request.sequence_number,
            request.event_type,
            request.graph_state,
        )

        return {
            "status": "success",
            "snapshot_id": snapshot_id,
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to save snapshot: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/feedback")
async def add_feedback(request: FeedbackRequest):
    """Add physician feedback (non-blocking)."""
    try:
        cfr = get_cfr()
        feedback_id = cfr.add_feedback(
            request.case_id,
            request.event_id,
            request.feedback_type,
            request.question_id,
            request.expected_question_id,
            request.comment,
        )

        return {
            "status": "success",
            "feedback_id": feedback_id,
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to add feedback: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ===== Replay Endpoints (Read-Only) =====


@router.get("/cases")
async def list_cases(limit: int = 100):
    """List all recorded cases."""
    try:
        cfr = get_cfr()
        cases = cfr.list_cases(limit)

        return {
            "status": "success",
            "cases": cases,
            "total": len(cases),
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to list cases: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cases/{case_id}")
async def get_case(case_id: str):
    """Get case metadata."""
    try:
        cfr = get_cfr()
        case = cfr.get_case(case_id)

        if not case:
            raise HTTPException(status_code=404, detail=f"Case {case_id} not found")

        return {
            "status": "success",
            "case": case,
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to get case: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cases/{case_id}/events")
async def get_events(case_id: str, limit: int = 1000):
    """Get all events for a case."""
    try:
        cfr = get_cfr()
        events = cfr.get_events(case_id, limit)

        return {
            "status": "success",
            "case_id": case_id,
            "events": events,
            "total": len(events),
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to get events: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cases/{case_id}/snapshots")
async def get_snapshots(case_id: str):
    """Get all snapshots for a case."""
    try:
        cfr = get_cfr()
        snapshots = cfr.get_snapshots(case_id)

        return {
            "status": "success",
            "case_id": case_id,
            "snapshots": snapshots,
            "total": len(snapshots),
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to get snapshots: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cases/{case_id}/feedback")
async def get_feedback(case_id: str):
    """Get physician feedback for a case."""
    try:
        cfr = get_cfr()
        feedback = cfr.get_feedback(case_id)

        return {
            "status": "success",
            "case_id": case_id,
            "feedback": feedback,
            "total": len(feedback),
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to get feedback: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cases/{case_id}/verify-integrity")
async def verify_integrity(case_id: str):
    """Verify hash-chain integrity for a case."""
    try:
        cfr = get_cfr()
        result = cfr.verify_integrity(case_id)

        return {
            "status": "success",
            "case_id": case_id,
            "integrity": result,
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to verify integrity: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cases/{case_id}/replay")
async def replay_case(case_id: str):
    """Get complete replay data for a case (timeline view)."""
    try:
        cfr = get_cfr()

        case = cfr.get_case(case_id)
        if not case:
            raise HTTPException(status_code=404, detail=f"Case {case_id} not found")

        events = cfr.get_events(case_id)
        snapshots = cfr.get_snapshots(case_id)
        feedback = cfr.get_feedback(case_id)

        return {
            "status": "success",
            "case": case,
            "events": events,
            "snapshots": snapshots,
            "feedback": feedback,
            "message": f"Replay data for case {case_id} - use events[i] as timeline",
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to replay case: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cases/{case_id}/complete")
async def complete_case(case_id: str):
    """Mark case as completed."""
    try:
        cfr = get_cfr()
        cfr.complete_case(case_id)

        return {
            "status": "success",
            "case_id": case_id,
            "message": f"Case {case_id} marked as completed",
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to complete case: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cases/{case_id}/reset")
async def reset_case(case_id: str):
    """Mark case as reset (history preserved)."""
    try:
        cfr = get_cfr()
        cfr.reset_case(case_id)

        return {
            "status": "success",
            "case_id": case_id,
            "message": f"Case {case_id} reset - history preserved in CFR",
        }

    except Exception as e:
        logger.error(f"[CFR API] Failed to reset case: {e}")
        raise HTTPException(status_code=500, detail=str(e))
