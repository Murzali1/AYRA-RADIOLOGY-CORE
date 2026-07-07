import React, { useState, useEffect } from 'react';
import Header from './Header';
import DialoguePanel from './DialoguePanel';
import MicrophoneButton from './MicrophoneButton';
import TextInputPanel from './TextInputPanel';
import DemoButtons from './DemoButtons';

export default function LeftPanel() {
  // AUTO-TEST: Fire diagnosticsUpdate event 2 seconds after mount (for demonstration/testing)
  useEffect(() => {
    const autoTestTimeout = setTimeout(() => {
      console.log('[AUTO-TEST] Firing diagnosticsUpdate with test entities...');
      window.dispatchEvent(new CustomEvent('diagnosticsUpdate', {
        detail: { entities: ['ground_glass', 'right_upper_lobe'] }
      }));
      window.__autoTestFired = true;
      console.log('[AUTO-TEST] Event dispatched');
    }, 2000);
    return () => clearTimeout(autoTestTimeout);
  }, []);

  const [status, setStatus] = useState('ready');
  const [dialogue, setDialogue] = useState([
    {
      id: 1,
      speaker: 'AYRA',
      text: 'Здравствуйте. Я готова помочь с анализом КТ грудной клетки.',
      timestamp: 'сейчас',
    },
  ]);

  const setDiagnostics = (diagnostics) => {
    // This will be passed to update parent state
    window.dispatchEvent(new CustomEvent('diagnosticsUpdate', { detail: diagnostics }));
  };

  return (
    <div className="ayra-left-panel">
      <Header status={status} />
      <DialoguePanel dialogue={dialogue} />
      <MicrophoneButton setStatus={setStatus} setDialogue={setDialogue} setDiagnostics={setDiagnostics} />
      <TextInputPanel setDialogue={setDialogue} />
      <DemoButtons setDialogue={setDialogue} setDiagnostics={setDiagnostics} />

      {/* DIRECT TEST BUTTON - bypass parser, activate labels directly */}
      <button
        id="test-direct-labels"
        onClick={() => {
          console.log('[TEST-DIRECT] Firing test entities...');
          window.dispatchEvent(new CustomEvent('diagnosticsUpdate', {
            detail: { entities: ['ground_glass', 'right_upper_lobe'] }
          }));
        }}
        style={{
          padding: '10px 14px',
          fontSize: '12px',
          background: 'rgba(255, 0, 0, 0.5)',
          border: '2px solid #ff0000',
          borderRadius: '4px',
          color: '#fff',
          cursor: 'pointer',
          marginTop: '8px',
          fontWeight: 'bold',
        }}
      >
        🧪 TEST LABELS (Direct)
      </button>
    </div>
  );
}
