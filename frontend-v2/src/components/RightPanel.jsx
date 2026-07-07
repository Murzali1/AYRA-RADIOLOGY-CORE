import React, { useState, useEffect } from 'react';
import { activateUniversalEntities, detectReasoningStage } from '../visual/universalActivationEngine';
import { UNIVERSAL_ENTITY_REGISTRY } from '../visual/universalEntityRegistry';
import { getStageLabelRussian } from '../visual/visualizationStages';

function selectNextQuestion(activationState, inputEntities) {
  // Get active questions from Shell 6
  const activeQuestions = (activationState.activatedByShell?.[6] || [])
    .filter(q => (activationState.nodeActivation[q] || 0) > 0.01);

  if (activeQuestions.length === 0) {
    return 'Ожидание описания находок...';
  }

  // Filter out questions about findings already stated by user
  const inputFindingSet = new Set(inputEntities || []);

  // Map finding IDs to corresponding question IDs to skip
  const findingToQuestionMap = {
    'consolidation': 'q_consolidation',
    'air_bronchogram': 'q_air_bronchogram',
    'traction_bronchiectasis': 'q_traction',
    'honeycombing': 'q_honeycombing',
    'reticulation': 'q_traction',  // Both ask about traction
  };

  // Get questions to skip
  const skipQuestions = new Set();
  for (const [finding, question] of Object.entries(findingToQuestionMap)) {
    if (inputFindingSet.has(finding)) {
      skipQuestions.add(question);
    }
  }

  // Find top question not already stated
  const validQuestions = activeQuestions.filter(q => !skipQuestions.has(q));

  let topQuestion;
  if (validQuestions.length > 0) {
    topQuestion = validQuestions.reduce((best, current) => {
      const currentLevel = activationState.nodeActivation[current] || 0;
      const bestLevel = activationState.nodeActivation[best] || 0;
      return currentLevel > bestLevel ? current : best;
    });
  } else {
    // If all direct questions were skipped, use highest active question anyway
    topQuestion = activeQuestions.reduce((best, current) => {
      const currentLevel = activationState.nodeActivation[current] || 0;
      const bestLevel = activationState.nodeActivation[best] || 0;
      return currentLevel > bestLevel ? current : best;
    });
  }

  const questionNode = UNIVERSAL_ENTITY_REGISTRY.byId[topQuestion];
  return questionNode ? questionNode.label : 'Ожидание описания находок...';
}

