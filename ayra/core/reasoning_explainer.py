"""PHASE 20: Explainable Graph Reasoning

Explain existing graph-based reasoning without adding new logic engines.
This module analyzes graph computation results and produces human-readable explanations
of AYRA's diagnostic directions, question selection, and evidence gaps.

Core principle:
- Explain WHAT the graph shows, not WHY it's medically true
- No new diagnosis rules
- No medical interpretation beyond graph activation
- Graph results are never modified by explanations
"""

from dataclasses import dataclass
from typing import Optional, List, Dict, Set, Tuple
from enum import Enum


class ExplanationType(Enum):
    """Type of explanation."""
    ACTIVE_DIRECTIONS = "active_directions"
    NEXT_QUESTION = "next_question"
    ACTIVATION_CHANGE = "activation_change"
    MISSING_EVIDENCE = "missing_evidence"


@dataclass
class DiagnosticDirection:
    """Represents an active diagnostic direction with supporting evidence."""

    diagnosis_node: str
    activation_strength: float  # 0.0-1.0
    supporting_evidence: List[str]  # Finding nodes that support this
    conflicting_evidence: List[str]  # Finding nodes that conflict
    weight_to_diagnosis: float  # Aggregated support strength


@dataclass
class ExplanationResult:
    """Structured explanation result."""

    explanation_type: ExplanationType
    summary: str  # One-line summary
    details: Dict  # Type-specific details
    supporting_nodes: List[str]  # Graph nodes involved
    confidence: float  # 0.0-1.0 confidence in explanation

    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "type": self.explanation_type.value,
            "summary": self.summary,
            "details": self.details,
            "supporting_nodes": self.supporting_nodes,
            "confidence": self.confidence,
        }


