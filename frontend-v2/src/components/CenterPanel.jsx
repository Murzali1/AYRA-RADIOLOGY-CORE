import React, { Suspense, useState } from 'react';
import { Canvas } from '@react-three/fiber';
import CognitiveCore from './CognitiveCore';
import DiagnosticPanel from './DiagnosticPanel';
import DialoguePanel from './DialoguePanel';
import MicrophoneButton from './MicrophoneButton';
import TranscriptDisplay from './TranscriptDisplay';

export default function CenterPanel() {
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
    window.dispatchEvent(new CustomEvent('diagnosticsUpdate', { detail: diagnostics }));
  };

  return (
    <div className="ayra-center-panel">
      <Suspense fallback={<div style={{ position: 'absolute', width: '100%', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'linear-gradient(135deg, #0a0e27 0%, #020617 100%)' }}>
        <span style={{ color: '#94a3b8' }}>Инициализация AYRA...</span>
      </div>}>
        <Canvas
          dpr={[1, 2]}
          gl={{ antialias: true, alpha: false }}
          style={{ width: '100%', height: '100%', position: 'absolute', top: 0, left: 0 }}
        >
          <CognitiveCore />
        </Canvas>
        <DiagnosticPanel />
        <div style={{
          position: 'fixed',
          right: '20px',
          top: '20px',
          width: '380px',
          height: 'calc(100vh - 40px)',
          zIndex: 40,
          background: 'rgba(10, 14, 39, 0.8)',
          border: '1px solid rgba(59, 130, 246, 0.2)',
          borderRadius: '8px',
          padding: '12px',
          overflowY: 'auto'
        }}>
          <DialoguePanel dialogue={dialogue} />
        </div>
        <div style={{
          position: 'fixed',
          bottom: '135px',
          left: '20px',
          zIndex: 50,
          padding: '4px',
          borderRadius: '6px'
        }}>
          <MicrophoneButton setStatus={setStatus} setDialogue={setDialogue} setDiagnostics={setDiagnostics} />
        </div>
        <TranscriptDisplay />
      </Suspense>
    </div>
  );
}
