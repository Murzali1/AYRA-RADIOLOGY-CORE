import React, { useState, useEffect } from 'react';
import Header from './Header';
import DialoguePanel from './DialoguePanel';
import MicrophoneButton from './MicrophoneButton';
import TextInputPanel from './TextInputPanel';
import DemoButtons from './DemoButtons';

export default function LeftPanel() {
  // AUTO-TEST: Fire diagnosticsUpdate event 2 seconds after mount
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

      {/* TEST BUTTON for browser automation */}
      <button
        id="test-dispatch-button"
        onClick={() => {
          console.log('[TEST-BUTTON] Clicked, dispatching event...');
          window.__testButtonClicks = (window.__testButtonClicks || 0) + 1;
          const evt = new CustomEvent('diagnosticsUpdate', {
            detail: { entities: ['ground_glass', 'right_upper_lobe'] }
          });
          console.log('[TEST-BUTTON] Event created:', evt);
          window.dispatchEvent(evt);
          console.log('[TEST-BUTTON] Event dispatched, click count:', window.__testButtonClicks);
        }}
        style={{
          padding: '8px 12px',
          fontSize: '11px',
          background: 'rgba(34, 197, 94, 0.3)',
          border: '1px solid rgba(34, 197, 94, 0.6)',
          borderRadius: '4px',
          color: '#22c55e',
          cursor: 'pointer',
          marginTop: '8px',
        }}
      >
        🔧 Test: Dispatch Event
      </button>
    </div>
  );
}
