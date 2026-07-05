"""Ayra Core API — Main diagnostic entry point

Pure diagnostic functions without HTTP or UI.
"""

from typing import Optional, List, Dict, Any, Set
from pydantic import BaseModel

from .syndrome_engine import SyndromeEngine
from .differential_engine import DifferentialEngine
from .report_engine import ReportEngine
from .location_evidence_adapter import LocationEvidenceAdapter
from .clinical_facts_registry import ClinicalFactsRegistry


class DiagnosticRequest(BaseModel):
    """Input to Ayra Core diagnostic engine"""
    pattern: str
    location_context: Dict[str, Any]
    characteristics: Dict[str, Any] = {}
    answered_questions: List[str] = []


class DiagnosticResponse(BaseModel):
    """Output from Ayra Core diagnostic engine"""
    description: Optional[str] = None
    impression: Optional[str] = None
    differential: List[Dict[str, Any]] = []
    reasoning: Optional[str] = None
    syndrome_detected: Optional[List[str]] = None
    status: str = "ok"


def diagnose(
    pattern: str,
    location_context: Dict[str, Any],
    characteristics: Dict[str, Any] = None,
    answered_questions: List[str] = None,
) -> DiagnosticResponse:
    """
    Main diagnostic function for Ayra Core.

    Input:
        pattern: Pattern identifier (e.g., "reticulation", "honeycombing")
        location_context: Location metadata (laterality, distribution, extent)
        characteristics: Answered characteristic questions
        answered_questions: List of answered question IDs

    Output:
        DiagnosticResponse with:
        - description: CT finding description in Russian
        - impression: Clinical impression
        - differential: Ranked diagnosis list
        - reasoning: Clinical reasoning
        - syndrome_detected: Detected syndromes

    Example:
        >>> response = diagnose(
        ...     pattern="reticulation",
        ...     location_context={
        ...         "laterality": "bilateral",
        ...         "distribution": "lower",
        ...         "extent": "extensive"
        ...     },
        ...     characteristics={
        ...         "reticulation_distribution": "lower",
        ...         "reticulation_symmetry": "bilateral_symmetric"
        ...     }
        ... )
        >>> print(response.impression)
        "КТ-картина наиболее соответствует типичному UIP-паттерну..."
    """

    if characteristics is None:
        characteristics = {}
    if answered_questions is None:
        answered_questions = []

    try:
        # Step 1: Convert location context to evidence findings
        location_adapter = LocationEvidenceAdapter()
        location_features = location_adapter.convert_to_evidence_findings(
            location_context
        )

        # Step 2: Build complete findings set
        # Include pattern itself + derived location features + characteristics
        evidence_findings: Set[str] = {pattern}

        if location_features:
            evidence_findings.update(location_features)

        # Add characteristics as findings
        for char_key, char_value in characteristics.items():
            if char_value:  # Only if not empty
                evidence_findings.add(char_key)

        # Step 3: Detect syndromes
        syndrome_engine = SyndromeEngine()
        syndromes = syndrome_engine.detect_syndromes(
            evidence_findings, location_context
        )

        # Step 4: Generate differential diagnoses
        differential_engine = DifferentialEngine()
        differential_result = differential_engine.generate_differential(
            evidence_findings, syndromes or [], location_context
        )

        # Ensure differential is a dict
        if isinstance(differential_result, dict):
            differential_dict = differential_result
        elif isinstance(differential_result, list):
            # Convert list to dict format
            differential_dict = {
                "primary_candidate": differential_result[0] if differential_result else None,
                "alternative_candidates": differential_result[1:] if len(differential_result) > 1 else []
            }
        else:
            differential_dict = {}

        # Step 5: Generate report
        report_engine = ReportEngine()
        report = report_engine.generate_report(
            evidence_findings,
            syndromes or [],
            differential_dict,
            location_context
        )

        # Extract report components
        description = report.get("description", "") if report else ""
        impression = report.get("impression", "") if report else ""
        reasoning = report.get("reasoning", "") if report else ""
        differential_list = report.get("differential", []) if report else []

        return DiagnosticResponse(
            description=description,
            impression=impression,
            differential=differential_list,
            reasoning=reasoning,
            syndrome_detected=list(syndromes) if syndromes else None,
            status="ok"
        )

    except Exception as e:
        return DiagnosticResponse(
            status="error",
            reasoning=f"Diagnostic error: {str(e)}"
        )


def get_next_question(
    pattern: str,
    location_context: Dict[str, Any],
    answered_questions: List[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Get next question in diagnostic workflow.

    Input:
        pattern: Pattern identifier
        location_context: Location metadata
        answered_questions: List of already-answered question IDs

    Output:
        Next question dict or None if workflow complete

    Example:
        >>> question = get_next_question(
        ...     pattern="reticulation",
        ...     location_context={"laterality": "bilateral"},
        ...     answered_questions=["reticulation_distribution"]
        ... )
        >>> if question:
        ...     print(question["text"])  # "Есть ли симметричное распределение?"
        ... else:
        ...     print("Workflow complete")
    """

    if answered_questions is None:
        answered_questions = []

    # NOTE: Question engine integration is complex and requires WorkflowEngine
    # For now, return None (workflow complete) or implement simplified logic
    return None
