"""PHASE 21: Anti-Miss Guardian

Continuously estimate what has NOT been evaluated that may change diagnostic direction.
Reduce missed findings through intelligent gap analysis.

Core principle:
- UNKNOWN ≠ NEGATIVE
- Everything from graph coverage only
- No diagnosis rules
- No new reasoning engine
- Focus: what hasn't been evaluated? What's high-risk?
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Set, Tuple
from enum import Enum
from datetime import datetime


class NodeEvaluationStatus(Enum):
    """Status of a finding node evaluation."""
    REVIEWED = "reviewed"              # Doctor explicitly evaluated
    NEGATIVE = "negative"              # Doctor said "not present"
    UNKNOWN = "unknown"                # Never discussed
    PARTIAL = "partial"                # Partially evaluated


class DiagnosticPathway(Enum):
    """Clinical pathways affected by findings."""
    FIBROSIS = "fibrosis"              # ILD/UIP pathway
    INFECTION = "infection"            # Pneumonia/TB pathway
    MALIGNANCY = "malignancy"          # Cancer pathway
    INFLAMMATION = "inflammation"      # Organizing pneumonia, HP
    VASCULAR = "vascular"              # PE, heart disease
    AIRWAY = "airway"                  # Airway disease
    GENERAL = "general"                # Non-specific findings


@dataclass
class NodeEvaluationHistory:
    """History of how a node was evaluated."""
    node_id: str
    status: NodeEvaluationStatus
    evaluation_timestamp: Optional[str] = None
    doctor_statement: Optional[str] = None  # What doctor said
    affected_pathways: List[DiagnosticPathway] = field(
        default_factory=list
    )

    def is_unknown(self) -> bool:
        """Check if truly unknown."""
        return self.status == NodeEvaluationStatus.UNKNOWN

    def is_negative(self) -> bool:
        """Check if explicitly negative."""
        return self.status == NodeEvaluationStatus.NEGATIVE

    def is_reviewed(self) -> bool:
        """Check if reviewed (regardless of result)."""
        return self.status in [
            NodeEvaluationStatus.REVIEWED,
            NodeEvaluationStatus.NEGATIVE,
        ]


@dataclass
class MissRisk:
    """Risk of missing a particular finding."""
    finding_node: str
    miss_probability: float  # 0.0-1.0
    diagnostic_impact: float  # 0.0-1.0 impact on diagnosis
    affected_diagnoses: List[str]  # Which diagnoses would change
    clinical_reason: str  # Why this matters
    affected_pathway: DiagnosticPathway


@dataclass
class CompletenessScore:
    """Study completeness breakdown by pathway."""
    overall_completeness: float  # 0-100%
    lung_parenchyma: float
    fibrotic_pathway: float
    infection_pathway: float
    malignancy_pathway: float
    pleura: float
    mediastinum: float
    airway_evaluation: float
    vascular_evaluation: float

    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "overall": f"{self.overall_completeness:.0f}%",
            "lung_parenchyma": f"{self.lung_parenchyma:.0f}%",
            "fibrotic_pathway": f"{self.fibrotic_pathway:.0f}%",
            "infection_pathway": f"{self.infection_pathway:.0f}%",
            "malignancy_pathway": f"{self.malignancy_pathway:.0f}%",
            "pleura": f"{self.pleura:.0f}%",
            "mediastinum": f"{self.mediastinum:.0f}%",
            "airway_evaluation": f"{self.airway_evaluation:.0f}%",
            "vascular_evaluation": f"{self.vascular_evaluation:.0f}%",
        }


@dataclass
class SafetyAuditItem:
    """Item to review before finalizing report."""
    finding_name: str  # Clinical name
    finding_node: str  # Graph node
    reason: str  # Why review matters
    affected_pathway: DiagnosticPathway
    clinical_impact: str  # "Very High" / "High" / "Medium"


@dataclass
class AttentionMapData:
    """Data structure for future UI attention map."""
    reviewed_nodes: Set[str]           # Nodes explicitly evaluated
    unknown_nodes: Set[str]            # Nodes never discussed
    negative_nodes: Set[str]           # Nodes explicitly negative
    high_risk_unknown: Set[str]        # High-risk missing evaluation
    critical_unknown: Set[str]         # Critical pathway missing
    miss_risk_ranking: List[MissRisk]  # Ranked by risk


@dataclass
class AntiMissResult:
    """Complete anti-miss analysis result."""

    # What hasn't been evaluated?
    not_evaluated: List[str]           # Nodes not yet evaluated

    # What's high risk?
    miss_risks: List[MissRisk]         # Ranked by risk

    # Study completeness
    completeness: CompletenessScore

    # Safety audit before report
    safety_recommendations: List[SafetyAuditItem]

    # Russian summary
    russian_summary: str

    # Attention map data
    attention_map: AttentionMapData

    # Metadata
    evaluation_timestamp: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )

    # Graph coverage source
    graph_result: Dict = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "not_evaluated": self.not_evaluated,
            "miss_risks": [
                {
                    "finding": r.finding_node,
                    "miss_probability": r.miss_probability,
                    "impact": r.diagnostic_impact,
                    "reason": r.clinical_reason,
                }
                for r in self.miss_risks
            ],
            "completeness": self.completeness.to_dict(),
            "safety_recommendations": [
                {
                    "finding": s.finding_name,
                    "reason": s.reason,
                    "impact": s.clinical_impact,
                }
                for s in self.safety_recommendations
            ],
            "russian_summary": self.russian_summary,
            "timestamp": self.evaluation_timestamp,
        }


class AntiMissGuardian:
    """Guardian for reducing missed findings."""

    # Define important finding nodes by pathway
    FIBROSIS_FINDINGS = {
        "honeycombing",
        "reticulation",
        "traction_bronchiectasis",
        "subpleural_distribution",
        "upper_lobe_predominance",
    }

    INFECTION_FINDINGS = {
        "tree_in_bud",
        "cavitation",
        "consolidation",
        "lymphadenopathy",
        "air_bronchograms",
    }

    MALIGNANCY_FINDINGS = {
        "lymphadenopathy",
        "mediastinal_involvement",
        "pleural_effusion",
        "pleural_thickening",
    }

    PLEURAL_FINDINGS = {
        "pleural_effusion",
        "pleural_thickening",
        "pleural_nodules",
    }

    MEDIASTINAL_FINDINGS = {
        "lymphadenopathy",
        "mediastinal_widening",
        "pericardial_effusion",
    }

    AIRWAY_FINDINGS = {
        "tree_in_bud",
        "bronchial_wall_thickening",
        "bronchiectasis",
        "air_trapping",
    }

    def __init__(self):
        """Initialize guardian."""
        pass

    def analyze_study(
        self,
        finding_nodes: Set[str],
        graph_result: Dict,
        evaluation_history: Dict[str, NodeEvaluationHistory],
    ) -> AntiMissResult:
        """Complete anti-miss analysis.

        Args:
            finding_nodes: Currently evaluated findings
            graph_result: Graph computation result
            evaluation_history: History of how each node was evaluated

        Returns:
            AntiMissResult with all anti-miss analysis
        """
        # Step 1: Identify not-evaluated nodes
        not_evaluated = self._identify_unevaluated(
            finding_nodes, evaluation_history
        )

        # Step 2: Rank miss risks
        miss_risks = self._rank_miss_risks(
            not_evaluated, graph_result, evaluation_history
        )

        # Step 3: Calculate completeness
        completeness = self._calculate_completeness(
            finding_nodes, evaluation_history, graph_result
        )

        # Step 4: Safety audit
        safety_recommendations = self._generate_safety_audit(
            not_evaluated, miss_risks, evaluation_history
        )

        # Step 5: Russian summary
        russian_summary = self._generate_russian_summary(
            not_evaluated, miss_risks, completeness
        )

        # Step 6: Build attention map
        attention_map = self._build_attention_map(
            finding_nodes, evaluation_history, miss_risks
        )

        return AntiMissResult(
            not_evaluated=not_evaluated,
            miss_risks=miss_risks,
            completeness=completeness,
            safety_recommendations=safety_recommendations,
            russian_summary=russian_summary,
            attention_map=attention_map,
            graph_result=graph_result,
        )

    def _identify_unevaluated(
        self,
        finding_nodes: Set[str],
        evaluation_history: Dict[str, NodeEvaluationHistory],
    ) -> List[str]:
        """Identify findings not yet evaluated.

        UNKNOWN ≠ NEGATIVE

        Returns list of nodes that are UNKNOWN (never discussed).
        """
        all_important_nodes = (
            self.FIBROSIS_FINDINGS
            | self.INFECTION_FINDINGS
            | self.MALIGNANCY_FINDINGS
            | self.PLEURAL_FINDINGS
            | self.MEDIASTINAL_FINDINGS
            | self.AIRWAY_FINDINGS
        )

        unevaluated = []
        for node in all_important_nodes:
            history = evaluation_history.get(node)

            # If no history, it's unknown
            if history is None:
                unevaluated.append(node)
            # If history exists but status is UNKNOWN
            elif history.is_unknown():
                unevaluated.append(node)

        return unevaluated

    def _rank_miss_risks(
        self,
        not_evaluated: List[str],
        graph_result: Dict,
        evaluation_history: Dict[str, NodeEvaluationHistory],
    ) -> List[MissRisk]:
        """Rank missing evidence by diagnostic risk.

        High-risk = high diagnostic impact AND not evaluated.
        """
        evidence_gaps = graph_result.get("evidence_gaps", {})
        active_diagnoses = graph_result.get("active_diagnoses", {})

        risks = []

        for node in not_evaluated:
            # Get diagnostic impact from graph
            diagnostic_impact = evidence_gaps.get(node, 0.0)

            # Calculate miss probability based on pathway relevance
            miss_prob = self._calculate_miss_probability(
                node, active_diagnoses
            )

            # Determine affected diagnoses
            affected = self._affected_diagnoses_for_finding(node)

            # Determine pathway
            pathway = self._finding_to_pathway(node)

            # Clinical reason
            reason = self._clinical_reason_for_finding(node)

            if diagnostic_impact > 0.0 or miss_prob > 0.3:
                risks.append(
                    MissRisk(
                        finding_node=node,
                        miss_probability=miss_prob,
                        diagnostic_impact=diagnostic_impact,
                        affected_diagnoses=affected,
                        clinical_reason=reason,
                        affected_pathway=pathway,
                    )
                )

        # Sort by combined risk (impact * miss_probability)
        risks.sort(
            key=lambda r: (r.diagnostic_impact * r.miss_probability),
            reverse=True,
        )

        return risks

    def _calculate_miss_probability(
        self, finding_node: str, active_diagnoses: Dict
    ) -> float:
        """Calculate probability that missing this finding is risky."""
        # High-risk findings have high miss probability
        high_risk = {
            "honeycombing": 0.9,        # Very specific for UIP
            "cavitation": 0.85,         # Very specific for TB
            "pleural_effusion": 0.75,   # Changes diagnosis
            "lymphadenopathy": 0.80,    # Changes diagnosis
            "mediastinal_widening": 0.70,
            "traction_bronchiectasis": 0.85,  # Key for fibrosis
        }

        return high_risk.get(finding_node, 0.5)

    def _affected_diagnoses_for_finding(self, finding_node: str) -> List[str]:
        """Return diagnoses most affected by this finding."""
        mapping = {
            "honeycombing": ["UIP", "NSIP", "asbestosis"],
            "cavitation": ["TB", "fungal_infection", "malignancy"],
            "pleural_effusion": [
                "heart_failure",
                "infection",
                "malignancy",
            ],
            "lymphadenopathy": [
                "TB",
                "sarcoidosis",
                "lymphoma",
                "malignancy",
            ],
            "tree_in_bud": ["TB", "HP", "bronchiectasis"],
            "traction_bronchiectasis": ["UIP", "NSIP", "organizing_pneumonia"],
        }

        return mapping.get(finding_node, [])

    def _finding_to_pathway(self, finding_node: str) -> DiagnosticPathway:
        """Map finding to primary diagnostic pathway."""
        if finding_node in self.FIBROSIS_FINDINGS:
            return DiagnosticPathway.FIBROSIS
        elif finding_node in self.INFECTION_FINDINGS:
            return DiagnosticPathway.INFECTION
        elif finding_node in self.MALIGNANCY_FINDINGS:
            return DiagnosticPathway.MALIGNANCY
        elif finding_node in self.PLEURAL_FINDINGS:
            return DiagnosticPathway.VASCULAR
        elif finding_node in self.MEDIASTINAL_FINDINGS:
            return DiagnosticPathway.MALIGNANCY
        elif finding_node in self.AIRWAY_FINDINGS:
            return DiagnosticPathway.AIRWAY
        else:
            return DiagnosticPathway.GENERAL

    def _clinical_reason_for_finding(self, finding_node: str) -> str:
        """Explain why this finding matters."""
        reasons = {
            "honeycombing": "Strong discriminator between UIP and NSIP; specific for advanced fibrosis",
            "cavitation": "May redirect toward TB; very specific for infection",
            "pleural_effusion": "May redirect toward infection, heart failure, or malignancy",
            "lymphadenopathy": "May activate sarcoidosis, lymphoma, TB pathways",
            "traction_bronchiectasis": "Key evidence for fibrotic disease",
            "tree_in_bud": "Suggests infection or small airway disease",
            "mediastinal_widening": "May indicate lymphadenopathy or malignancy",
        }

        return reasons.get(
            finding_node,
            "May affect diagnostic interpretation",
        )

    def _calculate_completeness(
        self,
        finding_nodes: Set[str],
        evaluation_history: Dict[str, NodeEvaluationHistory],
        graph_result: Dict,
    ) -> CompletenessScore:
        """Calculate study completeness by pathway.

        Based on graph coverage, not arbitrary percentages.
        """
        # Calculate pathway completeness
        fibrosis_complete = self._pathway_completeness(
            self.FIBROSIS_FINDINGS, evaluation_history
        )
        infection_complete = self._pathway_completeness(
            self.INFECTION_FINDINGS, evaluation_history
        )
        malignancy_complete = self._pathway_completeness(
            self.MALIGNANCY_FINDINGS, evaluation_history
        )
        pleura_complete = self._pathway_completeness(
            self.PLEURAL_FINDINGS, evaluation_history
        )
        mediastinal_complete = self._pathway_completeness(
            self.MEDIASTINAL_FINDINGS, evaluation_history
        )
        airway_complete = self._pathway_completeness(
            self.AIRWAY_FINDINGS, evaluation_history
        )

        # Lung parenchyma is union of fibrosis + infection + general
        lung_parenchyma = max(fibrosis_complete, infection_complete) * 0.8

        # Vascular (PE) - lower priority unless relevant
        vascular_complete = 30.0

        # Overall: weighted average
        overall = (
            lung_parenchyma * 0.30
            + fibrosis_complete * 0.20
            + infection_complete * 0.15
            + malignancy_complete * 0.10
            + pleura_complete * 0.10
            + mediastinal_complete * 0.10
            + airway_complete * 0.05
        )

        return CompletenessScore(
            overall_completeness=overall,
            lung_parenchyma=lung_parenchyma,
            fibrotic_pathway=fibrosis_complete,
            infection_pathway=infection_complete,
            malignancy_pathway=malignancy_complete,
            pleura=pleura_complete,
            mediastinum=mediastinal_complete,
            airway_evaluation=airway_complete,
            vascular_evaluation=vascular_complete,
        )

    def _pathway_completeness(
        self,
        pathway_nodes: Set[str],
        evaluation_history: Dict[str, NodeEvaluationHistory],
    ) -> float:
        """Calculate completeness percentage for a pathway."""
        if not pathway_nodes:
            return 100.0

        reviewed_count = 0
        for node in pathway_nodes:
            history = evaluation_history.get(node)
            if history and history.is_reviewed():
                reviewed_count += 1

        return (reviewed_count / len(pathway_nodes)) * 100.0

    def _generate_safety_audit(
        self,
        not_evaluated: List[str],
        miss_risks: List[MissRisk],
        evaluation_history: Dict[str, NodeEvaluationHistory],
    ) -> List[SafetyAuditItem]:
        """Generate safety audit recommendations."""
        recommendations = []

        # Get top miss risks
        for risk in miss_risks[:5]:  # Top 5
            clinical_names = {
                "honeycombing": "сотовое легкое",
                "cavitation": "кавитация",
                "pleural_effusion": "плевральный выпот",
                "lymphadenopathy": "лимфаденопатия",
                "traction_bronchiectasis": "тракционные бронхоэктазы",
                "tree_in_bud": "дерево в почке",
            }

            name = clinical_names.get(
                risk.finding_node, risk.finding_node
            )

            impact_map = {
                0.9: "Very High",
                0.8: "Very High",
                0.7: "High",
                0.6: "High",
                0.5: "Medium",
            }

            # Determine impact
            combined_risk = risk.diagnostic_impact * risk.miss_probability
            impact = "High" if combined_risk > 0.5 else "Medium"

            recommendations.append(
                SafetyAuditItem(
                    finding_name=name,
                    finding_node=risk.finding_node,
                    reason=risk.clinical_reason,
                    affected_pathway=risk.affected_pathway,
                    clinical_impact=impact,
                )
            )

        return recommendations

    def _generate_russian_summary(
        self,
        not_evaluated: List[str],
        miss_risks: List[MissRisk],
        completeness: CompletenessScore,
    ) -> str:
        """Generate Russian clinical summary."""
        if not not_evaluated:
            return "Все ключевые признаки оценены. Исследование завершено полностью."

        clinical_names = {
            "honeycombing": "сотовое легкое",
            "cavitation": "кавитация",
            "pleural_effusion": "плевральный выпот",
            "lymphadenopathy": "лимфаденопатия",
            "mediastinal_widening": "расширение средостения",
            "traction_bronchiectasis": "тракционные бронхоэктазы",
            "tree_in_bud": "дерево в почке",
            "architectural_distortion": "архитектоника легочной ткани",
            "volume_loss": "объемные потери",
        }

        # Build recommendation list
        recommendations = []
        for risk in miss_risks[:4]:  # Top 4
            name = clinical_names.get(
                risk.finding_node, risk.finding_node
            )
            recommendations.append(f"• {name}")

        rec_text = ";\n".join(recommendations) + "."

        return (
            f"Перед завершением исследования рекомендуется дополнительно оценить:\n\n"
            f"{rec_text}\n\n"
            f"Эти признаки обладают высоким влиянием на текущие диагностические направления "
            f"и могут существенно изменить интерпретацию исследования.\n\n"
            f"Полнота исследования: {completeness.overall_completeness:.0f}%"
        )

    def _build_attention_map(
        self,
        finding_nodes: Set[str],
        evaluation_history: Dict[str, NodeEvaluationHistory],
        miss_risks: List[MissRisk],
    ) -> AttentionMapData:
        """Build attention map data for future UI."""
        reviewed = set()
        unknown = set()
        negative = set()

        for node, history in evaluation_history.items():
            if history.is_reviewed() and not history.is_negative():
                reviewed.add(node)
            elif history.is_negative():
                negative.add(node)
            elif history.is_unknown():
                unknown.add(node)

        # High-risk unknown nodes
        high_risk_unknown = {r.finding_node for r in miss_risks[:5]}

        # Critical unknown (> 70% impact)
        critical_unknown = {
            r.finding_node
            for r in miss_risks
            if r.diagnostic_impact > 0.7
        }

        return AttentionMapData(
            reviewed_nodes=reviewed,
            unknown_nodes=unknown,
            negative_nodes=negative,
            high_risk_unknown=high_risk_unknown,
            critical_unknown=critical_unknown,
            miss_risk_ranking=miss_risks,
        )

    def validate_result(
        self, result: AntiMissResult
    ) -> Tuple[bool, str]:
        """Validate anti-miss result integrity.

        Args:
            result: AntiMissResult to validate

        Returns:
            Tuple of (is_valid, reason_if_invalid)
        """
        # Verify UNKNOWN and NEGATIVE are distinct
        attention = result.attention_map
        if attention.unknown_nodes & attention.negative_nodes:
            return (
                False,
                "UNKNOWN and NEGATIVE nodes overlap (violation of UNKNOWN ≠ NEGATIVE)",
            )

        # Verify completeness is 0-100
        if not (0 <= result.completeness.overall_completeness <= 100):
            return False, "Completeness out of range [0, 100]"

        # Verify Russian summary is non-empty
        if not result.russian_summary:
            return False, "Russian summary is empty"

        return True, ""
