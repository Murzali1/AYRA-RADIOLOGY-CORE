# src/core/cognitive_core/node_activator.py
"""
Node Activator — второй модуль Cognitive Core.

Превращает активированные узлы из Activation Mapper в состояние ACTIVE ядра.

Входные данные: результат Activation Mapper (mapped_activation)
Выходные данные: active_nodes state + activation order

Это ТОЛЬКО управление состоянием узлов.
НЕ propagation.
НЕ diagnosis.
НЕ question selection.
"""

from typing import Dict, List, Any, Optional


class NodeActivator:
    """Управляет состоянием активированных узлов"""

    def __init__(self):
        pass

    def activate_nodes(self, mapped_activation: Dict[str, Any]) -> Dict[str, Any]:
        """
        Преобразует activated_nodes в active_nodes state.

        Аргументы:
            mapped_activation: Результат Activation Mapper (с activated_nodes)

        Возвращает:
            {
                "finding_id": "finding_001",
                "active_nodes": {
                    "reticulation": {
                        "node_id": "reticulation",
                        "node_type": "finding",
                        "activation": 1.0,
                        "state": "ACTIVE",
                        "source_text": "ретикуляция"
                    },
                    ...
                },
                "activation_order": ["reticulation", "honeycombing", ...],
                "node_count": 5,
                "raw_activation": {...}
            }
        """

        finding_id = mapped_activation.get("finding_id", "unknown")
        source_text = mapped_activation.get("source_text", "")
        activated_nodes_list = mapped_activation.get("activated_nodes", [])

        active_nodes = {}
        activation_order = []

        # === АКТИВИРУЕМ КАЖДЫЙ УЗЕЛ ===
        for activated_node in activated_nodes_list:
            node_id = activated_node.get("node_id")
            node_type = activated_node.get("node_type", "unknown")
            activation = activated_node.get("activation", 1.0)
            node_source_text = activated_node.get("source_text", "")

            if not node_id:
                continue

            # Если узел уже активирован, берем максимальную activation
            if node_id in active_nodes:
                existing_activation = active_nodes[node_id]["activation"]
                if activation > existing_activation:
                    active_nodes[node_id]["activation"] = activation
                    active_nodes[node_id]["source_text"] = node_source_text
            else:
                # Новый узел — создаем его state
                active_nodes[node_id] = {
                    "node_id": node_id,
                    "node_type": node_type,
                    "activation": activation,
                    "state": "ACTIVE",  # ← Ключевое значение
                    "source_text": node_source_text
                }
                activation_order.append(node_id)

        return {
            "finding_id": finding_id,
            "source_text": source_text,
            "active_nodes": active_nodes,
            "activation_order": activation_order,
            "node_count": len(active_nodes),
            "raw_activation": mapped_activation
        }


def activate_nodes(mapped_activation: Dict[str, Any]) -> Dict[str, Any]:
    """
    Public API для активации узлов.

    Аргументы:
        mapped_activation: Результат Activation Mapper

    Возвращает:
        State активированных узлов с node_id, activation, state
    """
    activator = NodeActivator()
    return activator.activate_nodes(mapped_activation)
