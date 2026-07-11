/**
 * Graph Results Panel
 *
 * Displays graph-based reasoning state:
 * - Top 3 diagnoses with activation levels
 * - Next unanswered question
 * - YES/NO/UNCERTAIN answer buttons
 * - Why? explanation (pure graph data)
 * - Loading and error states
 *
 * Pure readout of GraphReasoningReader output - no medical interpretation.
 */

import React, { useState, useCallback, useEffect } from 'react';
import {
  answerQuestion,
  explainQuestion,
  getActivationColor,
  getQuestionText,
  getErrorMessage,
  injectFinding,
} from '../api/graphEngine';
import '../styles/graphResultsPanel.css';

export default function GraphResultsPanel({ state, onStateChange, isLoading = false }) {
  const [isAnswering, setIsAnswering] = useState(false);
  const [error, setError] = useState(null);
  const [showExplanation, setShowExplanation] = useState(false);
  const [explanation, setExplanation] = useState(null);
  const [devMode, setDevMode] = useState(false);

  // Extract state data
  const diagnoses = state?.diagnoses || [];
  const nextQuestions = state?.unanswered_discriminators || [];
  const currentQuestion = nextQuestions.length > 0 ? nextQuestions[0] : null;
  const tickCount = state?.tick_count || 0;

  // ===== Listen for pattern selection events =====
  useEffect(() => {
    // Handler for custom events
    const handlePatternSelected = async (event) => {
      const { patternId, isPresent } = event.detail || {};
      if (!patternId) return;

      console.log(`[GraphResultsPanel] Pattern selected event: ${patternId}`);

      try {
        const response = await injectFinding(patternId, isPresent !== false);
        if (onStateChange) {
          onStateChange(response.state.state);
        }
      } catch (err) {
        console.error('[GraphResultsPanel] Failed to inject finding:', err);
      }
    };

    // Also listen for DOM clicks on pattern buttons
    const handleDOMPatternClick = async (e) => {
      const btn = e.target.closest('[data-pattern]');
      if (!btn) return;

      const patternId = btn.getAttribute('data-pattern');
      console.log(`[GraphResultsPanel] Pattern clicked: ${patternId}`);

      try {
        const response = await injectFinding(patternId, true);
        if (onStateChange) {
          onStateChange(response.state.state);
        }
      } catch (err) {
        console.error('[GraphResultsPanel] Failed to inject finding:', err);
      }
    };

    // Listen for parser results in left panel
    const handleParserResult = async (event) => {
      const parserResults = event.detail?.entities || [];
      if (parserResults.length === 0) return;

      // Take first entity from parser
      const patternId = parserResults[0];
      console.log(`[GraphResultsPanel] Parser detected: ${patternId}`);

      try {
        const response = await injectFinding(patternId, true);
        if (onStateChange) {
          onStateChange(response.state.state);
        }
      } catch (err) {
        console.error('[GraphResultsPanel] Failed to inject parser finding:', err);
      }
    };

    window.addEventListener('patternSelected', handlePatternSelected);
    window.addEventListener('diagnosticsUpdate', handleParserResult);
    document.addEventListener('click', handleDOMPatternClick, true);

    return () => {
      window.removeEventListener('patternSelected', handlePatternSelected);
      window.removeEventListener('diagnosticsUpdate', handleParserResult);
      document.removeEventListener('click', handleDOMPatternClick, true);
    };
  }, [onStateChange]);

  // ===== Answer Handler =====
  const handleAnswer = useCallback(
    async (answer) => {
      if (!currentQuestion || isAnswering) return;

      setIsAnswering(true);
      setError(null);
      setShowExplanation(false);

      try {
        console.log(`[GraphResultsPanel] Answering: ${currentQuestion.question_node_id} = ${answer}`);

        const response = await answerQuestion(currentQuestion.question_node_id, answer);

        if (response.status === 'success') {
          // Update parent with new state
          if (onStateChange) {
            onStateChange(response.state.state);
          }

          console.log(
            `[GraphResultsPanel] Answer processed - converged in ${response.ticks} ticks`
          );
        } else {
          setError('Failed to process answer');
        }
      } catch (err) {
        console.error('[GraphResultsPanel] Error answering question:', err);
        setError(getErrorMessage(err));
      } finally {
        setIsAnswering(false);
      }
    },
    [currentQuestion, isAnswering, onStateChange]
  );

  // ===== Why Handler =====
  const handleWhy = useCallback(async () => {
    if (!currentQuestion) return;

    setShowExplanation(true);
    setError(null);

    try {
      const response = await explainQuestion(currentQuestion.question_node_id);
      setExplanation(response);
      console.log('[GraphResultsPanel] Explanation fetched:', response);
    } catch (err) {
      console.error('[GraphResultsPanel] Error fetching explanation:', err);
      setError(getErrorMessage(err));
    }
  }, [currentQuestion]);

  // ===== Render =====

  if (!state) {
    return (
      <div className="graph-results-panel empty">
        <p>Waiting for graph analysis...</p>
      </div>
    );
  }

  return (
    <div className="graph-results-panel">
      {/* ERROR DISPLAY */}
      {error && (
        <div className="graph-error">
          <div className="error-icon">⚠️</div>
          <div className="error-text">{error}</div>
        </div>
      )}

      {/* DIAGNOSES SECTION */}
      <section className="diagnoses-section">
        <h3 className="section-title">Active Hypotheses</h3>

        {diagnoses.length > 0 ? (
          <div className="diagnoses-list">
            {diagnoses.slice(0, 3).map((diagnosis, index) => {
              const barWidth = Math.min(100, (diagnosis.activation || 0) * 100);
              const color = getActivationColor(diagnosis.activation);

              return (
                <div key={diagnosis.diagnosis_id} className="diagnosis-item">
                  {/* Rank Badge */}
                  <div className="diagnosis-rank">{diagnosis.rank}</div>

                  {/* Name & Value */}
                  <div className="diagnosis-info">
                    <div className="diagnosis-name">
                      {diagnosis.diagnosis_id.split('_').join(' ').toUpperCase()}
                    </div>
                    <div
                      className="diagnosis-value"
                      style={{ color }}
                    >
                      {(diagnosis.activation || 0).toFixed(3)}
                    </div>
                  </div>

                  {/* Activation Bar */}
                  <div className="diagnosis-bar">
                    <div
                      className="diagnosis-bar-fill"
                      style={{
                        width: `${barWidth}%`,
                        backgroundColor: color,
                      }}
                    />
                  </div>

                  {/* Supporting/Opposing Paths */}
                  <div className="diagnosis-details">
                    <span className="path-count">
                      ✓ {Array.isArray(diagnosis.supporting_paths) ? diagnosis.supporting_paths.length : (diagnosis.supporting_paths || 0)} supporting
                    </span>
                    <span className="path-count">
                      ⊣ {Array.isArray(diagnosis.opposing_paths) ? diagnosis.opposing_paths.length : (diagnosis.opposing_paths || 0)} opposing
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <p className="empty-state">No diagnoses yet</p>
        )}
      </section>

      {/* QUESTION SECTION */}
      <section className="question-section">
        <h3 className="section-title">Next Question</h3>

        {currentQuestion ? (
          <div className="question-card">
            {/* Question Text */}
            <div className="question-text">
              {getQuestionText(currentQuestion.question_node_id)}
            </div>

            {/* Answer Buttons */}
            <div className="answer-buttons">
              <button
                className="answer-btn yes-btn"
                onClick={() => handleAnswer('YES')}
                disabled={isAnswering || isLoading}
                title="Yes, this finding is present"
              >
                <span className="btn-label">YES</span>
                <span className="btn-icon">✓</span>
              </button>

              <button
                className="answer-btn no-btn"
                onClick={() => handleAnswer('NO')}
                disabled={isAnswering || isLoading}
                title="No, this finding is not present"
              >
                <span className="btn-label">NO</span>
                <span className="btn-icon">✗</span>
              </button>

              <button
                className="answer-btn uncertain-btn"
                onClick={() => handleAnswer('UNCERTAIN')}
                disabled={isAnswering || isLoading}
                title="Uncertain about this finding"
              >
                <span className="btn-label">UNCERTAIN</span>
                <span className="btn-icon">?</span>
              </button>
            </div>

            {/* Why Button */}
            <button
              className="why-btn"
              onClick={handleWhy}
              disabled={isAnswering || isLoading}
              title="Why was this question selected?"
            >
              ❓ Why?
            </button>

            {/* Explanation Modal */}
            {showExplanation && explanation && (
              <div className="explanation-modal">
                <div className="explanation-content">
                  <div className="explanation-header">
                    <h4>Why This Question?</h4>
                    <button
                      className="close-btn"
                      onClick={() => setShowExplanation(false)}
                    >
                      ✕
                    </button>
                  </div>

                  <div className="explanation-body">
                    <p className="explanation-text">
                      {explanation.explanation?.message ||
                        'This question helps differentiate between diagnoses.'}
                    </p>

                    {explanation.top_active_diagnoses?.length > 0 && (
                      <div className="explanation-diagnoses">
                        <strong>Differentiates between:</strong>
                        <ul>
                          {explanation.top_active_diagnoses.map((diag) => (
                            <li key={diag}>{diag.split('_').join(' ').toUpperCase()}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        ) : (
          <p className="empty-state">Analysis complete - no more questions</p>
        )}
      </section>

      {/* DEBUG INFO (Dev Mode) */}
      {devMode && (
        <section className="debug-section">
          <h4>🔧 Debug Info</h4>
          <div className="debug-grid">
            <div>Ticks: {tickCount}</div>
            <div>Diagnoses: {diagnoses.length}</div>
            <div>Questions: {nextQuestions.length}</div>
          </div>
          <details>
            <summary>Full State (JSON)</summary>
            <pre>{JSON.stringify(state, null, 2)}</pre>
          </details>
        </section>
      )}

      {/* LOADING INDICATOR */}
      {(isAnswering || isLoading) && (
        <div className="loading-overlay">
          <div className="spinner" />
          <p>Analyzing...</p>
        </div>
      )}

      {/* DEV MODE TOGGLE */}
      <div className="panel-footer">
        <label className="dev-mode-toggle">
          <input
            type="checkbox"
            checked={devMode}
            onChange={(e) => setDevMode(e.target.checked)}
          />
          Dev Mode
        </label>
      </div>
    </div>
  );
}
