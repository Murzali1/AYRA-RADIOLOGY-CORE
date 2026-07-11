# AYRA: Graph Engine Integration Plan
## Встроить новое графовое ядро OGK в существующее приложение AYRA

**Дата:** 2026-07-10  
**Статус:** Planning Phase  
**Принцип:** No Breaking Changes — Alpha Mode параллельно со старым ядром

---

## PART 1: АУДИТ СТРУКТУРЫ

### OGK Project (Источник нового ядра)
```
OGK-CT-Expert-Navigator/
├── src/
│   ├── api/
│   │   ├── main.py (FastAPI)
│   │   └── graph_engine_integration.py (NEW — Graph API endpoints)
│   ├── core/
│   │   ├── graph_activation/ (NEW KERNEL)
│   │   │   ├── __init__.py
│   │   │   ├── universal_graph_engine.py (49 lines formula)
│   │   │   ├── graph_state.py (node activation storage)
│   │   │   ├── graph_normalizer.py (spectral radius < 1)
│   │   │   ├── graph_reasoning_reader.py (pure readout)
│   │   │   ├── activation_propagator.py (signal flow)
│   │   │   ├── discriminator_activation.py (question selection)
│   │   │   ├── answer_feedback.py (evidence injection)
│   │   │   ├── diagnosis_competition.py (ranking)
│   │   │   ├── minimal_graph.json (49 nodes, 82 edges)
│   │   │   └── node_questions.json (discriminator → text mapping)
│   │   ├── clinical_facts_registry.py
│   │   ├── location_context.py
│   │   └── workflow_engine.py
│   ├── data/
│   │   ├── patterns/
│   │   ├── diagnoses/
│   │   └── rules/
│   └── ...
├── frontend/
│   ├── index.html
│   ├── app.js (location-first workflow)
│   ├── graph-results-panel.js (GraphResultsPanel component)
│   ├── styles.css (graph styles)
│   └── ...
└── tests/
    └── e2e/task44_graph_engine_integration.spec.ts
```

### AYRA Project (Целевая интеграция)
```
AYRA-RADIOLOGY-CORE/
├── src/
│   ├── core/
│   │   ├── cognitive_core/ (OLD kernel — сохранить)
│   │   │   ├── activation_mapper.py
│   │   │   ├── hypothesis_engine.py
│   │   │   ├── propagation_engine.py
│   │   │   ├── question_selection_engine.py
│   │   │   └── node_activator.py
│   │   ├── observation_frame.py
│   │   └── speech_map.py
│   ├── api/ (НЕ существует — нужно создать!)
│   │   ├── main.py (NEW FastAPI)
│   │   ├── graph_engine.py (NEW endpoints)
│   │   └── ...
│   └── ... (пока нет)
├── frontend-v2/ (React/Vite)
│   ├── src/
│   │   ├── components/
│   │   │   ├── CognitiveCore.jsx (старое ядро)
│   │   │   ├── MicrophoneButton.jsx (голос)
│   │   │   ├── DialoguePanel.jsx (диалог)
│   │   │   └── ... (19+ компонентов)
│   │   ├── adapters/
│   │   │   └── CoreStateAdapter.ts (connection to old core)
│   │   ├── api/ (фронтенд API клиент)
│   │   └── visual/ (анимация сферы)
│   └── package.json
└── tests/
    └── ... (e2e tests)
```

---

## PART 2: СТРАТЕГИЯ ИНТЕГРАЦИИ

### Архитектура "Alpha Mode" (параллельная работа)

