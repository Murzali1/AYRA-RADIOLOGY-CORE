# ФАЗА 1: Базовая активация с историей

**Статус:** Планирование  
**Дата старта:** 2026-07-10  
**Ожидаемая дата завершения:** ~1 неделя  
**Приоритет:** HIGH (基础 для остальных фаз)

---

## 1. Обзор

Фаза 1 создает основу для нового когнитивного слоя:

1. **Типы данных** — определить структуры KnowledgeNode, NodeActivationState
2. **CognitiveSession** — управление жизненным циклом
3. **ActivationHistory** — запись того, ПОЧЕМУ узел активирован
4. **Интеграция** — подключить к существующему GraphState БЕЗ разрушения

**Критерий успеха:** TASK 48A/48B продолжают работать + получается трассировка активации.

---

## 2. Файлы для создания

```
src/core/cognitive_layer/
├─ __init__.py
├─ types.py                    # Типы данных (NEW)
├─ cognitive_session.py         # Управление сеансом (NEW)
├─ activation_history.py        # История активации (NEW)
└─ utils.py                     # Вспомогательные функции (NEW)

tests/unit/cognitive_layer/
├─ __init__.py
├─ test_activation_history.py   # Тесты истории (NEW)
├─ test_cognitive_session.py    # Тесты сеанса (NEW)
└─ test_integration.py          # Интеграция с GraphState (NEW)

docs/
└─ PHASE_1_DEMO.md             # Демонстрационный сценарий (NEW)
```

---

## 3. Module 1: types.py

**Назначение:** Типизация данных для когнитивного слоя.

**Содержимое:**

```python
from dataclasses import dataclass, field
from typing import List, Optional, Dict
from enum import Enum

# ===== Enums =====

class NodeType(str, Enum):
    """Типы узлов знаний"""
    INPUT = "INPUT"
    CONTEXT = "CONTEXT"
    FEATURE = "FEATURE"
    FINDING = "FINDING"
    HYPOTHESIS = "HYPOTHESIS"
    DIAGNOSIS = "DIAGNOSIS"
    CHECK = "CHECK"
    CONTRADICTION = "CONTRADICTION"
    INHIBITOR = "INHIBITOR"
    ATTENTION = "ATTENTION"
    NOVELTY = "NOVELTY"
    META = "META"

class EdgeType(str, Enum):
    """Типы связей"""
    SUPPORTS = "SUPPORTS"
    INHIBITS = "INHIBITS"
    REQUIRES = "REQUIRES"
    CONTRADICTS = "CONTRADICTS"
    TRIGGERS = "TRIGGERS"
    PART_OF = "PART_OF"
    CAUSES = "CAUSES"
    ASSOCIATED_WITH = "ASSOCIATED_WITH"
    EXCLUDES = "EXCLUDES"
    MODULATES = "MODULATES"
    CHECKS = "CHECKS"
    CONFIRMS = "CONFIRMS"
    WEAKENS = "WEAKENS"

# ===== Knowledge Graph Structure =====

@dataclass
class KnowledgeNode:
    """Узел долговременной памяти (неизменяемый)"""
    id: str
    type: NodeType
    label: str
    description: Optional[str] = None
    
    # Параметры активации
    base_activation: float = 0.0
    threshold: float = 0.25
    decay_rate: float = 0.85
    
    # Надежность узла
    reliability: float = 0.9
    priority: float = 1.0
    
    # Логические ограничения
    mutually_exclusive_group: Optional[str] = None
    required_evidence: List[str] = field(default_factory=list)
    forbidden_evidence: List[str] = field(default_factory=list)
    
    # Метаданные
    metadata: Dict = field(default_factory=dict)

@dataclass
class ContextModifier:
    """Модификатор контекста для связи"""
    context_node_id: str
    multiplier: float
    condition: Optional[str] = None

@dataclass
class KnowledgeEdge:
    """Связь долговременной памяти (неизменяемая)"""
    id: str
    source_id: str
    target_id: str
    type: EdgeType
    
    # Вес и надежность
    weight: float
    reliability: float = 0.9
    
    # Свойства связи
    bidirectional: bool = False
    polarity: str = "excitatory"  # or "inhibitory"
    
    # Контекстные модификаторы
    context_modifiers: List[ContextModifier] = field(default_factory=list)
    
    # Пластичность (на позже)
    plasticity_enabled: bool = False
    min_weight: float = 0.0
    max_weight: float = 1.0
    
    # Метаданные
    metadata: Dict = field(default_factory=dict)

# ===== Temporary Activation State =====

@dataclass
class ActivationEvidence:
    """Доказательство активации узла"""
    source_node_id: Optional[str] = None
    edge_id: Optional[str] = None
    contribution: float = 0.0
    reason: str = ""
    iteration: int = 0

@dataclass
class NodeActivationState:
    """Временное состояние активации узла (создается для каждого запроса)"""
    node_id: str
    
    # Значения активации
    activation: float = 0.0
    confidence: float = 0.0
    attention: float = 0.0
    
    # Время
    iteration: int = 0
    last_updated: int = 0
    
    # История активации
    activated_by: List[ActivationEvidence] = field(default_factory=list)
    inhibited_by: List[ActivationEvidence] = field(default_factory=list)
    contradictions: List[str] = field(default_factory=list)
    
    # Состояние
    is_above_threshold: bool = False
    
    def add_excitatory_evidence(self, evidence: ActivationEvidence):
        """Добавить возбуждающее доказательство"""
        self.activated_by.append(evidence)
    
    def add_inhibitory_evidence(self, evidence: ActivationEvidence):
        """Добавить тормозящее доказательство"""
        self.inhibited_by.append(evidence)
    
    def get_total_excitation(self) -> float:
        """Общая возбуждающая активация"""
        return sum(e.contribution for e in self.activated_by)
    
    def get_total_inhibition(self) -> float:
        """Общее торможение"""
        return sum(e.contribution for e in self.inhibited_by)

# ===== Session State =====

@dataclass
class CognitiveSessionMetadata:
    """Метаданные сеанса"""
    case_id: str
    timestamp: str
    graph_version: str
    graph_hash: str
    algorithm_version: str = "1.0"

# ===== Result Types =====

class ResultStatus(str, Enum):
    """Статус результата"""
    STABLE_HYPOTHESIS = "STABLE_HYPOTHESIS"
    DIFFERENTIAL = "DIFFERENTIAL"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    CONTRADICTION = "CONTRADICTION"
    NOVEL_CASE = "NOVEL_CASE"

@dataclass
class ReasoningStep:
    """Шаг рассуждения для трассировки"""
    iteration: int
    node_id: str
    activation_before: float
    activation_after: float
    contribution: float
    reason: str
    source_nodes: List[str] = field(default_factory=list)
```

