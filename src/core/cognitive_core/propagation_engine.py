# src/core/cognitive_core/propagation_engine.py
"""
Propagation Engine — третий модуль Cognitive Core.

Применяет правила комбинаций узлов для активации pattern nodes.

Входные данные: active_nodes state (результат Node Activator)
Выходные данные: propagated_nodes + propagation_trace

Это ТОЛЬКО распространение активации по простым правилам.
НЕ diagnosis.
НЕ question selection.
НЕ report generation.
"""

from typing import Dict, List, Any, Optional, Set


class PropagationEngine:
    """Распространяет активацию узлов по правилам комбинаций"""

    def __init__(self):
        self.propagation_trace = []

    def propagate(self, active_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Применяет правила для активации pattern nodes.

        Аргументы:
            active_state: Результат Node Activator (с active_nodes)

        Возвращает:
            {
                "finding_id": "...",
                "active_nodes": {...},
                "propagated_nodes": {
                    "pattern_name": {
                        "node_id": "...",
                        "node_type": "pattern",
                        "activation": 0.85,
                        "state": "PROPAGATED",
                        "source_nodes": ["node1", "node2"]
                    }
                },
                "propagation_trace": [...]
            }
        """

        self.propagation_trace = []

        finding_id = active_state.get("finding_id", "unknown")
        source_text = active_state.get("source_text", "")
        active_nodes = active_state.get("active_nodes", {})

        propagated_nodes = {}

        # === ПРАВИЛО 1 ===
        # reticulation + honeycombing → fibrotic_ild_pattern (0.75)
        if self._check_nodes(active_nodes, ["reticulation", "honeycombing"]):
            self.propagation_trace.append({
                "rule": 1,
                "description": "reticulation + honeycombing",
                "triggered": True,
                "pattern": "fibrotic_ild_pattern",
                "activation": 0.75
            })

            if "fibrotic_ild_pattern" not in propagated_nodes:
                propagated_nodes["fibrotic_ild_pattern"] = {
                    "node_id": "fibrotic_ild_pattern",
                    "node_type": "pattern",
                    "activation": 0.75,
                    "state": "PROPAGATED",
                    "source_nodes": ["reticulation", "honeycombing"],
                    "source_rules": [1]
                }

        # === ПРАВИЛО 2 ===
        # reticulation + honeycombing + traction_bronchiectasis → fibrotic_ild_pattern (0.9)
        if self._check_nodes(active_nodes, ["reticulation", "honeycombing", "traction_bronchiectasis"]):
            self.propagation_trace.append({
                "rule": 2,
                "description": "reticulation + honeycombing + traction_bronchiectasis",
                "triggered": True,
                "pattern": "fibrotic_ild_pattern",
                "activation": 0.9
            })

            # Если паттерн уже существует, берем максимальную активацию
            if "fibrotic_ild_pattern" in propagated_nodes:
                if 0.9 > propagated_nodes["fibrotic_ild_pattern"]["activation"]:
                    propagated_nodes["fibrotic_ild_pattern"]["activation"] = 0.9
                    propagated_nodes["fibrotic_ild_pattern"]["source_nodes"] = [
                        "reticulation", "honeycombing", "traction_bronchiectasis"
                    ]
                    propagated_nodes["fibrotic_ild_pattern"]["source_rules"] = [2]
            else:
                propagated_nodes["fibrotic_ild_pattern"] = {
                    "node_id": "fibrotic_ild_pattern",
                    "node_type": "pattern",
                    "activation": 0.9,
                    "state": "PROPAGATED",
                    "source_nodes": ["reticulation", "honeycombing", "traction_bronchiectasis"],
                    "source_rules": [2]
                }

        # === ПРАВИЛО 3 ===
        # fibrotic_ild_pattern + bilateral_lower_lobes + subpleural_distribution → uip_pattern (0.85)
        # Проверяем: есть ли fibrotic_ild_pattern в propagated_nodes?
        if "fibrotic_ild_pattern" in propagated_nodes:
            if self._check_nodes(active_nodes, ["bilateral_lower_lobes", "subpleural_distribution"]):
                self.propagation_trace.append({
                    "rule": 3,
                    "description": "fibrotic_ild_pattern + bilateral_lower_lobes + subpleural_distribution",
                    "triggered": True,
                    "pattern": "uip_pattern",
                    "activation": 0.85
                })

                propagated_nodes["uip_pattern"] = {
                    "node_id": "uip_pattern",
                    "node_type": "pattern",
                    "activation": 0.85,
                    "state": "PROPAGATED",
                    "source_nodes": [
                        "fibrotic_ild_pattern",
                        "bilateral_lower_lobes",
                        "subpleural_distribution"
                    ],
                    "source_rules": [3]
                }

        # === ПРАВИЛО 4 ===
        # ground_glass + reticulation AND NOT honeycombing → nsip_pattern (0.7)
        if (self._check_nodes(active_nodes, ["ground_glass", "reticulation"]) and
            "honeycombing" not in active_nodes):
            self.propagation_trace.append({
                "rule": 4,
                "description": "ground_glass + reticulation AND NOT honeycombing",
                "triggered": True,
                "pattern": "nsip_pattern",
                "activation": 0.7
            })

            propagated_nodes["nsip_pattern"] = {
                "node_id": "nsip_pattern",
                "node_type": "pattern",
                "activation": 0.7,
                "state": "PROPAGATED",
                "source_nodes": ["ground_glass", "reticulation"],
                "source_rules": [4]
            }

        # === ПРАВИЛО 5 ===
        # consolidation + ground_glass OR consolidation + reverse_halo → organizing_pneumonia_pattern (0.75)
        if self._check_nodes(active_nodes, ["consolidation", "ground_glass"]):
            self.propagation_trace.append({
                "rule": 5,
                "description": "consolidation + ground_glass",
                "triggered": True,
                "pattern": "organizing_pneumonia_pattern",
                "activation": 0.75
            })

            propagated_nodes["organizing_pneumonia_pattern"] = {
                "node_id": "organizing_pneumonia_pattern",
                "node_type": "pattern",
                "activation": 0.75,
                "state": "PROPAGATED",
                "source_nodes": ["consolidation", "ground_glass"],
                "source_rules": [5]
            }
        elif self._check_nodes(active_nodes, ["consolidation", "reverse_halo"]):
            self.propagation_trace.append({
                "rule": 5,
                "description": "consolidation + reverse_halo",
                "triggered": True,
                "pattern": "organizing_pneumonia_pattern",
                "activation": 0.75
            })

            propagated_nodes["organizing_pneumonia_pattern"] = {
                "node_id": "organizing_pneumonia_pattern",
                "node_type": "pattern",
                "activation": 0.75,
                "state": "PROPAGATED",
                "source_nodes": ["consolidation", "reverse_halo"],
                "source_rules": [5]
            }

        # === ПРАВИЛО 6 ===
        # mosaic_attenuation + air_trapping OR centrilobular_nodules + air_trapping → hypersensitivity_pneumonitis_pattern (0.75)
        if self._check_nodes(active_nodes, ["mosaic_attenuation", "air_trapping"]):
            self.propagation_trace.append({
                "rule": 6,
                "description": "mosaic_attenuation + air_trapping",
                "triggered": True,
                "pattern": "hypersensitivity_pneumonitis_pattern",
                "activation": 0.75
            })

            propagated_nodes["hypersensitivity_pneumonitis_pattern"] = {
                "node_id": "hypersensitivity_pneumonitis_pattern",
                "node_type": "pattern",
                "activation": 0.75,
                "state": "PROPAGATED",
                "source_nodes": ["mosaic_attenuation", "air_trapping"],
                "source_rules": [6]
            }
        elif self._check_nodes(active_nodes, ["centrilobular_nodules", "air_trapping"]):
            self.propagation_trace.append({
                "rule": 6,
                "description": "centrilobular_nodules + air_trapping",
                "triggered": True,
                "pattern": "hypersensitivity_pneumonitis_pattern",
                "activation": 0.75
            })

            propagated_nodes["hypersensitivity_pneumonitis_pattern"] = {
                "node_id": "hypersensitivity_pneumonitis_pattern",
                "node_type": "pattern",
                "activation": 0.75,
                "state": "PROPAGATED",
                "source_nodes": ["centrilobular_nodules", "air_trapping"],
                "source_rules": [6]
            }

        # === ПРАВИЛО 7 ===
        # consolidation + air_bronchogram → community_acquired_pneumonia_pattern (0.75)
        if self._check_nodes(active_nodes, ["consolidation", "air_bronchogram"]):
            self.propagation_trace.append({
                "rule": 7,
                "description": "consolidation + air_bronchogram",
                "triggered": True,
                "pattern": "community_acquired_pneumonia_pattern",
                "activation": 0.75
            })

            propagated_nodes["community_acquired_pneumonia_pattern"] = {
                "node_id": "community_acquired_pneumonia_pattern",
                "node_type": "pattern",
                "activation": 0.75,
                "state": "PROPAGATED",
                "source_nodes": ["consolidation", "air_bronchogram"],
                "source_rules": [7]
            }

        # === ПРАВИЛО 8 ===
        # ground_glass + bilateral_process → viral_pneumonia_pattern (0.7)
        if self._check_nodes(active_nodes, ["ground_glass", "bilateral_process"]):
            self.propagation_trace.append({
                "rule": 8,
                "description": "ground_glass + bilateral_process",
                "triggered": True,
                "pattern": "viral_pneumonia_pattern",
                "activation": 0.7
            })

            propagated_nodes["viral_pneumonia_pattern"] = {
                "node_id": "viral_pneumonia_pattern",
                "node_type": "pattern",
                "activation": 0.7,
                "state": "PROPAGATED",
                "source_nodes": ["ground_glass", "bilateral_process"],
                "source_rules": [8]
            }

        # === ПРАВИЛО 9 ===
        # tree_in_bud + upper_lobes OR cavitation + upper_lobes → tuberculosis_pattern (0.75)
        if self._check_nodes(active_nodes, ["tree_in_bud", "upper_lobes"]):
            self.propagation_trace.append({
                "rule": 9,
                "description": "tree_in_bud + upper_lobes",
                "triggered": True,
                "pattern": "tuberculosis_pattern",
                "activation": 0.75
            })

            propagated_nodes["tuberculosis_pattern"] = {
                "node_id": "tuberculosis_pattern",
                "node_type": "pattern",
                "activation": 0.75,
                "state": "PROPAGATED",
                "source_nodes": ["tree_in_bud", "upper_lobes"],
                "source_rules": [9]
            }
        elif self._check_nodes(active_nodes, ["cavitation", "upper_lobes"]):
            self.propagation_trace.append({
                "rule": 9,
                "description": "cavitation + upper_lobes",
                "triggered": True,
                "pattern": "tuberculosis_pattern",
                "activation": 0.75
            })

            propagated_nodes["tuberculosis_pattern"] = {
                "node_id": "tuberculosis_pattern",
                "node_type": "pattern",
                "activation": 0.75,
                "state": "PROPAGATED",
                "source_nodes": ["cavitation", "upper_lobes"],
                "source_rules": [9]
            }

        # === ПРАВИЛО 10 ===
        # emphysema → emphysema_pattern (0.8)
        if "emphysema" in active_nodes:
            self.propagation_trace.append({
                "rule": 10,
                "description": "emphysema",
                "triggered": True,
                "pattern": "emphysema_pattern",
                "activation": 0.8
            })

            propagated_nodes["emphysema_pattern"] = {
                "node_id": "emphysema_pattern",
                "node_type": "pattern",
                "activation": 0.8,
                "state": "PROPAGATED",
                "source_nodes": ["emphysema"],
                "source_rules": [10]
            }

        # === ПРАВИЛО 11 ===
        # pulmonary_nodule → pulmonary_nodule_pattern (0.8)
        if "pulmonary_nodule" in active_nodes:
            self.propagation_trace.append({
                "rule": 11,
                "description": "pulmonary_nodule",
                "triggered": True,
                "pattern": "pulmonary_nodule_pattern",
                "activation": 0.8
            })

            propagated_nodes["pulmonary_nodule_pattern"] = {
                "node_id": "pulmonary_nodule_pattern",
                "node_type": "pattern",
                "activation": 0.8,
                "state": "PROPAGATED",
                "source_nodes": ["pulmonary_nodule"],
                "source_rules": [11]
            }

        # === ПРАВИЛО 12 ===
        # pleural_effusion → pleural_pathology_pattern (0.75)
        if "pleural_effusion" in active_nodes:
            self.propagation_trace.append({
                "rule": 12,
                "description": "pleural_effusion",
                "triggered": True,
                "pattern": "pleural_pathology_pattern",
                "activation": 0.75
            })

            propagated_nodes["pleural_pathology_pattern"] = {
                "node_id": "pleural_pathology_pattern",
                "node_type": "pattern",
                "activation": 0.75,
                "state": "PROPAGATED",
                "source_nodes": ["pleural_effusion"],
                "source_rules": [12]
            }

        return {
            "finding_id": finding_id,
            "source_text": source_text,
            "active_nodes": active_nodes,
            "propagated_nodes": propagated_nodes,
            "propagation_count": len(propagated_nodes),
            "propagation_trace": self.propagation_trace,
            "raw_active_state": active_state
        }

    def _check_nodes(self, active_nodes: Dict[str, Any], required_nodes: List[str]) -> bool:
        """
        Проверяет есть ли все требуемые узлы в active_nodes.

        Аргументы:
            active_nodes: Dictionary active_nodes
            required_nodes: List узлов, которые должны быть активны

        Возвращает:
            True если все узлы активны, False иначе
        """
        for node_id in required_nodes:
            if node_id not in active_nodes:
                return False
            node = active_nodes[node_id]
            if node.get("state") != "ACTIVE":
                return False
        return True


def propagate(active_state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Public API для распространения активации.

    Аргументы:
        active_state: Результат Node Activator

    Возвращает:
        State с propagated_nodes и propagation_trace
    """
    engine = PropagationEngine()
    return engine.propagate(active_state)