```
SPEECH INPUT (микрофон)
    ↓
SPEECH TRANSCRIPTION (STT)
    ↓
TEXT INPUT
    ↓ (передать в оба ядра одновременно)
┌───────────────────────────────────────┐
│                                       │
├─ OLD KERNEL (cognitive_core)         │ ← Оставить рабочим
│  └─ activation_mapper               │
│     └─ hypothesis_engine            │
│        └─ результат: гипотезы       │
│                                       │
├─ NEW KERNEL (graph_activation)  ← НОВОЕ
│  └─ universal_graph_engine       ← Встроить
│     └─ graph_reasoning_reader    ← Чистый вывод
│        └─ результат: гипотезы    ← Из графа
│                                       │
└───────────────────────────────────────┘
    ↓
UI: Выбор какое ядро использовать
    ├─ Toggle: "Use Classic" / "Use Graph Engine (Alpha)"
    └─ Одновременный показ обоих результатов (для сравнения)
    ↓
DIALOGUE PANEL
    ├─ Гипотезы (из выбранного ядра)
    ├─ Следующий вопрос
    ├─ YES/NO/UNCERTAIN кнопки
    └─ "Why?" объяснение (только граф, если выбран Alpha)
    ↓
COGNITIVE FLIGHT RECORDER
    └─ Запись полного хода рассуждения обоих ядер
```

---

## PART 3: ФАЙЛЫ ДЛЯ ПЕРЕНОСА ИЗ OGK

### Группа 1: Графовое ядро (Обязательно)
```
Источник: OGK/src/core/graph_activation/
Целевая папка: AYRA/src/core/graph_activation/

├── __init__.py
├── universal_graph_engine.py (449 строк)
├── graph_state.py (280 строк)
├── graph_normalizer.py (325 строк)
├── graph_reasoning_reader.py (550 строк)
├── activation_propagator.py (260 строк)
├── discriminator_activation.py (280 строк)
├── answer_feedback.py (340 строк)
├── diagnosis_competition.py (140 строк)
├── minimal_graph.json (1060 строк — граф структура)
└── node_questions.json (420 строк — текст вопросов)

Статус: ПОЛНЫЙ ПЕРЕНОС (без изменений)
Причина: Это изолированный модуль, не зависит от OGK
```

### Группа 2: API Integration Layer (Требует адаптации)
```
Источник: OGK/src/api/graph_engine_integration.py (350+ строк)
Целевое место: AYRA/src/api/graph_engine.py (АДАПТАЦИЯ)

Что адаптировать:
- Удалить reference к OGK-специфичным модулям
- Сохранить endpoints:
  ├── POST /api/graph/initialize
  ├── POST /api/graph/inject-finding
  ├── POST /api/graph/answer-question
  ├── GET /api/graph/state
  ├── GET /api/graph/why/{question_id}
  └── POST /api/graph/reset
- Использовать AYRA's observation_frame для finding parsing
- Интегрировать с AYRA's speech_map для голоса
```

### Группа 3: FastAPI Server (Новое для AYRA)
```
Создать: AYRA/src/api/main.py (НОВЫЙ файл)

Структура:
├── FastAPI инициализация
├── CORS middleware (для frontend-v2)
├── Health check endpoint
├── Import и include router'ы:
│   ├── graph_engine.py (новый граф)
│   └── (будущие маршруты для старого ядра)
└── Error handlers

Порт: 8000 (как в OGK)
```

### Группа 4: Frontend интеграция (Адаптированные компоненты)
```
Источник: OGK/frontend/graph-results-panel.js
Целевое место: AYRA/frontend-v2/src/components/GraphResultsPanel.jsx (ПЕРЕПИСАТЬ)

React/TypeScript версия:
├── Props: state, devMode
├── Компоненты:
│   ├── DiagnosesSection (top 3 diagnoses)
│   ├── NextQuestionCard (question + YES/NO/UNCERTAIN)
│   ├── WhyExplainer (graph explanation)
│   └── DevDebugInfo (dev mode toggle)
├── Hooks: useState, useEffect, useCallback
└── API calls: fetch /api/graph/*

Интеграция с существующими компонентами AYRA:
├── DialoguePanel.jsx (используется текущая)
├── CognitiveCore.jsx (добавить switch old/new kernel)
└── CoreStateAdapter.ts (обновить для graph engine)
```