---

## 4. Module 2: activation_history.py

**Назначение:** Запись и анализ истории активации узлов.

**Содержимое:**

```python
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime
from .types import ActivationEvidence, ReasoningStep

class ActivationHistory:
    """История активации для одного сеанса"""
    
    def __init__(self, case_id: str):
        self.case_id = case_id
        self.steps: List[ReasoningStep] = []
        self.node_traces: Dict[str, List[ActivationEvidence]] = {}
        self.start_time = datetime.now()
    
    def record_step(self, step: ReasoningStep):
        """Записать шаг рассуждения"""
        self.steps.append(step)
    
    def record_activation_event(
        self,
        node_id: str,
        evidence: ActivationEvidence
    ):
        """Записать событие активации узла"""
        if node_id not in self.node_traces:
            self.node_traces[node_id] = []
        self.node_traces[node_id].append(evidence)
    
    def get_node_trace(self, node_id: str) -> List[ActivationEvidence]:
        """Получить полную историю активации узла"""
        return self.node_traces.get(node_id, [])
    
    def get_activation_path(self, node_id: str, max_depth: int = 5) -> List[str]:
        """Получить цепочку: какие узлы активировали этот узел"""
        path = [node_id]
        current = node_id
        depth = 0
        
        while depth < max_depth:
            trace = self.get_node_trace(current)
            if not trace:
                break
            
            # Берем последнее (самое сильное) доказательство
            latest = trace[-1]
            if latest.source_node_id:
                path.insert(0, latest.source_node_id)
                current = latest.source_node_id
                depth += 1
            else:
                break
        
        return path
    
    def get_stats(self) -> Dict:
        """Получить статистику активации"""
        return {
            "case_id": self.case_id,
            "total_steps": len(self.steps),
            "active_nodes": len(self.node_traces),
            "duration_seconds": (datetime.now() - self.start_time).total_seconds(),
            "iterations": max((s.iteration for s in self.steps), default=0),
        }
    
    def to_dict(self) -> Dict:
        """Сериализовать историю"""
        return {
            "case_id": self.case_id,
            "start_time": self.start_time.isoformat(),
            "steps": [
                {
                    "iteration": s.iteration,
                    "node_id": s.node_id,
                    "activation_before": s.activation_before,
                    "activation_after": s.activation_after,
                    "contribution": s.contribution,
                    "reason": s.reason,
                    "source_nodes": s.source_nodes,
                }
                for s in self.steps
            ],
            "node_traces": {
                node_id: [
                    {
                        "source_node_id": e.source_node_id,
                        "edge_id": e.edge_id,
                        "contribution": e.contribution,
                        "reason": e.reason,
                        "iteration": e.iteration,
                    }
                    for e in traces
                ]
                for node_id, traces in self.node_traces.items()
            },
            "stats": self.get_stats(),
        }
```

