# Архитектурный аудит: Интеграция когнитивного слоя

**Дата:** 2026-07-10  
**Статус:** Планирование  
**Версия:** 1.0

---

## 1. Обзор текущей архитектуры

### 1.1. Два параллельных движка

Текущая система содержит **два независимых когнитивных движка**:

#### A) Classic Cognitive Core (`src/core/cognitive_core/`)

**Цель:** Классическая диагностическая система на основе правил и логики.

**Модули:**
- `hypothesis_engine.py` — формирование гипотез на основе признаков
- `question_selection_engine.py` — выбор уточняющих вопросов
- `propagation_engine.py` — распространение активации по графу
- `activation_mapper.py` — маппирование входных данных на узлы
- `node_activator.py` — активация отдельных узлов

**Архитектура:**
```
Входные данные
    ↓
Parser (распознавание признаков)
    ↓
ActivationMapper (маппирование на узлы)
    ↓
NodeActivator (активация узлов)
    ↓
PropagationEngine (распространение)
    ↓
HypothesisEngine (формирование гипотез)
    ↓
QuestionSelectionEngine (выбор вопросов)
    ↓
Выходные рекомендации
```

**Состояние:** Production-ready, используется для Classic Mode

**Ограничения:**
- Жесткие правила
- Нет динамической активации (узел либо активен, либо нет)
- Нет контекстного модулирования весов
- Нет механизма обнаружения противоречий
- Нет контроля внимания

#### B) Graph Activation Engine (`src/core/graph_activation/`)

**Цель:** Новый граф-ориентированный движок с численными весами.

**Модули:**
- `graph_state.py` — состояние графа (49 узлов, 82 edge)
- `universal_graph_engine.py` — основной цикл: inject_finding → run_to_convergence
- `activation_propagator.py` — распространение активации через edge
- `graph_reasoning_reader.py` — извлечение diagnoses и unanswered_discriminators
- `diagnosis_competition.py` — мягкая конкуренция диагнозов
- `discriminator_activation.py` — логика вопросов
- `answer_feedback.py` — обработка ответов врача
- `graph_normalizer.py` — нормализация спектрального радиуса

**Архитектура:**
```
Входные findings (consolidation, ground_glass)
    ↓
GraphState (инициализация 49 узлов)
    ↓
inject_finding("consolidation", True)
    ↓
UniversalGraphTickEngine (итеративный расчет)
    ├─ Шаг 1: Активировать узел
    ├─ Шаг 2-N: Распространить через edge (convergence)
    └─ Шаг N+1: Собрать результаты
    ↓
GraphReasoningReader (читатель состояния)
    ├─ diagnoses[] с activation
    └─ unanswered_discriminators[] с current_activation
    ↓
Выходные гипотезы + следующий вопрос
```

**Состояние:** Production-ready (TASK 48A/48B validated), используется для Graph Alpha Mode

**Преимущества:**
- ✅ Численные веса (0-1)
- ✅ Динамическая активация
- ✅ Распространение активации
- ✅ Convergence logic
- ✅ Closed-loop feedback (hypothesis → question → answer → diagnosis change)

**Ограничения:**
- ❌ Нет явных CONTEXT-узлов (контекст только в исходных edges)
- ❌ Нет механизма обнаружения противоречий
- ❌ Нет управления вниманием (нет ATTENTION-узлов)
- ❌ Нет NOVELTY-узлов
- ❌ Нет CHECK-узлов на основе недостающих данных
- ❌ Нет явных типов связей (все SUPPORTS/INHIBITS, нет REQUIRES/CONTRADICTS)
- ❌ Нет механизма обязательных признаков (requiredEvidence)

---

## 2. Текущий граф знаний

### 2.1. Структура узлов

**Обнаруженные типы узлов:**
- `finding` — консолидация, матовое стекло (2 узла)
- `diagnosis` — диагнозы (8 узлов)
- `discriminator` — вопросы (13 узлов)
- `evidence` — evidence_present, evidence_absent (26 узлов)

**ОТСУТСТВУЮТ:**
- `CONTEXT` (неконтрастная КТ, артериальная фаза и т.д.)
- `FEATURE` (низкоуровневые признаки)
- `CHECK` (уточняющие проверки)
- `CONTRADICTION` (логические конфликты)
- `INHIBITOR` (явные торможащие узлы)
- `ATTENTION` (управление вниманием)
- `NOVELTY` (обнаружение нетипичных случаев)
- `META` (метакогнитивные узлы)

### 2.2. Типы связей

