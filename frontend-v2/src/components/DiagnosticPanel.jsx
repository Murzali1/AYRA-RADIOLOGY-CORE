import React, { useState, useEffect } from 'react';
import '../styles/diagnosticPanel.css';
import DialoguePanel from './DialoguePanel';

export default function DiagnosticPanel() {
  const [isOpen, setIsOpen] = useState(false);
  const [diagnosticData, setDiagnosticData] = useState({
    redNodes: 0,
    activeNodes: 0,
    activeEdges: 0,
    parserResults: [],
    parserMode: 'READY',
    workingDiagnosis: 'Не установлен',
    differentialDiagnosis: [],
    nextQuestion: 'Ожидание...'
  });

  // Listen for diagnostic updates from Parser/MicrophoneButton
  useEffect(() => {
    const handleDiagnosticsUpdate = (event) => {
      if (event.detail) {
        const data = event.detail;

        // Parser sends entities and findings
        const entities = data.entities || data.parserResults || [];

        setDiagnosticData(prev => ({
          ...prev,
          parserMode: data.parser_mode || 'V2_SIMPLE',
          parserResults: entities,
          activeNodes: entities.length, // Count of parser results
          workingDiagnosis: data.workingDiagnosis || prev.workingDiagnosis,
          differentialDiagnosis: data.differentialDiagnosis || prev.differentialDiagnosis,
          nextQuestion: data.nextQuestion || prev.nextQuestion
        }));
      }
    };

    // Listen for live CognitiveCore state updates (every frame)
    const handleCognitiveStateUpdate = (event) => {
      if (event.detail) {
        const data = event.detail;

        // Get active nodes count from currentActivation
        const activeNodesCount = Object.keys(data.currentActivation || {}).length;
        const activeRedNodesCount = (data.activeRedNodes || []).length;

        setDiagnosticData(prev => ({
          ...prev,
          redNodes: activeRedNodesCount,
          activeNodes: activeNodesCount,
          activeEdges: 0 // TODO: Calculate from edge registry
        }));
      }
    };

    window.addEventListener('diagnosticsUpdate', handleDiagnosticsUpdate);
    window.addEventListener('cognitiveStateUpdate', handleCognitiveStateUpdate);

    return () => {
      window.removeEventListener('diagnosticsUpdate', handleDiagnosticsUpdate);
      window.removeEventListener('cognitiveStateUpdate', handleCognitiveStateUpdate);
    };
  }, []);

  return (
    <div className="diagnostic-panel-container">
      {/* Toggle Button */}
      <button
        className={`diagnostic-toggle ${isOpen ? 'open' : ''}`}
        onClick={() => setIsOpen(!isOpen)}
        title={isOpen ? 'Закрыть' : 'Открыть диагностику'}
      >
        ☰ Диагностика
      </button>

      {/* Sliding Panel */}
      <div className={`diagnostic-panel ${isOpen ? 'open' : ''}`}>
        <div className="diagnostic-panel-content">
          {/* Close button */}
          <div className="diagnostic-panel-header">
            <h3>Диагностика</h3>
            <button
              className="close-button"
              onClick={() => setIsOpen(false)}
            >
              ✕
            </button>
          </div>

          {/* Content */}
          <div className="diagnostic-panel-body">

            {/* Parser Mode */}
            <div className="diagnostic-item">
              <div className="diagnostic-label">PARSER_MODE</div>
              <div className="diagnostic-value" style={{
                fontSize: '11px',
                color: diagnosticData.parserMode === 'V1_FINDING_INSTANCE' ? '#00ff88' : '#3b82f6',
                fontFamily: 'monospace'
              }}>
                {diagnosticData.parserMode}
              </div>
            </div>

            {/* Red Nodes Count */}
            <div className="diagnostic-item">
              <div className="diagnostic-label">Красных узлов</div>
              <div className="diagnostic-value">{diagnosticData.redNodes}</div>
            </div>

            {/* Active Nodes Count */}
            <div className="diagnostic-item">
              <div className="diagnostic-label">Активных узлов</div>
              <div className="diagnostic-value">{diagnosticData.activeNodes}</div>
            </div>

            {/* Active Edges Count */}
            <div className="diagnostic-item">
              <div className="diagnostic-label">Активных связей</div>
              <div className="diagnostic-value">{diagnosticData.activeEdges}</div>
            </div>

            {/* Parser Results */}
            {diagnosticData.parserResults.length > 0 && (
              <div className="diagnostic-item">
                <div className="diagnostic-label">Результат Parser</div>
                <div className="diagnostic-list">
                  {diagnosticData.parserResults.map((item, idx) => (
                    <div key={idx} className="diagnostic-list-item">
                      {item}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Working Diagnosis */}
            <div className="diagnostic-item">
              <div className="diagnostic-label">Рабочий диагноз</div>
              <div className="diagnostic-value diagnostic-text">
                {diagnosticData.workingDiagnosis}
              </div>
            </div>

            {/* Differential Diagnosis */}
            {diagnosticData.differentialDiagnosis.length > 0 && (
              <div className="diagnostic-item">
                <div className="diagnostic-label">Дифференциальный ряд</div>
                <div className="diagnostic-list">
                  {diagnosticData.differentialDiagnosis.map((dx, idx) => (
                    <div key={idx} className="diagnostic-list-item">
                      {idx + 1}. {dx}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Next Question */}
            <div className="diagnostic-item">
              <div className="diagnostic-label">Следующий вопрос</div>
              <div className="diagnostic-text">
                {diagnosticData.nextQuestion}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Overlay (when panel open) */}
      {isOpen && (
        <div
          className="diagnostic-overlay"
          onClick={() => setIsOpen(false)}
        />
      )}
    </div>
  );
}