---

## 5. Module 3: cognitive_session.py

**Назначение:** Управление жизненным циклом когнитивного сеанса.

**Содержимое:**

```python
from typing import Dict, Optional
from .types import NodeActivationState, KnowledgeNode, CognitiveSessionMetadata
from .activation_history import ActivationHistory

class CognitiveSession:
    """
    Управляет временным состоянием активации для одного диагностического случая.
    
    Жизненный цикл:
    1. __init__ — создать сеанс
    2. initialize_nodes — инициализировать узлы
    3. step() — выполнить итерацию (в цикле)
    4. finalize() — завершить, вернуть результат
    """
    
    def __init__(
        self,
        case_id: str,
        knowledge_nodes: Dict[str, KnowledgeNode],
        graph_metadata: Optional[Dict] = None
    ):
        self.case_id = case_id
        self.knowledge_nodes = knowledge_nodes
        self.graph_metadata = graph_metadata or {}
        
        # Временное состояние активации
        self.activations: Dict[str, NodeActivationState] = {}
        
        # История
        self.history = ActivationHistory(case_id)
        
        # Счетчик итераций
        self.iteration = 0
        
        # Максимальные параметры
        self.max_iterations = 100
        self.convergence_epsilon = 1e-6
    
    def initialize_node(self, node_id: str):
        """Инициализировать узел"""
        if node_id not in self.knowledge_nodes:
            raise ValueError(f"Node not found: {node_id}")
        
        knowledge = self.knowledge_nodes[node_id]
        self.activations[node_id] = NodeActivationState(
            node_id=node_id,
            activation=knowledge.base_activation,
            confidence=0.0,
            iteration=0
        )
    
    def initialize_nodes(self, node_ids: list):
        """Инициализировать несколько узлов"""
        for node_id in node_ids:
            self.initialize_node(node_id)
    
    def get_activation(self, node_id: str) -> float:
        """Получить текущую активацию узла"""
        if node_id not in self.activations:
            self.initialize_node(node_id)
        return self.activations[node_id].activation
    
    def set_activation(
        self,
        node_id: str,
        value: float,
        reason: str = ""
    ):
        """Установить активацию узла"""
        if node_id not in self.activations:
            self.initialize_node(node_id)
        
        state = self.activations[node_id]
        state.activation = max(0.0, min(1.0, value))
        state.iteration = self.iteration
        state.last_updated = self.iteration
    
    def step(self):
        """Выполнить одну итерацию"""
        self.iteration += 1
        for state in self.activations.values():
            # Обновить пороги
            knowledge = self.knowledge_nodes.get(state.node_id)
            if knowledge:
                state.is_above_threshold = state.activation >= knowledge.threshold
    
    def get_state_snapshot(self, node_id: str) -> Dict:
        """Получить снимок состояния узла"""
        if node_id not in self.activations:
            return {}
        
        state = self.activations[node_id]
        return {
            "node_id": node_id,
            "activation": state.activation,
            "confidence": state.confidence,
            "attention": state.attention,
            "iteration": state.iteration,
            "is_above_threshold": state.is_above_threshold,
            "num_excitations": len(state.activated_by),
            "num_inhibitions": len(state.inhibited_by),
        }
    
    def get_active_nodes(self, threshold: Optional[float] = None) -> list:
        """Получить активные узлы"""
        if threshold is None:
            return [
                node_id for node_id, state in self.activations.items()
                if state.is_above_threshold
            ]
        else:
            return [
                node_id for node_id, state in self.activations.items()
                if state.activation >= threshold
            ]
    
    def reset(self):
        """Очистить сеанс"""
        self.activations.clear()
        self.history = ActivationHistory(self.case_id)
        self.iteration = 0
    
    def finalize(self) -> Dict:
        """Завершить сеанс и вернуть результат"""
        result = {
            "case_id": self.case_id,
            "status": "completed",
            "iterations": self.iteration,
            "active_nodes": self.get_active_nodes(),
            "activations_snapshot": {
                node_id: self.get_state_snapshot(node_id)
                for node_id in self.activations
            },
            "history": self.history.to_dict(),
        }
        
        self.reset()
        return result
```