**Текущие:**
- `SUPPORTS` — положительная связь
- `INHIBITS` — отрицательная связь
- Связь задается как: `source → target (weight, polarity)`

**ОТСУТСТВУЮТ:**
- `REQUIRES` — обязательные признаки
- `CONTRADICTS` — логические конфликты
- `TRIGGERS` — пусковые события
- `PART_OF` — иерархические связи
- `CAUSES` — причинно-следственные
- `ASSOCIATED_WITH` — ассоциации
- `EXCLUDES` — исключения
- `MODULATES` — контекстное изменение
- `CHECKS` — проверяющие связи
- `CONFIRMS` — подтверждающие связи
- `WEAKENS` — ослабляющие связи

### 2.3. Конфигурация активации

**Текущий движок использует:**
- Синхронные обновления (все узлы обновляются на каждой итерации)
- Глобальную нормализацию спектрального радиуса (ρ = 0.9454)
- Линейное распространение без нелинейных функций активации

**ОТСУТСТВУЕТ:**
- Индивидуальное затухание для каждого узла (decayRate)
- Пороги активации (threshold)
- Контекстные модификаторы (contextModifiers)
- Условия применения связей (edgeConditions)

---

## 3. Текущее состояние данных

### 3.1. Временное состояние узлов

**Хранится в:** `GraphState.activations` (dict node_id → Node object)

```python
class Node:
    activation: float  # [0, 1]
    # ... (другие поля)
```

**Проблема:** Нет истории активации, нет информации о том, ПОЧЕМУ узел активирован.

### 3.2. Отсутствует NodeActivationState

**Нужна структура:**
```python
class NodeActivationState:
    nodeId: str
    activation: float
    confidence: float
    attention: float
    iteration: int
    activatedBy: List[ActivationEvidence]  # история
    inhibitedBy: List[ActivationEvidence]
    contradictions: List[str]
```

---

## 4. Слой долговременной памяти

### 4.1. Где живут знания?

**Файлы:**
- `src/core/graph_activation/minimal_graph.json` — основной граф (49 узлов, 82 edge)
- `src/core/graph_activation/node_questions.json` — текстовки вопросов
- Старые файлы в `ayra/data/patterns/` — шаблоны паттернов

**Структура minimal_graph.json:**
```json
{
  "nodes": {
    "finding_nodes": { ... },
    "diagnosis_nodes": { ... },
    "discriminator_nodes": { ... },
    "evidence_nodes": { ... }
  },
  "edges": [
    { "source", "target", "weight", "polarity", "description" }
  ]
}
```

**Проблемы:**
- Нет типизации связей (явно указаны только polarity)
- Нет метаданных о надежности связи (reliability)
- Нет контекстных модификаторов
- Нет условий применения (edgeConditions)

---

## 5. Интеграционные точки

### 5.1. Где внедрять новый когнитивный слой?

**Вариант A: Замена GraphState** ❌ НЕПРАВИЛЬНО
- Разрушит текущий рабочий код TASK 48A/48B

**Вариант B: Обертка вокруг GraphState** ✅ ПРАВИЛЬНО

```
CognitiveSession
    ↓ (управление жизненным циклом)
UniversalGraphEngine
    ↓ (текущий математический движок)
GraphState
    ↓ (структура активаций)
minimal_graph.json
```

**Варианты слоев:**
```
CognitiveSession (новый)
├─ ActivationHistory (новый)
├─ ContextEngine (новый)
├─ ContradictionEngine (новый)
├─ AttentionEngine (новый)
├─ ConfidenceCalculator (новый)
├─ ExplanationEngine (новый)
└─ UniversalGraphEngine (СУЩЕСТВУЮЩИЙ)
    └─ GraphState (СУЩЕСТВУЮЩИЙ)
```

### 5.2. API точки

**Текущий API (`src/api/graph_engine.py`):**
```python
POST /api/graph/initialize
POST /api/graph/inject-finding
POST /api/graph/answer-question
GET /api/graph/state
GET /api/graph/why/{question_id}
POST /api/graph/reset
```

**Новый когнитивный API:**
```python
POST /api/cognition/request
├─ inputs: InputFact[]
├─ context: ContextFact[]
└─ configuration: CognitiveConfig

← CognitiveResult
├─ status: "STABLE" | "DIFFERENTIAL" | "INSUFFICIENT_DATA" | "CONTRADICTION"
├─ leadingHypotheses: HypothesisResult[]
├─ checks: CheckResult[]
├─ contradictions: ContradictionResult[]
├─ reasoningTrace: ReasoningStep[]
└─ activeSubgraph: ActiveSubgraph
```

---

