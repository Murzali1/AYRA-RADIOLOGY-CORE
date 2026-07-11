import React, { useState } from 'react';
import Header from './Header';
import DialoguePanel from './DialoguePanel';
import MicrophoneButton from './MicrophoneButton';
import TextInputPanel from './TextInputPanel';

export default function LeftPanel() {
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
    </div>
  );
}