---

## 6. Tests

**test_activation_history.py:**

```python
import pytest
from src.core.cognitive_layer.types import ActivationEvidence
from src.core.cognitive_layer.activation_history import ActivationHistory

def test_record_and_retrieve_evidence():
    history = ActivationHistory("test_case")
    
    evidence = ActivationEvidence(
        source_node_id="node_a",
        contribution=0.5,
        reason="SUPPORTS",
        iteration=1
    )
    
    history.record_activation_event("node_b", evidence)
    trace = history.get_node_trace("node_b")
    
    assert len(trace) == 1
    assert trace[0].source_node_id == "node_a"

def test_activation_path():
    history = ActivationHistory("test_case")
    
    # Построить цепочку: A → B → C
    history.record_activation_event("node_b", ActivationEvidence(
        source_node_id="node_a",
        contribution=0.5,
        iteration=1
    ))
    
    history.record_activation_event("node_c", ActivationEvidence(
        source_node_id="node_b",
        contribution=0.4,
        iteration=2
    ))
    
    path = history.get_activation_path("node_c")
    assert "node_a" in path
    assert "node_b" in path
    assert "node_c" in path

def test_stats():
    history = ActivationHistory("test_case")
    stats = history.get_stats()
    
    assert stats["case_id"] == "test_case"
    assert stats["total_steps"] == 0
    assert stats["active_nodes"] == 0
```

**test_cognitive_session.py:**

```python
import pytest
from src.core.cognitive_layer.types import NodeType, KnowledgeNode
from src.core.cognitive_layer.cognitive_session import CognitiveSession

def test_initialize_node():
    knowledge = {
        "node_a": KnowledgeNode(
            id="node_a",
            type=NodeType.FINDING,
            label="Test Finding",
            base_activation=0.5
        )
    }
    
    session = CognitiveSession("test_case", knowledge)
    session.initialize_node("node_a")
    
    assert session.get_activation("node_a") == 0.5

def test_set_and_get_activation():
    knowledge = {
        "node_a": KnowledgeNode(
            id="node_a",
            type=NodeType.DIAGNOSIS,
            label="Test Diagnosis"
        )
    }
    
    session = CognitiveSession("test_case", knowledge)
    session.initialize_node("node_a")
    session.set_activation("node_a", 0.75)
    
    assert session.get_activation("node_a") == 0.75

def test_active_nodes():
    knowledge = {
        "node_a": KnowledgeNode(
            id="node_a",
            type=NodeType.FINDING,
            threshold=0.25
        ),
        "node_b": KnowledgeNode(
            id="node_b",
            type=NodeType.FINDING,
            threshold=0.25
        )
    }
    
    session = CognitiveSession("test_case", knowledge)
    session.initialize_nodes(["node_a", "node_b"])
    
    session.set_activation("node_a", 0.5)
    session.set_activation("node_b", 0.1)
    session.step()
    
    active = session.get_active_nodes()
    assert "node_a" in active
    assert "node_b" not in active
```

**test_integration.py:**

```python
import pytest
from src.core.cognitive_layer.types import NodeType, KnowledgeNode, KnowledgeEdge, EdgeType
from src.core.cognitive_layer.cognitive_session import CognitiveSession

def test_integration_with_graph_state():
    """
    Проверить что CognitiveSession работает параллельно с GraphState
    без конфликтов.
    """
    # Текущий граф
    from src.core.graph_activation.graph_state import GraphState
    
    graph = GraphState()
    
    # Новый когнитивный слой
    knowledge_nodes = {
        "consolidation": KnowledgeNode(
            id="consolidation",
            type=NodeType.FINDING,
            label="Consolidation"
        )
    }
    
    session = CognitiveSession("test_case", knowledge_nodes)
    session.initialize_nodes(["consolidation"])
    session.set_activation("consolidation", 1.0)
    session.step()
    
    # Оба должны работать независимо
    assert session.get_activation("consolidation") == 1.0
    assert "consolidation" in graph.activations
    
    # Двойная активация не должна конфликтовать
    graph.activations["consolidation"].activation = 1.0
    assert session.get_activation("consolidation") == 1.0
```

