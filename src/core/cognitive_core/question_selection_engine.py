# src/core/cognitive_core/question_selection_engine.py
"""
Question Selection Engine — пятый модуль Cognitive Core.

Выбирает один следующий вопрос на основе конкуренции гипотез и
информационной теории, используя graph-scored hypotheses.

Принцип:
  top_hypothesis vs competing_hypothesis → find missing discriminators →
  score by information gain → select highest scoring → formulate question

Входные данные:
  - hypothesis_result (результат Hypothesis Engine с scored diagnosis nodes)
  - propagation_result (результат Propagation Engine)
  - active_state (результат Node Activator)

Выходные данные:
  - next_question (один вопрос или null)

Это ТОЛЬКО выбор вопроса на основе сетевого состояния.
НЕ report generation.
НЕ diagnosis score change.
НЕ parser/API modification.
"""

from typing import Dict, List, Any, Optional, Tuple, Set
import json
import os


# === NODE QUESTIONS: node_id → question text ===
# Расширяется чисто data-driven
NODE_QUESTIONS = {
    # === ILD/Fibrosis ===
    "honeycombing": {"question_id": "q_honeycombing", "text": "Видна ли сотовая перестройка?"},
    "reticulation": {"question_id": "q_reticulation", "text": "Видна ли ретикулярная паттерн?"},
    "traction_bronchiectasis": {"question_id": "q_traction", "text": "Есть ли тракционные бронхоэктазы?"},
    "architectural_distortion": {"question_id": "q_arch_distort", "text": "Есть ли архитектурная деформация?"},
    "subpleural_distribution": {"question_id": "q_subpleural", "text": "Поражение преимущественно субплевральное?"},

    # === CAP/Pneumonia ===
    "consolidation": {"question_id": "q_consolidation", "text": "Есть ли консолидация?"},
    "air_bronchogram": {"question_id": "q_air_broncho", "text": "Видны ли воздушные бронхограммы?"},

    # === TB ===
    "cavitation": {"question_id": "q_cavitation", "text": "Есть ли полости/кавитации?"},
    "upper_lobe_predominance": {"question_id": "q_upper_lobe", "text": "Поражение в верхних долях?"},
    "tree_in_bud": {"question_id": "q_tree_in_bud", "text": "Видна ли картина 'дерево в почках'?"},

    # === HP ===
    "mosaic_attenuation": {"question_id": "q_mosaic", "text": "Есть ли мозаичная вентиляция?"},
    "air_trapping": {"question_id": "q_air_trap", "text": "Есть ли воздушные ловушки?"},
    "centrilobular_nodules": {"question_id": "q_centrilobular", "text": "Видны ли центролобулярные узелки?"},

    # === OP ===
    "reverse_halo": {"question_id": "q_reverse_halo", "text": "Есть ли знак обратного halo?"},
    "peribronchovascular_distribution": {"question_id": "q_perbronchovascular", "text": "Поражение перибронховаскулярное?"},

    # === Viral ===
    "ground_glass": {"question_id": "q_ggo", "text": "Есть ли матовое стекло?"},
    "bilateral_distribution": {"question_id": "q_bilateral", "text": "Поражение двусторонне?"},

    # === Nodules ===
    "pulmonary_nodule": {"question_id": "q_nodule", "text": "Есть ли узел в легком?"},
    "nodule_solitary": {"question_id": "q_nodule_solitary", "text": "Узел одиночный?"},
    "nodule_multiple": {"question_id": "q_nodule_multiple", "text": "Узлы множественные?"},

    # === Emphysema ===
    "emphysema": {"question_id": "q_emphysema", "text": "Есть ли признаки эмфиземы?"},

    # === Sarcoidosis ===
    "mediastinal_lymphadenopathy": {"question_id": "q_med_lymph", "text": "Есть ли медиастинальная лимфаденопатия?"},
    "hilar_lymphadenopathy": {"question_id": "q_hilar_lymph", "text": "Есть ли корневая лимфаденопатия?"},

    # === Cardiogenic ===
    "pleural_effusion": {"question_id": "q_pleural_eff", "text": "Есть ли плевральный выпот?"},
    "bilateral_distribution_symmetric": {"question_id": "q_bilat_symmetric", "text": "Поражение двусторонне и симметрично?"},

    # === Additional discriminators ===
    "bronchial_wall_thickening": {"question_id": "q_bronchial", "text": "Есть ли утолщение стенок бронхов?"},
    "lower_lobe_predominance": {"question_id": "q_lower_lobe", "text": "Преимущественное поражение нижних долей?"},
}