### Группа 5: Dependencies (requirements.txt)
```
AYRA текущие:
├── pydantic (есть?)
├── fastapi (НЕТ — добавить)
├── uvicorn (НЕТ — добавить)
└── numpy (для spectral radius вычислений)

Добавить в requirements.txt:
fastapi==0.104.1
uvicorn[standard]==0.24.0
numpy==1.24.3
scipy==1.11.0 (для eigenvalues в graph_normalizer)
```

---

## PART 4: ТОЧКИ ПОДКЛЮЧЕНИЯ

### 1. **Frontend-Backend Connection**
```javascript
// AYRA/frontend-v2/src/api/graphEngine.ts (NEW)

export const graphAPI = {
  initialize: () => POST('/api/graph/initialize'),
  injectFinding: (finding_id, is_present) => 
    POST('/api/graph/inject-finding', {finding_id, is_present}),
  answerQuestion: (discriminator_id, answer) =>
    POST('/api/graph/answer-question', {discriminator_id, answer}),
  getState: () => GET('/api/graph/state'),
  explainQuestion: (question_id) => GET(`/api/graph/why/${question_id}`),
  reset: () => POST('/api/graph/reset'),
};
```

### 2. **UI Mode Toggle**
```javascript
// AYRA/frontend-v2/src/components/CognitiveCore.jsx (ОБНОВИТЬ)

const [kernelMode, setKernelMode] = useState('classic'); // или 'graph-alpha'

switch(kernelMode) {
  case 'classic':
    return <ClassicCognitiveCore state={state} />;
  case 'graph-alpha':
    return <GraphResultsPanel state={state} />;
  default:
    return null;
}
```

### 3. **Speech → Finding Parsing**
```python
# AYRA/src/api/graph_engine.py

@router.post("/api/graph/inject-finding")
async def inject_finding(request: FindingRequest):
    # 1. Получить распознанный текст от speech_map
    # 2. Использовать observation_frame для парсинга
    parsed = parse_finding(request.finding_text, request.location)
    
    # 3. Передать в graph engine
    result = graph_engine.inject_evidence(
        finding_id=parsed.finding_id,
        is_present=parsed.is_present
    )
    
    # 4. Вернуть graph state в frontend
    return {"status": "success", "state": result}
```

### 4. **Cognitive Flight Recorder Integration**
```python
# AYRA/src/core/cognitive_flight_recorder.py (обновить)

def record_graph_reasoning(case_id, graph_state, transition):
    """Запись хода рассуждения графового ядра"""
    
    record = {
        'timestamp': now(),
        'case_id': case_id,
        'kernel': 'graph_alpha',
        'graph_state': graph_state,  # Полное состояние графа
        'active_diagnoses': graph_state.diagnoses,
        'next_question': graph_state.next_questions[0],
        'transition': transition,  # Какой ответ был дан
    }
    
    recorder.write(record)
```

### 5. **Settings/Config**
```python
# AYRA/src/config.py (обновить или создать)

class GraphEngineConfig:
    ENABLED = True
    ALPHA_MODE = True  # Параллельная работа обоих ядер
    SPECTRAL_RADIUS_TARGET = 0.94
    CONVERGENCE_TICKS_MAX = 500
    GRAPH_JSON_PATH = "src/core/graph_activation/minimal_graph.json"
    NODE_QUESTIONS_PATH = "src/core/graph_activation/node_questions.json"

class AppConfig:
    API_HOST = "0.0.0.0"
    API_PORT = 8000
    FRONTEND_PATH = "frontend-v2"
    ENABLE_CORS = True
```

---

## PART 5: ПОШАГОВЫЙ ПЛАН ПЕРЕНОСА

### Этап 1: Подготовка (30 минут)
- [ ] Создать папку `AYRA/src/core/graph_activation/`
- [ ] Создать папку `AYRA/src/api/`
- [ ] Обновить `AYRA/requirements.txt` с fastapi, uvicorn, scipy
- [ ] Создать `AYRA/src/config.py`