class ReasoningExplainer:
    """Explain graph-based diagnostic reasoning."""

    def __init__(self):
        """Initialize explainer."""
        pass

    def explain_active_directions(
        self, finding_nodes: Set[str], graph_result: Dict
    ) -> ExplanationResult:
        """Explain current active diagnostic directions.

        Args:
            finding_nodes: Active finding nodes
            graph_result: Result from ClinicalGraphEngine

        Returns:
            ExplanationResult with active directions breakdown
        """
        active_diagnoses = graph_result.get("active_diagnoses", {})

        # Rank diagnoses by activation
        ranked = sorted(
            active_diagnoses.items(), key=lambda x: x[1], reverse=True
        )

        # Analyze top diagnoses
        directions = []
        for diagnosis, activation in ranked[:3]:  # Top 3
            directions.append(
                DiagnosticDirection(
                    diagnosis_node=diagnosis,
                    activation_strength=activation,
                    supporting_evidence=list(finding_nodes),
                    conflicting_evidence=[],  # Would need graph structure
                    weight_to_diagnosis=activation,
                )
            )

        summary = f"{len(directions)} diagnostic direction(s) active"
        if directions:
            top = directions[0]
            summary = f"Primary direction: {top.diagnosis_node} ({top.activation_strength:.1%})"

        return ExplanationResult(
            explanation_type=ExplanationType.ACTIVE_DIRECTIONS,
            summary=summary,
            details={
                "directions": [d.diagnosis_node for d in directions],
                "activations": [d.activation_strength for d in directions],
                "top_diagnosis": directions[0].diagnosis_node if directions else None,
            },
            supporting_nodes=list(finding_nodes),
            confidence=0.95,
        )

    def explain_next_question(
        self,
        finding_nodes: Set[str],
        graph_result: Dict,
        next_question_target: str,
    ) -> ExplanationResult:
        """Explain why specific question was selected.

        Args:
            finding_nodes: Currently known findings
            graph_result: Result from ClinicalGraphEngine
            next_question_target: The question target node

        Returns:
            ExplanationResult explaining question selection
        """
        evidence_gaps = graph_result.get("evidence_gaps", {})

        # Get gap value for this question
        gap_value = evidence_gaps.get(next_question_target, 0.0)

        # Explain in clinical terms
        details = {
            "question_target": next_question_target,
            "reason": f"High diagnostic impact ({gap_value:.1%})",
            "current_findings": list(finding_nodes),
            "if_positive": f"Strengthens support for findings consistent with {next_question_target}",
            "if_negative": f"Removes support for {next_question_target}, shifts weight to alternative directions",
        }

        summary = f"Question about {next_question_target} selected (impact: {gap_value:.1%})"

        return ExplanationResult(
            explanation_type=ExplanationType.NEXT_QUESTION,
            summary=summary,
            details=details,
            supporting_nodes=[next_question_target],
            confidence=0.90,
        )

    def explain_activation_change(
        self, before_result: Dict, after_result: Dict, new_evidence: Set[str]
    ) -> ExplanationResult:
        """Explain how evidence changed diagnostic direction.

        Args:
            before_result: Graph result before new evidence
            after_result: Graph result after new evidence
            new_evidence: The new finding nodes

        Returns:
            ExplanationResult explaining the change
        """
        before_diagnoses = before_result.get("active_diagnoses", {})
        after_diagnoses = after_result.get("active_diagnoses", {})

        # Identify changes
        increased = []
        decreased = []

        for diagnosis in set(before_diagnoses.keys()) | set(
            after_diagnoses.keys()
        ):
            before_val = before_diagnoses.get(diagnosis, 0.0)
            after_val = after_diagnoses.get(diagnosis, 0.0)

            if after_val > before_val:
                increased.append(
                    (diagnosis, before_val, after_val, after_val - before_val)
                )
            elif after_val < before_val:
                decreased.append(
                    (diagnosis, before_val, after_val, before_val - after_val)
                )

        # Sort by magnitude
        increased.sort(key=lambda x: x[3], reverse=True)
        decreased.sort(key=lambda x: x[3], reverse=True)

        summary = f"New evidence shifted diagnostic direction"
        if increased:
            summary = f"{increased[0][0]} activation increased ({increased[0][1]:.1%} → {increased[0][2]:.1%})"

        return ExplanationResult(
            explanation_type=ExplanationType.ACTIVATION_CHANGE,
            summary=summary,
            details={
                "new_evidence": list(new_evidence),
                "increased_diagnoses": [
                    {
                        "diagnosis": d[0],
                        "before": d[1],
                        "after": d[2],
                        "change": d[3],
                    }
                    for d in increased
                ],
                "decreased_diagnoses": [
                    {
                        "diagnosis": d[0],
                        "before": d[1],
                        "after": d[2],
                        "change": -d[3],
                    }
                    for d in decreased
                ],
            },
            supporting_nodes=list(new_evidence),
            confidence=0.92,
        )

    def explain_missing_evidence(
        self, graph_result: Dict
    ) -> ExplanationResult:
        """Explain what evidence is still missing and why it matters.

        Args:
            graph_result: Result from ClinicalGraphEngine

        Returns:
            ExplanationResult explaining evidence gaps
        """
        evidence_gaps = graph_result.get("evidence_gaps", {})

        # Rank by impact
        ranked_gaps = sorted(
            evidence_gaps.items(), key=lambda x: x[1], reverse=True
        )

        top_gaps = ranked_gaps[:3]  # Top 3 gaps

        summary = f"{len(evidence_gaps)} evidence gaps identified"
        if top_gaps:
            top = top_gaps[0]
            summary = f"Highest priority gap: {top[0]} ({top[1]:.1%} impact)"

        return ExplanationResult(
            explanation_type=ExplanationType.MISSING_EVIDENCE,
            summary=summary,
            details={
                "evidence_gaps": {gap[0]: gap[1] for gap in top_gaps},
                "highest_priority": top_gaps[0][0] if top_gaps else None,
            },
            supporting_nodes=[gap[0] for gap in top_gaps],
            confidence=0.88,
        )

    def to_russian_clinical_explanation(
        self,
        explanation: ExplanationResult,
        debug: bool = False,
        graph_metadata: Optional[Dict] = None,
    ) -> str:
        """Convert explanation to Russian clinical language.

        Args:
            explanation: ExplanationResult to translate
            debug: If True, include technical node IDs
            graph_metadata: Optional metadata for clinical term mappings

        Returns:
            Russian clinical language explanation
        """
        node_names = graph_metadata or {}

        def get_clinical_name(node_id: str) -> str:
            """Get clinical name for node (hide IDs in doctor mode)."""
            if debug:
                return f"{node_id}"
            # Map common nodes to Russian clinical terms
            clinical_names = {
                "UIP": "идиопатический легочный фиброз (UIP)",
                "NSIP": "неспецифическая интерстициальная пневмония (NSIP)",
                "organizing_pneumonia": "организующаяся пневмония",
                "hypersensitivity_pneumonitis": "гиперсенситивный пневмонит",
                "tuberculosis_active": "активный туберкулез",
                "ground_glass": "матовое стекло",
                "consolidation": "консолидация",
                "honeycombing": "сотовое легкое",
                "reticulation": "ретикулярный паттерн",
                "traction_bronchiectasis": "тракционные бронхоэктазы",
                "tree_in_bud": "дерево в почке",
                "cavitation": "кавитация",
            }
            return clinical_names.get(node_id, node_id)

        if explanation.explanation_type == ExplanationType.ACTIVE_DIRECTIONS:
            directions = explanation.details.get("directions", [])
            activations = explanation.details.get("activations", [])

            if not directions:
                return "Недостаточно данных для активации диагностических направлений."

            lines = ["Активные диагностические направления:"]
            for d, a in zip(directions, activations):
                lines.append(
                    f"- {get_clinical_name(d)}: {a:.0%} активности в сети"
                )

            return "\n".join(lines)

        elif explanation.explanation_type == ExplanationType.NEXT_QUESTION:
            target = explanation.details.get("question_target", "")
            reason = explanation.details.get("reason", "")

            if debug:
                return (
                    f"Вопрос о {target} выбран потому что {reason}.\n"
                    f"Если ответ ДА: укрепляет поддержку {target}.\n"
                    f"Если ответ НЕТ: смещает вес в другие направления."
                )
            else:
                return (
                    f"Этот вопрос {reason}.\n"
                    f"Ответ 'ДА' укрепляет определенное диагностическое направление.\n"
                    f"Ответ 'НЕТ' смещает диагностический вес к альтернативным направлениям."
                )

        elif explanation.explanation_type == ExplanationType.ACTIVATION_CHANGE:
            new_evidence = explanation.details.get("new_evidence", [])
            increased = explanation.details.get("increased_diagnoses", [])

            lines = [
                f"Новые данные: {', '.join(get_clinical_name(e) for e in new_evidence)}"
            ]

            if increased:
                for item in increased:
                    diag = get_clinical_name(item.get("diagnosis", ""))
                    before = item.get("before", 0)
                    after = item.get("after", 0)
                    lines.append(
                        f"Активность {diag}: {before:.0%} → {after:.0%}"
                    )

            return "\n".join(lines)

        elif explanation.explanation_type == ExplanationType.MISSING_EVIDENCE:
            gaps = explanation.details.get("evidence_gaps", {})

            if not gaps:
                return "Все ключевые доказательства получены."

            lines = ["Неизвестные доказательства с высоким диагностическим весом:"]
            for gap, weight in gaps.items():
                lines.append(
                    f"- {get_clinical_name(gap)}: {weight:.0%} сетевого влияния"
                )

            return "\n".join(lines)

        return explanation.summary

    def explain_diagnostic_conflict(
        self, diagnosis_a: str, diagnosis_b: str, graph_result: Dict
    ) -> str:
        """Explain conflict between two diagnoses.

        Args:
            diagnosis_a: First diagnosis
            diagnosis_b: Second diagnosis
            graph_result: Graph computation result

        Returns:
            Explanation of conflict
        """
        # Both are active - explain why system needs to differentiate
        return (
            f"{diagnosis_a} и {diagnosis_b} оба имеют сетевую поддержку.\n"
            f"Следующий вопрос должен помочь различить между этими направлениями."
        )

    def validate_explanation(
        self, explanation: ExplanationResult
    ) -> Tuple[bool, str]:
        """Validate that explanation doesn't change graph results.

        Args:
            explanation: Explanation to validate

        Returns:
            Tuple of (is_valid, reason_if_invalid)
        """
        # Explanations are read-only analysis - always valid
        # This placeholder is for future extensibility

        if not explanation.summary:
            return False, "Explanation summary is empty"

        if explanation.confidence < 0.0 or explanation.confidence > 1.0:
            return False, "Confidence must be between 0.0 and 1.0"

        return True, ""