## 6. Существующие компоненты для переиспользования

### 6.1. Граф структура

✅ `GraphState` + `minimal_graph.json` — ПЕРЕИСПОЛЬЗОВАТЬ КАК-ЕСТЬ

- Адекватная для представления узлов и связей
- Converge logic работает
- Нужно добавить metadata для типов связей

### 6.2. Активация узлов

✅ `ActivationPropagator` — ПЕРЕИСПОЛЬЗОВАТЬ С МИНОРОМ ИЗМЕНЕНИЯМИ

Текущая реализация итеративного распространения может стать основой для:
- SUPPORTS (возбуждение)
- INHIBITS (торможение)

Нужно добавить:
- REQUIRES (обязательные признаки)
- CONTRADICTS (логические конфликты)
- MODULATES (контекстные изменения)

### 6.3. Конкуренция гипотез

✅ `DiagnosisCompetition` — ПЕРЕИСПОЛЬЗОВАТЬ КАК-ЕСТЬ

Мягкое торможение взаимоисключающих гипотез уже реализовано.

### 6.4. Чтение состояния

✅ `GraphReasoningReader` — ПЕРЕИСПОЛЬЗОВАТЬ С РАСШИРЕНИЕМ

Добавить методы для:
- Получения истории активации узла
- Определения active subgraph
- Подсчета confidence
- Обнаружения contradictions

---

## 7. Что нужно создать НОВОГО

### 7.1. Модули (Этап 1)

```
src/core/cognitive_layer/
├─ __init__.py
├─ cognitive_session.py           # NEW: управление сеансом
├─ activation_history.py          # NEW: история активации
├─ context_engine.py              # NEW: контекстные изменения
├─ contradiction_detector.py       # NEW: обнаружение конфликтов
├─ required_evidence_checker.py    # NEW: проверка обязательных признаков
├─ check_generator.py             # NEW: создание проверок
├─ confidence_calculator.py        # NEW: расчет уверенности
├─ explanation_generator.py        # NEW: генерация объяснений
└─ types.py                        # NEW: типы данных
```

### 7.2. Расширение графа

**Нужно расширить `minimal_graph.json`:**

```json
{
  "nodes": {
    "finding_nodes": { ... },
    "diagnosis_nodes": { ... },
    "discriminator_nodes": { ... },
    "evidence_nodes": { ... },
    "context_nodes": { ... },         // NEW
    "check_nodes": { ... },           // NEW
    "contradiction_nodes": { ... },   // NEW
    "inhibitor_nodes": { ... },       // NEW
    "attention_nodes": { ... },       // NEW (optional for now)
    "novelty_nodes": { ... }          // NEW (optional for now)
  },
  "edges": [
    {
      "source": "...",
      "target": "...",
      "type": "SUPPORTS",             // NEW: typed edges
      "weight": 0.8,
      "polarity": "excitatory",
      "reliability": 0.9,             // NEW
      "bidirectional": false,         // NEW
      "conditions": [...],            // NEW (optional)
      "contextModifiers": [...]       // NEW (optional)
    }
  ]
}
```

---

## 8. Архитектурные решения

### 8.1. Слой долговременной памяти (Knowledge Graph)

**Перемещение:** Отделить статичные знания от временного состояния

**ДО:**
```python
GraphState:
    activations: dict  # NODE INFO + CURRENT ACTIVATION
    edges: list
```

**ПОСЛЕ:**
```python
# Долговременная память (неизменная для данного запроса)
KnowledgeGraph:
    nodes: dict[str, KnowledgeNode]
    edges: dict[str, KnowledgeEdge]

# Временное состояние активации (создается заново для каждого запроса)
CognitiveSession:
    caseId: str
    knowledge: KnowledgeGraph (reference)
    activations: dict[str, NodeActivationState]  # НОВОЕ
    history: ActivationHistory                   # НОВОЕ
```

### 8.2. Управление жизненным циклом

**CognitiveSession:**
```python
class CognitiveSession:
    def __init__(self, knowledge: KnowledgeGraph):
        self.knowledge = knowledge
        self.activations = {}  # NodeActivationState для каждого узла
        self.history = []      # История изменений
        self.iteration = 0
    
    def reset(self):
        # Очистить временное состояние
        self.activations.clear()
        self.history.clear()
        self.iteration = 0
    
    def step(self):
        # Один цикл распространения
        self.iteration += 1
    
    def finalize(self):
        # Вернуть результат, очистить сессию
        result = self.get_result()
        self.reset()
        return result
```

### 8.3. Контекст как модулятор