class QuestionSelectionEngine:
    """Выбирает следующий вопрос на основе competing hypotheses и graph signals"""

    def __init__(self, graph_path: Optional[str] = None):
        """Initialize engine and load clinical knowledge graph.

        Args:
            graph_path: Path to clinical_knowledge_graph.json
        """
        self.graph = {}
        self.diagnosis_edges = {}  # diagnosis_id → [incoming edges]

        if graph_path is None:
            # Try multiple possible locations
            possible_paths = [
                os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'knowledge', 'graph', 'clinical_knowledge_graph.json'),
                os.path.join(os.getcwd(), 'knowledge', 'graph', 'clinical_knowledge_graph.json'),
                '/Users/dr.murzalin/Projects/AYRA-RADIOLOGY-CORE/knowledge/graph/clinical_knowledge_graph.json'
            ]

            for path in possible_paths:
                if os.path.exists(path):
                    graph_path = path
                    break

        if graph_path and os.path.exists(graph_path):
            self._load_graph(graph_path)

    def _load_graph(self, path: str) -> None:
        """Load clinical knowledge graph and build reverse index.

        Args:
            path: Path to clinical_knowledge_graph.json
        """
        with open(path, 'r', encoding='utf-8') as f:
            self.graph = json.load(f)

        diagnosis_ids = set(self.graph.get('nodes', {}).get('diagnoses', {}).keys())

        # Build reverse index: diagnosis_id → [incoming edges]
        for diagnosis_id in diagnosis_ids:
            self.diagnosis_edges[diagnosis_id] = []

        for edge in self.graph.get('edges', []):
            to_node = edge.get('to')
            if to_node in diagnosis_ids:
                self.diagnosis_edges[to_node].append(edge)

    def select_next_question(
        self,
        hypothesis_result: Dict[str, Any],
        propagation_result: Dict[str, Any],
        active_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Выбирает один следующий вопрос на основе конкуренции гипотез.

        Алгоритм:
        1. Если нет гипотез → next_question = None
        2. Найти top hypothesis и competing hypothesis
        3. Если нет конкуренции → next_question = None
        4. Найти missing discriminating nodes между ними
        5. Оценить информационный выигрыш для каждого
        6. Выбрать с максимальным выигрышем
        7. Сформулировать вопрос из NODE_QUESTIONS

        Аргументы:
            hypothesis_result: Результат Hypothesis Engine (с hypotheses list)
            propagation_result: Результат Propagation Engine
            active_state: Результат Node Activator

        Возвращает:
            {
                "finding_id": "...",
                "next_question": {...} или None,
                "reason": "...",
                ...
            }
        """

        finding_id = hypothesis_result.get("finding_id", "unknown")
        hypotheses = hypothesis_result.get("hypotheses", [])
        active_nodes = active_state.get("active_nodes", {})
        propagated_nodes = propagation_result.get("propagated_nodes", {})

        # Известные узлы (активные или распространённые)
        all_active = {**active_nodes, **propagated_nodes}
        known_nodes = set(all_active.keys())

        # === STEP 1: Если нет гипотез, нечего спрашивать ===
        if not hypotheses:
            return {
                "finding_id": finding_id,
                "next_question": None,
                "reason": "No hypotheses generated",
                "hypothesis_count": 0
            }

        # === STEP 2: Выбрать top и competing hypotheses ===
        top_hyp = hypotheses[0]
        competing_hyp = hypotheses[1] if len(hypotheses) > 1 else None

        # === STEP 3: Если нет конкуренции, завершено ===
        if not competing_hyp:
            return {
                "finding_id": finding_id,
                "next_question": None,
                "reason": f"No competing hypothesis for {top_hyp['diagnosis_id']}",
                "top_diagnosis": top_hyp["diagnosis_id"],
                "top_score": top_hyp["score"]
            }

        # === STEP 4: Найти discriminating nodes ===
        missing_discriminators = self._find_discriminating_nodes(
            top_hyp,
            competing_hyp,
            known_nodes
        )

        if not missing_discriminators:
            return {
                "finding_id": finding_id,
                "next_question": None,
                "reason": "All discriminating nodes already known",
                "top_diagnosis": top_hyp["diagnosis_id"],
                "competing_diagnosis": competing_hyp["diagnosis_id"]
            }

        # === STEP 5: Оценить информационный выигрыш для каждого missing node ===
        node_scores: List[Tuple[str, float]] = []

        for node_id in missing_discriminators:
            info_gain = self._calculate_information_gain(
                node_id,
                top_hyp,
                competing_hyp,
                all_active
            )
            node_scores.append((node_id, info_gain))

        # === STEP 6: Отсортировать по gain (по убыванию) ===
        node_scores.sort(key=lambda x: x[1], reverse=True)

        # === STEP 7: Выбрать node с максимальным информационным выигрышем ===
        if not node_scores:
            return {
                "finding_id": finding_id,
                "next_question": None,
                "reason": "No scorable discriminators",
                "top_diagnosis": top_hyp["diagnosis_id"]
            }

        selected_node_id, info_gain = node_scores[0]

        # === STEP 8: Если node не в NODE_QUESTIONS → пропустить ===
        if selected_node_id not in NODE_QUESTIONS:
            return {
                "finding_id": finding_id,
                "next_question": None,
                "reason": f"Node {selected_node_id} not in question database",
                "top_diagnosis": top_hyp["diagnosis_id"]
            }

        # === STEP 9: Сформулировать вопрос ===
        question_template = NODE_QUESTIONS[selected_node_id]

        next_question = {
            "question_id": question_template.get("question_id", "unknown"),
            "text": question_template.get("text", ""),
            "target_node": selected_node_id,
            "reason": f"Discriminates {top_hyp['diagnosis_id']} ({top_hyp['score']:.2f}) vs {competing_hyp['diagnosis_id']} ({competing_hyp['score']:.2f})",
            "information_gain": info_gain,
            "top_diagnosis": top_hyp["diagnosis_id"],
            "competing_diagnosis": competing_hyp["diagnosis_id"]
        }

        return {
            "finding_id": finding_id,
            "next_question": next_question,
            "reason": "Question selected",
            "top_diagnosis": top_hyp["diagnosis_id"],
            "competing_diagnosis": competing_hyp["diagnosis_id"],
            "information_gain": info_gain,
            "candidate_nodes": [(n, s) for n, s in node_scores[:3]],
            "active_node_count": len(active_nodes),
            "propagated_node_count": len(propagated_nodes)
        }

    def _find_discriminating_nodes(
        self,
        top_hyp: Dict[str, Any],
        competing_hyp: Dict[str, Any],
        known_nodes: Set[str]
    ) -> Set[str]:
        """Find missing discriminating nodes between top and competing hypotheses.

        Uses graph structure to find ALL potential discriminating nodes,
        not just currently-active supporting_nodes.

        A node discriminates if it:
        - Supports top but not competing
        - Opposes competing but not top
        - Supports competing but not top (discriminates in favor of competitor)
        - Opposes top but not competing (discriminates against top)

        Args:
            top_hyp: Top-ranked hypothesis from Hypothesis Engine
            competing_hyp: Second-ranked hypothesis
            known_nodes: Set of already-active nodes

        Returns:
            Set of node IDs that could discriminate between hypotheses
        """

        top_id = top_hyp.get("diagnosis_id", "")
        comp_id = competing_hyp.get("diagnosis_id", "")

        if not top_id or not comp_id:
            return set()

        # Get all edges to both diagnoses from graph
        top_edges = self.diagnosis_edges.get(top_id, [])
        comp_edges = self.diagnosis_edges.get(comp_id, [])

        # Extract node IDs from edges
        top_support_nodes = set()
        top_oppose_nodes = set()
        comp_support_nodes = set()
        comp_oppose_nodes = set()

        for edge in top_edges:
            from_node = edge.get('from')
            relation = edge.get('relation', 'supports')
            if relation == 'supports':
                top_support_nodes.add(from_node)
            elif relation == 'safety':
                top_oppose_nodes.add(from_node)

        for edge in comp_edges:
            from_node = edge.get('from')
            relation = edge.get('relation', 'supports')
            if relation == 'supports':
                comp_support_nodes.add(from_node)
            elif relation == 'safety':
                comp_oppose_nodes.add(from_node)

        # Nodes that discriminate in favor of top
        # (support top but don't support competitor)
        discriminate_for_top = (top_support_nodes - comp_support_nodes) - known_nodes

        # Nodes that discriminate against competitor
        # (oppose competitor but don't oppose top)
        discriminate_against_comp = (comp_oppose_nodes - top_oppose_nodes) - known_nodes

        # Nodes that discriminate in favor of competitor
        # (support competitor but don't support top) — still discriminative!
        discriminate_for_comp = (comp_support_nodes - top_support_nodes) - known_nodes

        # Nodes that discriminate against top
        # (oppose top but don't oppose competitor) — still discriminative!
        discriminate_against_top = (top_oppose_nodes - comp_oppose_nodes) - known_nodes

        # Union of all discriminating sets
        # All of these are useful for distinguishing between hypotheses
        discriminating = discriminate_for_top | discriminate_against_comp | discriminate_for_comp | discriminate_against_top

        return discriminating

    def _calculate_information_gain(
        self,
        node_id: str,
        top_hyp: Dict[str, Any],
        competing_hyp: Dict[str, Any],
        all_active: Dict[str, Any]
    ) -> float:
        """Calculate information gain for a discriminating node.

        Uses graph edges (self.diagnosis_edges) to determine effect,
        not active supporting_nodes. This ensures discriminators that
        haven't been asked yet are properly scored.

        Args:
            node_id: The node to evaluate
            top_hyp: Top-ranked hypothesis
            competing_hyp: Competing hypothesis
            all_active: All currently active/propagated nodes (for reference only)

        Returns:
            Information gain score based on graph edge weights (higher = better discriminator)
        """

        # Base scores
        top_id = top_hyp.get("diagnosis_id", "")
        comp_id = competing_hyp.get("diagnosis_id", "")
        top_score = top_hyp.get("score", 0.0)
        comp_score = competing_hyp.get("score", 0.0)
        current_gap = top_score - comp_score

        if current_gap <= 0:
            return 0.0  # Top isn't leading, node won't help

        # Get edges to both diagnoses from graph (not from active_nodes)
        top_edges = self.diagnosis_edges.get(top_id, [])
        comp_edges = self.diagnosis_edges.get(comp_id, [])

        # Calculate effect on top diagnosis using graph edge weights
        top_effect = 0.0
        for edge in top_edges:
            if edge.get('from') == node_id:
                relation = edge.get('relation', 'supports')
                weight = edge.get('weight', 0.5)
                if relation == 'supports':
                    top_effect = weight  # Positive support from graph
                elif relation == 'safety':
                    top_effect = -weight  # Safety edge opposes diagnosis
                break

        # Calculate effect on competing diagnosis using graph edge weights
        comp_effect = 0.0
        for edge in comp_edges:
            if edge.get('from') == node_id:
                relation = edge.get('relation', 'supports')
                weight = edge.get('weight', 0.5)
                if relation == 'supports':
                    comp_effect = weight  # Positive support for competitor
                elif relation == 'safety':
                    comp_effect = -weight  # Safety edge opposes competitor
                break

        # Total discriminative power
        # Uses absolute value because we care about magnitude of differentiation
        gap_change = top_effect - comp_effect

        # Scale by current gap (wider gap = less urgent to discriminate)
        if current_gap > 1.0:
            return abs(gap_change) * 0.5
        else:
            return abs(gap_change) * 1.0


_engine_instance = None

def select_next_question(
    hypothesis_result: Dict[str, Any],
    propagation_result: Dict[str, Any],
    active_state: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Public API для выбора следующего вопроса.

    Аргументы:
        hypothesis_result: Результат Hypothesis Engine
        propagation_result: Результат Propagation Engine
        active_state: Результат Node Activator

    Возвращает:
        next_question с обоснованием
    """
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = QuestionSelectionEngine()
    return _engine_instance.select_next_question(hypothesis_result, propagation_result, active_state)
