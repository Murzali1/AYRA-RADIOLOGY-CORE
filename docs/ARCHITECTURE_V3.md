# AYRA Architecture V3 — Clinical Reasoning Core

## Главный принцип

AYRA больше не является:
- UI-проектом
- генератором протоколов
- чек-листом вопросов

**AYRA — Clinical Reasoning Engine.**

Главная ценность:
**динамическое клиническое рассуждение вместе с врачом.**

---

## Новая архитектура

```
Doctor free text
    ↓
Clinical Language Engine
    ↓
Clinical Case
    ↓
Hypothesis Engine
    ↓
Best discriminating question
    ↓
Doctor answer
    ↓
Clinical Language Engine
    ↓
Clinical Case update
    ↓
Hypothesis Engine update
    ↓
Report Builder
```

---

## Ключевое решение

**Hypothesis Engine становится единым источником клинического рассуждения.**

### Старые engines (legacy):
- `syndrome_engine.py`
- `differential_engine.py`

**Пока не удалять.**

Но дальнейшее развитие диагностической логики должно идти через **Hypothesis Engine**.

---

## Почему

### Старая логика:
```
признак → диагноз
```

### Новая логика:
```
факты → конкурирующие гипотезы → вероятности → следующий лучший вопрос
```

**Старая логика:**
- Основана на pattern matching
- Возвращает один диагноз
- Не объясняет рассуждение
- Не предлагает следующий шаг

**Новая логика:**
- Основана на байесовом рассуждении
- Возвращает ranked hypotheses
- Показывает supporting/conflicting facts
- Предлагает best discriminating question
- Адаптивна к новым данным

---

## Core Components

### 1. Clinical Language Engine
- Парсит свободный текст врача
- Извлекает structured facts
- Поддерживает Russian medical language
- Режимы: INITIAL_DESCRIPTION, QUESTION_ANSWER

### 2. Clinical Case
- Модель multi-finding case
- Хранит findings, global_facts, audit trail
- Backward compatible с StructuredFinding
- Поддерживает параллельное развитие

### 3. Hypothesis Engine
- Rule-based scoring (5 diagnoses on V1)
- Поддерживающие/конфликтующие факты
- Probability normalization
- Best discriminating question suggestion
- Reasoning summary

### 4. Conversation Engine
- Управляет диалогом
- Интегрирует все компоненты
- Stateful (state + case)
- Backward compatible с старыми методами

### 5. Report Builder (future)
- Использует ranked hypotheses
- Генерирует clinical narrative
- Обоснование на основе reasoning

---

## Запрещено (FORBIDDEN)

1. ❌ **Не развивать два независимых diagnostic brain.**
   - Hypothesis Engine — единый источник
   - Все диагностические правила через него

2. ❌ **Не добавлять новую диагностическую логику в старый Differential Engine.**
   - Legacy engines только для backward compatibility
   - Новое развитие → Hypothesis Engine

3. ❌ **Не строить QuestionPlanner как чек-лист.**
   - Questions должны исходить от Hypothesis Engine
   - Каждый вопрос должен иметь высокую диагностическую ценность
   - Не задавать questions из pattern template

4. ❌ **Не возвращаться к UI-first разработке.**
   - Clinical Core первичен
   - UI — secondary concern
   - Interface может быть любым (CLI, web, voice)

5. ❌ **Не смешивать Clinical Core и интерфейс.**
   - Separation of concerns
   - Core logic в `ayra/core/`
   - Interface в `frontend/`, `cli/`, и т.д.

---

## Следующие этапы

### Phase 1: Integration
1. Интегрировать Hypothesis Engine в ConversationEngine
2. Сделать вопрос не от QuestionPlanner, а от `HypothesisEngine.suggest_best_question()`
3. Обновить answer_text() для feed back в Hypothesis Engine

### Phase 2: Rule Migration
4. Постепенно перенести правила старого Differential Engine в Hypothesis Engine
5. Расширить Hypothesis Engine на 20+ diagnoses
6. Добавить adaptive scoring на основе feedback