### Этап 2: Перенос ядра (20 минут)
- [ ] Скопировать все файлы из `OGK/src/core/graph_activation/` в `AYRA/src/core/graph_activation/`
- [ ] Проверить imports (абсолютные пути)
- [ ] Запустить тест: `python -m pytest src/core/graph_activation/` (должны пройти)

### Этап 3: Создание API сервера (45 минут)
- [ ] Создать `AYRA/src/api/main.py` (FastAPI init)
- [ ] Адаптировать `OGK/src/api/graph_engine_integration.py` → `AYRA/src/api/graph_engine.py`
- [ ] Обновить imports для использования AYRA-specific modules
- [ ] Создать `AYRA/src/api/__init__.py`

### Этап 4: Запуск backend (15 минут)
- [ ] Запустить: `python -m uvicorn src.api.main:app --port 8000 --reload`
- [ ] Проверить: `curl http://localhost:8000/health`
- [ ] Проверить: `curl -X POST http://localhost:8000/api/graph/initialize`

### Этап 5: Frontend интеграция (1 час)
- [ ] Создать `AYRA/frontend-v2/src/api/graphEngine.ts` (API клиент)
- [ ] Создать `AYRA/frontend-v2/src/components/GraphResultsPanel.jsx` (React компонент)
- [ ] Обновить `CognitiveCore.jsx` с toggle для режимов
- [ ] Обновить `CoreStateAdapter.ts` для подержки graph engine

### Этап 6: Интеграция голоса (30 минут)
- [ ] Связать `MicrophoneButton.jsx` с обоими ядрами
- [ ] Обновить `DialoguePanel.jsx` для работы в обоих режимах
- [ ] Тестирование: Произнести находку → Получить гипотезы из графа

### Этап 7: Cognitive Flight Recorder (30 минут)
- [ ] Обновить recorder для записи graph state
- [ ] Добавить колонку "kernel_mode" (classic/graph-alpha)
- [ ] Тестирование: Запись полного сеанса

### Этап 8: E2E Тестирование (1 час)
- [ ] Создать AYRA тесты в `tests/e2e/graph_engine_integration.spec.ts`
- [ ] Запустить: говорить находки → получить гипотезы из графа
- [ ] Проверить: YES/NO/UNCERTAIN answers обновляют граф
- [ ] Проверить: Старое ядро продолжает работать

### Этап 9: Документация (30 минут)
- [ ] Обновить README.md с Alpha Mode описанием
- [ ] Документировать API endpoints
- [ ] Добавить руководство для врача (выбор режима)

**ИТОГО: ~4 часа работы**

---

## PART 6: ФАЙЛЫ ДЛЯ СОЗДАНИЯ/ОБНОВЛЕНИЯ

### Новые файлы
```
AYRA/src/core/graph_activation/          ← Скопировать из OGK
  ├── __init__.py
  ├── universal_graph_engine.py
  ├── graph_state.py
  ├── graph_normalizer.py
  ├── graph_reasoning_reader.py
  ├── activation_propagator.py
  ├── discriminator_activation.py
  ├── answer_feedback.py
  ├── diagnosis_competition.py
  ├── minimal_graph.json
  └── node_questions.json

AYRA/src/api/                            ← Создать
  ├── __init__.py (новый)
  ├── main.py (новый)
  └── graph_engine.py (адаптировать из OGK)

AYRA/src/config.py                       ← Новый
AYRA/frontend-v2/src/api/graphEngine.ts  ← Новый
AYRA/frontend-v2/src/components/GraphResultsPanel.jsx ← Новый
```

### Файлы для обновления
```
AYRA/requirements.txt                          ← Добавить fastapi, uvicorn, scipy
AYRA/src/core/observation_frame.py            ← Обновить для graph engine (если нужно)
AYRA/src/core/speech_map.py                   ← Связать с graph engine
AYRA/frontend-v2/src/components/CognitiveCore.jsx       ← Добавить toggle
AYRA/frontend-v2/src/components/DialoguePanel.jsx       ← Поддержка обоих ядер
AYRA/frontend-v2/src/components/MicrophoneButton.jsx    ← Оба режима
AYRA/frontend-v2/src/adapters/CoreStateAdapter.ts       ← Graph engine support
AYRA/frontend-v2/package.json (если нужны новые deps)
```