---

## 7. Демонстрационный сценарий

**docs/PHASE_1_DEMO.md:**

Пример использования:

```python
from src.core.cognitive_layer.types import NodeType, KnowledgeNode, KnowledgeEdge, EdgeType
from src.core.cognitive_layer.cognitive_session import CognitiveSession

# Создать простой граф знаний
knowledge_nodes = {
    "consolidation": KnowledgeNode(
        id="consolidation",
        type=NodeType.FINDING,
        label="Consolidation",
        base_activation=0.0,
        threshold=0.1
    ),
    "acute_infection": KnowledgeNode(
        id="acute_infection",
        type=NodeType.DIAGNOSIS,
        label="Acute Infection",
        threshold=0.25
    ),
    "pneumonia": KnowledgeNode(
        id="pneumonia",
        type=NodeType.DIAGNOSIS,
        label="Pneumonia",
        threshold=0.25
    )
}

# Создать сеанс
session = CognitiveSession("case_001", knowledge_nodes)
session.initialize_nodes(["consolidation", "acute_infection", "pneumonia"])

# Активировать находку
session.set_activation("consolidation", 1.0, reason="INPUT")
session.step()

# Распространить активацию (симулировать SUPPORTS edge)
session.set_activation("acute_infection", 0.7, reason="SUPPORTS from consolidation")
session.set_activation("pneumonia", 0.5, reason="SUPPORTS from consolidation")
session.step()

# Вывести результат
result = session.finalize()
print("Active nodes:", result["active_nodes"])
print("Iterations:", result["iterations"])
print("History:", result["history"]["stats"])
```

---

## 8. Чек-лист реализации

### Module: types.py
- [ ] Определить NodeType enum
- [ ] Определить EdgeType enum
- [ ] Создать KnowledgeNode dataclass
- [ ] Создать KnowledgeEdge dataclass
- [ ] Создать ActivationEvidence dataclass
- [ ] Создать NodeActivationState dataclass
- [ ] Создать CognitiveSessionMetadata
- [ ] Создать ResultStatus enum
- [ ] Создать ReasoningStep dataclass

### Module: activation_history.py
- [ ] Создать ActivationHistory класс
- [ ] Реализовать record_step()
- [ ] Реализовать record_activation_event()
- [ ] Реализовать get_node_trace()
- [ ] Реализовать get_activation_path()
- [ ] Реализовать get_stats()
- [ ] Реализовать to_dict()

### Module: cognitive_session.py
- [ ] Создать CognitiveSession класс
- [ ] Реализовать __init__()
- [ ] Реализовать initialize_node()
- [ ] Реализовать initialize_nodes()
- [ ] Реализовать get_activation()
- [ ] Реализовать set_activation()
- [ ] Реализовать step()
- [ ] Реализовать get_state_snapshot()
- [ ] Реализовать get_active_nodes()
- [ ] Реализовать reset()
- [ ] Реализовать finalize()

### Tests
- [ ] test_activation_history.py (3+ tests)
- [ ] test_cognitive_session.py (3+ tests)
- [ ] test_integration.py (2+ tests)
- [ ] Все tests проходят
- [ ] 100% coverage для kognitiv_layer/

### Documentation
- [ ] Написать PHASE_1_DEMO.md
- [ ] Добавить docstrings ко всем классам
- [ ] Добавить type hints везде

### Integration
- [ ] Проверить TASK 48A не сломана
- [ ] Проверить TASK 48B не сломана
- [ ] Запустить оба E2E теста

---

## 9. Успешно, если...

✅ Все unit-тесты проходят  
✅ TASK 48A остается без изменений (E2E test)  
✅ TASK 48B остается без изменений (E2E test)  
✅ CognitiveSession работает параллельно с GraphState  
✅ История активации записывается правильно  
✅ Можно вывести reasoning trace для любого узла  
✅ Нет циклических зависимостей в imports  
✅ 100% type hints  
✅ Готово к Фазе 2 (контекст)

---

## 10. Risky Decisions

| Решение | Риск | Смягчение |
|---------|------|-----------|
| Отдельный класс CognitiveSession | Дублирование с GraphState | CognitiveSession обертывает GraphState, не заменяет |
| ActivationEvidence для каждого шага | Память | Ограничить до max_iterations |
| История в памяти | Performance | Потом можно сериализовать в DB |