### Phase 3: Report Generation
7. Создать Report Builder, который использует ranked hypotheses
8. Генерировать clinical narrative из supporting/conflicting facts
9. Добавить evidence trail (почему каждая гипотеза scored так)

### Phase 4: Interface Separation
10. Позже подключить веб/голосовой интерфейс
11. Interface использует ConversationEngine API
12. Core остается независимым от UI

---

## Текущий статус V3 (Commit: `92dff10`)

### ✅ Completed

| Component | Status | Lines | Tests |
|-----------|--------|-------|-------|
| Clinical Language Engine | ✅ Complete | 486 | 6/6 ✓ |
| Clinical Case | ✅ Complete | 365 | 4/4 ✓ |
| Hypothesis Engine | ✅ Complete | 564 | 3/3 ✓ |
| Conversation Engine (integrated) | ✅ Complete | 586 | 10/10 ✓ |
| AYRA CLI (natural language) | ✅ Complete | 220 | ✓ |
| Free Text Parser | ✅ Complete | 480 | 3/3 ✓ |

**Total Core:** 2,697 lines of production code

### ⏳ Next (Phase 1)

1. Integrate Hypothesis Engine into answer_text() flow
2. Replace QuestionPlanner with HypothesisEngine.suggest_best_question()
3. Update AYRA CLI to show reasoning (supporting/conflicting facts)

### ⏳ Future (Phase 2+)

1. Migrate Differential Engine rules to Hypothesis Engine
2. Extend to 20+ diagnoses
3. Build Report Builder
4. Add web/voice interfaces

---

## Architecture Diagram

```
┌─────────────────────────────────────────────┐
│         AYRA V3 Clinical Reasoning Core     │
├─────────────────────────────────────────────┤
│                                             │
│  Input Layer:                               │
│  ├─ Free text description                   │
│  ├─ Doctor answers (natural language)       │
│  └─ Clinical Language Engine                │
│                                             │
│  Reasoning Layer:                           │
│  ├─ Clinical Case (multi-finding model)     │
│  ├─ Hypothesis Engine (scoring + questions) │
│  └─ Rule-based inference (no LLM)          │
│                                             │
│  Orchestration:                             │
│  └─ Conversation Engine (stateful dialogue) │
│                                             │
│  Output Layer (future):                     │
│  └─ Report Builder (narrative generation)   │
│                                             │
│  Interface Layer (future):                  │
│  ├─ AYRA CLI (terminal)                     │
│  ├─ Web UI                                  │
│  └─ Voice interface                         │
│                                             │
└─────────────────────────────────────────────┘
```

---

## Design Principles

### 1. Clinical First
- Architecture driven by diagnostic reasoning
- Questions come from hypothesis needs
- Not from UI or form requirements

### 2. Interpretability
- Every score has supporting/conflicting evidence
- Reasoning is transparent to physician
- No black boxes

### 3. Extensibility
- New diagnoses added via rule definition
- No code changes needed for new patterns
- Scoring rules are data-driven

### 4. Backward Compatibility
- Old diagnostic engines still work
- Parallel model (state + case) allows gradual migration
- No breaking changes to existing APIs

### 5. Separation of Concerns
- Clinical Core independent from UI
- Interface can change without affecting reasoning
- Rules stored separately from orchestration

---

## Conclusion

AYRA V3 is a **Clinical Reasoning Engine**, not a UI framework.

The core value is:
- Dynamic reasoning with the physician
- Hypothesis-driven question selection
- Transparent evidence-based conclusions
- Preparation for multi-modality interfaces (CLI, web, voice)

This architecture enables:
1. ✅ Better clinical support (reasoning shown)
2. ✅ Extensibility (new diagnoses via rules)
3. ✅ Separability (clinical core from UI)
4. ✅ Testability (each layer testable independently)
5. ✅ Future-proofing (ready for machine learning enhancements)