---

## PART 7: ПРОВЕРОЧНЫЕ ТОЧКИ

### Checkpoint 1: Ядро загружается
```bash
cd AYRA
python -c "from src.core.graph_activation import GraphState; gs = GraphState(); print(f'{len(gs.nodes)} nodes loaded')"
# Ожидается: "49 nodes loaded"
```

### Checkpoint 2: API работает
```bash
python -m uvicorn src.api.main:app --port 8000

# В другом терминале:
curl -X POST http://localhost:8000/api/graph/initialize
# Ожидается: {"status":"success","data":{"nodes":49,"edges":82}}
```

### Checkpoint 3: Frontend подключен
```javascript
// browser console
fetch('http://localhost:8000/api/graph/initialize', {method: 'POST'})
  .then(r => r.json())
  .then(d => console.log('Graph initialized:', d.data))
// Ожидается: {nodes: 49, edges: 82}
```

### Checkpoint 4: Workflow работает
1. Врач говорит: "Ground glass в правом верхнем"
2. Микрофон → STT → Text
3. Text → graph engine
4. Получено: 3 гипотезы из графа + следующий вопрос
5. Врач нажимает YES/NO/UNCERTAIN
6. График обновляется → новые гипотезы

### Checkpoint 5: Оба ядра работают
```javascript
// UI toggle: "Use Graph Engine (Alpha)"
// Тот же workflow
// Результаты от графового ядра != старого ядра
// Оба варианта сохранены в recorder
```

---

## PART 8: ПОТЕНЦИАЛЬНЫЕ РИСКИ И MITIGATION

| Риск | Вероятность | Влияние | Mitigation |
|------|-------------|---------|-----------|
| Import errors при переносе | HIGH | MEDIUM | Абсолютные пути, тесты |
| Несовместимость зависимостей | MEDIUM | HIGH | Виртуальное окружение, requirements-lock |
| Frontend не подключится к API | MEDIUM | HIGH | Локальное тестирование, CORS |
| Граф не конвергирует на AYRA данных | LOW | MEDIUM | Логирование, debug mode |
| Производительность API | LOW | LOW | Кэширование, async/await |
| Записи в flight recorder конфликтуют | LOW | MEDIUM | Отдельные колонки для обоих режимов |

---

## PART 9: SUCCESS CRITERIA

✅ **Успешная интеграция означает:**

1. Графовое ядро из OGK работает в AYRA без изменений ядра
2. FastAPI сервер запускается на порту 8000 и отвечает
3. Frontend может отправить finding и получить граф состояние
4. YES/NO/UNCERTAIN кнопки обновляют граф state
5. GraphResultsPanel отображает:
   - Top 3 diagnoses с activation
   - Supporting/opposing paths
   - Следующий вопрос
   - Why? объяснение (только граф)
6. Старое когнитивное ядро AYRA продолжает работать
7. Оба режима (classic/graph-alpha) доступны в UI
8. Cognitive Flight Recorder записывает оба потока рассуждения
9. Нет breaking changes в существующем коде AYRA

---

## PART 10: ДАЛЬНЕЙШИЕ ШАГИ (После интеграции)

1. **Клинические тесты:** Врач использует оба режима, сравнивает результаты
2. **Обучение графа:** Настройка весов в minimal_graph.json на основе feedback
3. **Расширение:** Добавить больше discriminators
4. **Optimization:** Ускорение convergence
5. **Production:** Когда врач убежден — сделать graph engine основным режимом

---

**Status: READY FOR IMPLEMENTATION** ✅

Все точки подключения определены. План готов к выполнению.
