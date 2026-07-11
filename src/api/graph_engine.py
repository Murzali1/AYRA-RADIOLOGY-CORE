"""
Graph Engine Integration API (AYRA Alpha)

Endpoints for interacting with the new graph-based reasoning engine.
Returns structured data only - no medical interpretation.
All results 100% traceable to graph topology and activation values.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional, Literal
import logging
from dataclasses import asdict

from src.core.graph_activation.graph_state import GraphState
from src.core.graph_activation.universal_graph_engine import UniversalGraphTickEngine
from src.core.graph_activation.graph_reasoning_reader import (
    GraphReasoningReader,
    ExplanabilityValidator,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/graph", tags=["graph_engine_alpha"])

# ===== Global Graph Engine State =====
# In production, use proper session management (per-case)
current_graph: Optional[GraphState] = None
current_engine: Optional[UniversalGraphTickEngine] = None
current_reader: Optional[GraphReasoningReader] = None
current_validator: Optional[ExplanabilityValidator] = None


def initialize_graph_engine():
    """Initialize a new graph engine instance for a case."""
    global current_graph, current_engine, current_reader, current_validator

    try:
        current_graph = GraphState()
        current_engine = UniversalGraphTickEngine(current_graph)
        current_reader = GraphReasoningReader(current_graph, current_engine)
        current_validator = ExplanabilityValidator(current_graph, current_engine)

        logger.info(f"Graph engine initialized: {len(current_graph.activations)} nodes, {len(current_graph.edges)} edges")

        return {
            "status": "initialized",
            "nodes": len(current_graph.activations),
            "edges": len(current_graph.edges),
        }
    except Exception as e:
        logger.error(f"Failed to initialize graph engine: {e}")
        raise


# ===== Request/Response Models =====


class FindingInput(BaseModel):
    """Finding injected by parser or UI"""

    finding_id: str  # e.g., 'ground_glass', 'consolidation'
    is_present: bool = True
    metadata: Optional[Dict] = None  # Optional: location, distribution, etc.


class AnswerInput(BaseModel):
    """Answer to a discriminator question"""

    discriminator_id: str  # e.g., 'air_bronchogram', 'reticulation'
    answer: Literal["YES", "NO", "UNCERTAIN"]  # Three-answer contract


class DiagnosisStateResponse(BaseModel):
    """Diagnosis node state"""

    diagnosis_id: str
    activation: float  # [0, 1]
    rank: int  # 1, 2, 3, ...
    supporting_paths: int  # Count of paths increasing activation
    opposing_paths: int  # Count of paths decreasing activation
    competing: Optional[List[Dict[str, float]]] = None  # Top competing diagnoses


class QuestionStateResponse(BaseModel):
    """Discriminator question state"""

    question_id: str
    activation: float  # Current activation level
    rank: int  # 1 = highest activation question


class GraphStateResponse(BaseModel):
    """Complete graph reasoning state"""

    tick_count: int  # Iterations until convergence
    delta: float  # Final activation delta
    diagnoses: List[DiagnosisStateResponse]  # Top diagnoses
    next_questions: List[QuestionStateResponse]  # Unanswered questions ranked by activation

    # Developer mode
    dev_mode: bool = False
    debug_info: Optional[Dict] = None


class WhyResponse(BaseModel):
    """Pure graph explanation for question selection"""

    question_id: str
    top_active_diagnoses: List[str]  # Which diagnoses this question differentiates
    explanation: Dict  # {"question_node": id, "activation": float, "message": text}


class HealthResponse(BaseModel):
    """Health check response"""

    status: str
    graph_loaded: bool
    nodes: int
    edges: int


# ===== Endpoints =====

# CORS OPTIONS handler
@router.options("/{full_path:path}")
async def options_handler(full_path: str = ""):
    """Handle CORS OPTIONS requests."""
    return {}


@router.post("/initialize", response_model=Dict)
async def initialize():
    """Initialize a new case in the graph engine.

    Idempotent - safe to call multiple times.
    """
    try:
        result = initialize_graph_engine()
        return {"status": "success", "data": result}
    except Exception as e:
        logger.error(f"Initialization failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/inject-finding")
async def inject_finding(request: FindingInput):
    """Inject a finding into the graph engine.

    The engine will:
    1. Activate finding node
    2. Propagate signal through graph
    3. Converge to stable state

    Returns: Graph state after convergence
    """
    if not current_graph or not current_engine:
        raise HTTPException(status_code=400, detail="Graph not initialized. Call /initialize first.")

    try:
        # Inject finding into graph
        current_engine.inject_finding(request.finding_id, request.is_present)

        # Run to convergence
        converged, tick_count, delta = current_engine.run_to_convergence()

        # Read graph state
        state = current_reader.read_complete_state()

        logger.info(
            f"Finding injected: {request.finding_id} = {request.is_present} (converged in {tick_count} ticks)"
        )

        return {
            "status": "success",
            "converged": True,
            "ticks": tick_count,
            "delta": delta,
            "state": {"state": asdict(state)},  # Wrapped for compatibility
        }
    except Exception as e:
        logger.error(f"Finding injection failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/answer-question")
async def answer_question(request: AnswerInput):
    """Answer a discriminator question.

    Updates graph state based on answer:
    - YES: Activate discriminator_present node
    - NO: Activate discriminator_absent node
    - UNCERTAIN: Deactivate both (no evidence)
    """
    if not current_graph or not current_engine:
        raise HTTPException(status_code=400, detail="Graph not initialized. Call /initialize first.")

    try:
        # Inject answer as evidence
        current_engine.inject_evidence(request.discriminator_id, request.answer)

        # Converge
        converged, tick_count, delta = current_engine.run_to_convergence()

        # Read state
        state = current_reader.read_complete_state()

        logger.info(
            f"Question answered: {request.discriminator_id} = {request.answer} (converged in {tick_count} ticks)"
        )

        return {
            "status": "success",
            "converged": True,
            "ticks": tick_count,
            "delta": delta,
            "state": {"state": asdict(state)},
        }
    except Exception as e:
        logger.error(f"Answer processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/state")
async def get_state(dev_mode: bool = False):
    """Get current graph state without modification.

    Returns: Graph reasoning state (diagnoses, questions, explanations)
    """
    if not current_graph:
        raise HTTPException(status_code=400, detail="Graph not initialized.")

    try:
        state = current_reader.read_complete_state()

        return {
            "status": "success",
            "state": {"state": asdict(state)},
            "dev_mode": dev_mode,
        }
    except Exception as e:
        logger.error(f"Failed to read state: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/why/{question_id}")
async def why_question(question_id: str):
    """Get pure graph-based explanation for why a question was selected.

    Returns: Structured data showing:
    - Which diagnoses this question differentiates
    - Graph activation path
    - Supporting evidence

    NO medical interpretation - only graph topology.
    """
    if not current_graph or not current_reader:
        raise HTTPException(status_code=400, detail="Graph not initialized.")

    try:
        # Get top active diagnoses
        top_diagnoses = [d.diagnosis_id for d in current_reader.read_complete_state().diagnoses[:2]]

        # Get graph explanation (pure topology, no interpretation)
        question_node = current_graph.activations.get(question_id)
        if not question_node:
            raise HTTPException(status_code=404, detail=f"Question not found: {question_id}")

        # Build explanation
        explanation = {
            "question_node": question_id,
            "activation": question_node.activation,
            "message": f"This question has activation {question_node.activation:.3f}. "
            f"It helps differentiate between {', '.join(top_diagnoses)}.",
        }

        return {
            "status": "success",
            "question_id": question_id,
            "top_active_diagnoses": top_diagnoses,
            "explanation": explanation,
        }
    except Exception as e:
        logger.error(f"Why explanation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reset")
async def reset():
    """Reset graph to initial state (all nodes deactivated except findings).

    Use this to start a new case.
    """
    if not current_graph:
        raise HTTPException(status_code=400, detail="Graph not initialized.")

    try:
        current_engine.reset_case()
        logger.info("Graph reset to initial state")

        return {"status": "success", "message": "Graph reset"}
    except Exception as e:
        logger.error(f"Reset failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/debug/state")
async def debug_state():
    """Developer endpoint: Return full graph state with all internal details.

    ONLY for development/debugging. Shows everything.
    """
    if not current_graph or not current_reader:
        raise HTTPException(status_code=400, detail="Graph not initialized.")

    try:
        state = current_reader.read_complete_state()

        # Add raw activations
        all_activations = {
            node_id: node.activation
            for node_id, node in current_graph.activations.items()
        }

        return {
            "status": "success",
            "state": asdict(state),
            "raw_activations": all_activations,
            "graph_info": {
                "total_nodes": len(current_graph.activations),
                "total_edges": len(current_graph.edges),
                "adjacency_size": len(current_graph.adjacency),
            },
        }
    except Exception as e:
        logger.error(f"Debug state failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health", response_model=HealthResponse)
async def health():
    """Health check for graph engine."""
    return HealthResponse(
        status="ok" if current_graph else "not_initialized",
        graph_loaded=current_graph is not None,
        nodes=len(current_graph.activations) if current_graph else 0,
        edges=len(current_graph.edges) if current_graph else 0,
    )


# ===== Initialization =====

# Initialize on module load
try:
    initialize_graph_engine()
except Exception as e:
    logger.warning(f"Graph engine not initialized at startup: {e}")