**Контекст НЕ добавляет отдельную активацию**, но ИЗМЕНЯЕТ ВЕСЫ связей.

```python
# ДО (текущий подход)
if context == "non_contrast":
    weight = 0.9  # hyperdensity → hemorrhage
elif context == "contrast":
    weight = 0.3  # hyperdensity → less specific

# ПОСЛЕ (новый подход)
edge.weight = 0.9
context_multiplier = 1.0 if context == "non_contrast" else 0.3
effective_weight = edge.weight * context_multiplier
```

### 8.4. История активации

**ActivationHistory:**
```python
class ActivationEvidence:
    sourceNodeId: Optional[str]
    edgeId: Optional[str]
    contribution: float
    reason: str
    iteration: int

class NodeActivationState:
    nodeId: str
    activation: float
    confidence: float
    iteration: int
    activatedBy: List[ActivationEvidence]
    inhibitedBy: List[ActivationEvidence]
```

---

## 9. Фазы интеграции

### Фаза 0: Подготовка (ТЕКУЩАЯ)

- [x] Архитектурный аудит
- [ ] Разработать типы данных (types.py)
- [ ] Расширить minimal_graph.json

### Фаза 1: Базовая активация

- [ ] CognitiveSession
- [ ] ActivationHistory
- [ ] NodeActivationState
- [ ] Запись истории при распространении

### Фаза 2: Контекст и модуляция

- [ ] ContextEngine
- [ ] ContextModifiers в edges
- [ ] Пересчет effective_weight

### Фаза 3: Противоречия

- [ ] ContradictionDetector
- [ ] CHECK-узлы
- [ ] RequiredEvidenceChecker
- [ ] Запрет уверенного ответа при конфликте

### Фаза 4: Объяснимость

- [ ] ExplanationGenerator
- [ ] Трассировка пути активации
- [ ] Вывод reasoning trace

### Фаза 5: Внимание и новизна (ОПЦИОНАЛЬНО)

- [ ] AttentionEngine
- [ ] NoveltyDetector
- [ ] Ограничение активных ветвей

---

## 10. Риски интеграции

| Риск | Вероятность | Влияние | Смягчение |
|------|-------------|---------|-----------|
| Нарушить TASK 48A/48B | ВЫСОКАЯ | КРИТИЧНОЕ | Работать с копией графа, писать unit-тесты |
| Слишком много new nodes → плохая производительность | СРЕДНЯЯ | ВЫСОКОЕ | Профилировать, кэшировать active subgraph |
| Циклические зависимости в новом коде | СРЕДНЯЯ | СРЕДНЕЕ | Четкая архитектура модулей, dependency injection |
| Несовместимость типов узлов/связей | СРЕДНЯЯ | СРЕДНЕЕ | Расширить minimal_graph.json, версионирование |
| API несовместимость с frontend | НИЗКАЯ | ВЫСОКОЕ | Вводить новый API параллельно старому |
| Обучение (пластичность) — неконтролируемое изменение весов | ВЫСОКАЯ | КРИТИЧНОЕ | Отключить на Фазе 0-4, добавить на Фазе 6 с валидацией |

---

## 11. Что НЕЛЬЗЯ менять

- ❌ `GraphState` — структура должна оставаться compatible
- ❌ `UniversalGraphEngine.run_to_convergence()` — основной расчетный цикл
- ❌ Существующий API `/api/graph/*` — нужен для TASK 48A/48B
- ❌ Веса edges в minimal_graph.json (без новой клинической валидации)
- ❌ Логика Classic Cognitive Core
- ❌ Тесты TASK 48A и TASK 48B

---

## 12. Первая задача (Фаза 1)

**Создать минимальный прототип:**

1. **types.py** — типы данных для нового слоя
2. **cognitive_session.py** — управление жизненным циклом
3. **activation_history.py** — запись истории
4. **Unit-тесты** для базовой активации
5. **Демонстрационный сценарий** с выводом reasoning trace

**Успешно, если:**
- ✅ Граф работает как раньше (TASK 48A compatible)
- ✅ Добавлена история активации
- ✅ Вывести можно trace активации узла
- ✅ Нет циклических зависимостей
- ✅ CognitiveSession правильно управляет lifecycle

---

## Итог

**Текущая система хороша, но неполна.**

Новый когнитивный слой должен:
- ✅ Интегрироваться БЕЗ разрушения TASK 48A/48B
- ✅ Добавить историю и объяснимость
- ✅ Расширить типизацию связей
- ✅ Добавить контекстное модулирование
- ✅ Обнаружить противоречия

Не переписывать с нуля — обернуть существующий граф новым слоем.