export default function RightPanel() {
  const [activationState, setActivationState] = useState({
    nodeActivation: {},
    edgeActivation: {},
    activeEntities: [],
    activatedByShell: {},
    cascadeHistory: [],
  });

  const [currentStage, setCurrentStage] = useState(1);
  const [currentInputEntities, setCurrentInputEntities] = useState([]);

  // Listen for graph state updates
  useEffect(() => {
    const handleUpdate = (e) => {
      const { entities, message } = e.detail || {};
      console.log('[RIGHTPANEL] Graph updated:', entities);

      if (!entities || entities.length === 0) {
        setActivationState({
          nodeActivation: {},
          edgeActivation: {},
          activeEntities: [],
          activatedByShell: {},
        });
        setNextQuestion('Ожидание описания находок...');
        setCurrentStage(1);
        setCurrentInputEntities([]);
        return;
      }

      // Compute new graph state
      const state = activateUniversalEntities(entities);
      console.log('[RIGHTPANEL] New state computed');

      // Detect reasoning stage
      const detectedStage = detectReasoningStage(state, entities);
      setCurrentStage(detectedStage);
      setCurrentInputEntities(entities);

      setActivationState(state);

      // Question is computed immediately from new state
      // But it will only *visually appear* once the graph animation settles
      // (the visualization interpolates smoothly, text updates immediately)
      const question = selectNextQuestion(state, entities);
      setNextQuestion(question);
    };

    window.addEventListener('diagnosticsUpdate', handleUpdate);
    return () => window.removeEventListener('diagnosticsUpdate', handleUpdate);
  }, []);

  const [nextQuestion, setNextQuestion] = useState('Ожидание описания находок...');

  const [guardian, setGuardian] = useState([
    { item: 'Плевра', status: 'не оценена' },
    { item: 'Медиастинальные лимфоузлы', status: 'не оценены' },
  ]);

  return (
    <div className="ayra-right-panel">
      {/* Reasoning Stage Indicator */}
      {currentStage && (
        <div className="ayra-section" style={{ marginBottom: '8px' }}>
          <div
            style={{
              fontSize: '11px',
              fontWeight: 600,
              color: '#06d4ff',
              padding: '6px 8px',
              background: 'rgba(6, 212, 255, 0.1)',
              border: '1px solid rgba(6, 212, 255, 0.2)',
              borderRadius: '4px',
              textAlign: 'center',
            }}
          >
            {getStageLabelRussian(currentStage)}
          </div>
        </div>
      )}

      {/* Diagnostic Directions */}
      <div className="ayra-section">
        <div className="ayra-section-title">Активные Диагностические Направления</div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {(activationState.activatedByShell?.[5] || []).length > 0 ? (
            (activationState.activatedByShell[5] || [])
              .map((diagId) => ({
                id: diagId,
                entity: UNIVERSAL_ENTITY_REGISTRY.byId[diagId],
                level: activationState.nodeActivation[diagId] || 0,
              }))
              .sort((a, b) => b.level - a.level)
              .map(({ id, entity, level }) => (
                <div key={id}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                    <span style={{ fontSize: '12px', color: '#e0e7ff' }}>{entity?.label || id}</span>
                    <span style={{ fontSize: '12px', fontWeight: 600, color: '#22c55e' }}>
                      {Math.round(level * 100)}%
                    </span>
                  </div>
                  <div
                    style={{
                      height: '6px',
                      background: 'rgba(59, 130, 246, 0.2)',
                      borderRadius: '3px',
                      overflow: 'hidden',
                    }}
                  >
                    <div
                      style={{
                        height: '100%',
                        background: 'linear-gradient(90deg, #3b82f6, #06d4ff)',
                        width: `${level * 100}%`,
                        transition: 'width 0.3s ease',
                      }}
                    />
                  </div>
                </div>
              ))
          ) : (
            <div style={{ fontSize: '12px', color: '#a0aec0', fontStyle: 'italic' }}>
              Ожидание описания находок...
            </div>
          )}
        </div>
      </div>

      {/* Next Question */}
      <div className="ayra-section">
        <div className="ayra-section-title">Следующий Вопрос</div>
        <div
          style={{
            padding: '12px',
            background: 'rgba(59, 130, 246, 0.1)',
            border: '1px solid rgba(59, 130, 246, 0.2)',
            borderRadius: '6px',
            fontSize: '12px',
            color: '#e0e7ff',
            minHeight: '60px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          {nextQuestion ? (
            <div>
              <div style={{ fontWeight: 600, marginBottom: '6px', color: '#06d4ff' }}>
                {nextQuestion}
              </div>
              <div style={{ fontSize: '11px', color: '#a0aec0', lineHeight: '1.4' }}>
                (Объяснение появляется после анализа)
              </div>
            </div>
          ) : (
            <div style={{ color: '#60a5fa', fontStyle: 'italic' }}>
              🧠 AYRA думает...
            </div>
          )}
        </div>
      </div>

      {/* Guardian */}
      <div className="ayra-section">
        <div className="ayra-section-title">🛡️ Анти-Пропуск Страж</div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {guardian.map((item) => (
            <div
              key={item.item}
              style={{
                padding: '8px',
                background: 'rgba(245, 158, 11, 0.1)',
                border: '1px solid rgba(245, 158, 11, 0.2)',
                borderRadius: '4px',
                fontSize: '11px',
                color: '#fbbf24',
              }}
            >
              ⊙ {item.item}: {item.status}
            </div>
          ))}
        </div>
      </div>

      {/* Draft Report */}
      <div className="ayra-section" style={{ flex: 1, minHeight: '150px' }}>
        <div className="ayra-section-title">Черновик Заключения</div>
        <div
          style={{
            flex: 1,
            padding: '12px',
            background: 'rgba(2, 6, 23, 0.5)',
            border: '1px solid rgba(59, 130, 246, 0.1)',
            borderRadius: '6px',
            fontSize: '12px',
            color: '#cbd5e1',
            overflowY: 'auto',
          }}
        >
          Заключение обновится по мере анализа...
        </div>
      </div>

      {/* Debug Log */}
      <div className="ayra-section" style={{ maxHeight: '120px' }}>
        <div className="ayra-section-title">Debug Log</div>
        <div
          style={{
            padding: '8px',
            background: 'rgba(2, 6, 23, 0.8)',
            border: '1px solid rgba(34, 197, 94, 0.1)',
            borderRadius: '4px',
            fontSize: '10px',
            color: '#22c55e',
            fontFamily: 'monospace',
            maxHeight: '100px',
            overflowY: 'auto',
          }}
        >
          Ready
        </div>
      </div>
    </div>
  );
}
