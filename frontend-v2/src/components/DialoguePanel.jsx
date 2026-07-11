import React, { useEffect, useRef, useState } from 'react';
import GraphResultsPanel from './GraphResultsPanel';
import { initializeGraph } from '../api/graphEngine';

/**
 * DialoguePanel
 *
 * Displays reasoning dialogue.
 * Can switch between classic mode and Graph Alpha (new graph-based reasoning).
 *
 * - Classic Mode: Shows dialogue from cognitive_core
 * - Graph Alpha: Shows graph-based hypotheses, questions, and three-answer workflow
 */
export default function DialoguePanel({ dialogue }) {
  const containerRef = useRef(null);
  const [kernelMode, setKernelMode] = useState('classic'); // 'classic' or 'graph-alpha'
  const [graphState, setGraphState] = useState(null);
  const [isInitializing, setIsInitializing] = useState(false);

  // Auto-scroll dialogue
  useEffect(() => {
    if (containerRef.current) {
      containerRef.current.scrollTop = containerRef.current.scrollHeight;
    }
  }, [dialogue]);

  // Initialize graph engine when switching to Graph Alpha mode
  useEffect(() => {
    if (kernelMode === 'graph-alpha' && !isInitializing) {
      setIsInitializing(true);
      initializeGraph()
        .then((state) => {
          console.log('[DialoguePanel] Graph engine initialized');
          setGraphState(state);
          setIsInitializing(false);
        })
        .catch((err) => {
          console.error('[DialoguePanel] Failed to initialize graph:', err);
          setKernelMode('classic'); // Fallback to classic mode
          setIsInitializing(false);
        });
    }
  }, [kernelMode]); // Only depend on kernelMode

  // Handle graph state updates
  const handleGraphStateChange = (newState) => {
    setGraphState(newState);
    console.log('[DialoguePanel] Graph state updated:', newState);
  };

  return (
    <div className="ayra-section" style={{ flex: 1, minHeight: '200px', display: 'flex', flexDirection: 'column' }}>
      {/* Header with Mode Toggle */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: '12px',
          marginBottom: '12px',
        }}
      >
        <div className="ayra-section-title">Диалог</div>

        {/* Kernel Mode Toggle */}
        <div
          style={{
            display: 'flex',
            gap: '6px',
            background: 'rgba(0, 0, 0, 0.2)',
            padding: '4px',
            borderRadius: '4px',
          }}
        >
          <button
            onClick={() => setKernelMode('classic')}
            style={{
              padding: '6px 12px',
              fontSize: '11px',
              fontWeight: kernelMode === 'classic' ? '600' : '400',
              background: kernelMode === 'classic' ? 'rgba(16, 185, 129, 0.3)' : 'transparent',
              border: `1px solid ${kernelMode === 'classic' ? '#10b981' : 'transparent'}`,
              borderRadius: '3px',
              color: kernelMode === 'classic' ? '#10b981' : '#a0aec0',
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              textTransform: 'uppercase',
              letterSpacing: '0.3px',
            }}
            title="Use classic cognitive core"
          >
            Classic
          </button>

          <button
            onClick={() => {
              console.log('[DialoguePanel] Graph Alpha clicked');
              setKernelMode('graph-alpha');
            }}
            style={{
              padding: '6px 12px',
              fontSize: '11px',
              fontWeight: kernelMode === 'graph-alpha' ? '600' : '400',
              background: kernelMode === 'graph-alpha' ? 'rgba(102, 126, 234, 0.3)' : 'transparent',
              border: `1px solid ${kernelMode === 'graph-alpha' ? '#667eea' : 'transparent'}`,
              borderRadius: '3px',
              color: kernelMode === 'graph-alpha' ? '#667eea' : '#a0aec0',
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              textTransform: 'uppercase',
              letterSpacing: '0.3px',
              zIndex: 1000,
            }}
            title="Use new graph-based reasoning engine (Alpha)"
            data-testid="graph-alpha-btn"
          >
            Graph Alpha
          </button>
        </div>
      </div>

      {/* Classic Mode: Dialogue Display */}
      {kernelMode === 'classic' && (
        <div
          ref={containerRef}
          style={{
            flex: 1,
            display: 'flex',
            flexDirection: 'column',
            gap: '12px',
            overflowY: 'auto',
            paddingRight: '8px',
          }}
        >
          {dialogue.map((item) => (
            <div
              key={item.id}
              style={{
                padding: '12px',
                background:
                  item.speaker === 'AYRA' ? 'rgba(16, 185, 129, 0.1)' : 'rgba(59, 130, 246, 0.1)',
                borderLeft: `3px solid ${item.speaker === 'AYRA' ? '#10b981' : '#3b82f6'}`,
                borderRadius: '6px',
                fontSize: '13px',
                animation: 'slideInUp 0.3s ease-out',
              }}
            >
              <div
                style={{
                  fontSize: '11px',
                  fontWeight: 600,
                  color: '#cbd5e1',
                  textTransform: 'uppercase',
                  marginBottom: '4px',
                }}
              >
                {item.speaker}
              </div>
              <div style={{ color: '#e0e7ff' }}>{item.text}</div>
              <div style={{ fontSize: '10px', color: '#64748b', marginTop: '6px' }}>
                {item.timestamp}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Graph Alpha Mode: Graph Results Panel */}
      {kernelMode === 'graph-alpha' && (
        <div style={{ flex: 1, overflowY: 'auto', paddingRight: '8px' }}>
          {isInitializing ? (
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                minHeight: '200px',
                color: '#a0aec0',
              }}
            >
              <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: '24px', marginBottom: '12px' }}>⏳</div>
                <div>Initializing Graph Engine...</div>
              </div>
            </div>
          ) : (
            <GraphResultsPanel
              state={graphState}
              onStateChange={handleGraphStateChange}
              isLoading={isInitializing}
            />
          )}
        </div>
      )}
    </div>
  );
}
