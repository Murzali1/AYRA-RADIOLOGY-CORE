import React, { useState, useEffect } from 'react';

// Parse clinical findings and extract ALL recognized entities
// Parse clinical findings and extract ALL recognized entities (synced with MicrophoneButton)
function mockParser(text) {
  const lower = text.toLowerCase();
  const entities = new Set(); // Use Set to avoid duplicates
  let message = 'Находки проанализированы.';

  // Define all recognition patterns
  const patterns = [
    // FINDINGS (Shell 1)
    { keywords: ['матов', 'стекл'], entity: 'ground_glass' },
    { keywords: ['консолид', 'уплотнен', 'плотнос', 'плотнен'], entity: 'consolidation' },
    { keywords: ['бронхо', 'бронхограмм'], entity: 'air_bronchogram' },
    { keywords: ['ретикул', 'сетча'], entity: 'reticulation' },
    { keywords: ['сотовы', 'медовы'], entity: 'honeycombing' },
    { keywords: ['узел', 'узли'], entity: 'nodules' },
    { keywords: ['выпот', 'плевр'], entity: 'pleural_effusion' },
    { keywords: ['тракц', 'бронхоэктаз'], entity: 'traction_bronchiectasis' },
    { keywords: ['кавит', 'полост'], entity: 'cavitation' },
    { keywords: ['ореол', 'halo'], entity: 'halo_sign' },
    { keywords: ['воздуш', 'ловушк'], entity: 'air_trapping', requireAll: true },
    { keywords: ['архитект', 'искажен'], entity: 'architectural_distortion' },
    { keywords: ['эмфизем'], entity: 'emphysema' },
    { keywords: ['дерев', 'почк'], entity: 'tree_in_bud', requireAll: true },

    // DISTRIBUTION (Shell 3)
    { keywords: ['двух', 'двусторон'], entity: 'bilateral_process' },
    { keywords: ['одностор'], entity: 'unilateral_process' },
    { keywords: ['фокаль', 'локаль', 'очаг'], entity: 'focal_process' },
    { keywords: ['пятнист'], entity: 'patchy_process' },
    { keywords: ['диффуз'], entity: 'diffuse_process' },
    { keywords: ['симметр'], entity: 'symmetric_distribution' },
    { keywords: ['асимметр'], entity: 'asymmetric_distribution' },
    { keywords: ['базал', 'нижн', 'база'], entity: 'basal_predominance' },
    { keywords: ['верхушк', 'верхн', 'апиш'], entity: 'upper_predominance' },
    { keywords: ['субплевр', 'периферич'], entity: 'subpleural_distribution' },
    { keywords: ['перибронхо', 'центральн'], entity: 'peribronchovascular_distribution' },
    { keywords: ['центр', 'центриал', 'лобул', 'дольк'], entity: 'centrilobular_distribution', requireAll: true },

    // SEVERITY (Shell 3)
    { keywords: ['легк'], entity: 'severity_mild' },
    { keywords: ['умерен'], entity: 'severity_moderate' },
    { keywords: ['тяжел'], entity: 'severity_severe' },
  ];

  // Check each pattern
  for (const pattern of patterns) {
    const found = pattern.keywords.filter(kw => lower.includes(kw));

    if (pattern.requireAll) {
      // All keywords must be present
      if (found.length === pattern.keywords.length) {
        entities.add(pattern.entity);
      }
    } else {
      // At least one keyword must be present
      if (found.length > 0) {
        entities.add(pattern.entity);
      }
    }
  }

  // LOCATIONS (Shell 4) - check for right/left + lobe type
  if (lower.includes('правой') || lower.includes('справа') || lower.includes('права')) {
    if (lower.includes('верхн') || lower.includes('верх')) {
      entities.add('right_upper_lobe');
    }
    if (lower.includes('нижн') || lower.includes('низ')) {
      entities.add('right_lower_lobe');
    }
    if (lower.includes('сред') || lower.includes('средн')) {
      entities.add('right_middle_lobe');
    }
  }

  if (lower.includes('левой') || lower.includes('слева') || lower.includes('лева')) {
    if (lower.includes('верхн') || lower.includes('верх')) {
      entities.add('left_upper_lobe');
    }
    if (lower.includes('нижн') || lower.includes('низ')) {
      entities.add('left_lower_lobe');
    }
  }

  // Convert Set back to Array for return
  const entityArray = Array.from(entities);

  if (entityArray.length === 0) {
    message = 'Повторите находки подробнее.';
  }

  return { entities: entityArray, message };
}

const recognitionInstanceRef = React.createRef();
let recognitionStarted = false;

function initializeRecognition(setIsListening, setDialogue) {
  console.log('[MIC] initializeRecognition called. Active:', recognitionStarted, 'Ref:', !!recognitionInstanceRef.current);

  if (recognitionStarted || recognitionInstanceRef.current) {
    console.log('[MIC] SKIPPING: already active');
    return;
  }

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    console.log('[MIC] FATAL: Speech Recognition API not available');
    return;
  }

  console.log('[MIC] Creating new recognition instance');
  const recognition = new SpeechRecognition();

  console.log('[MIC] Setting configuration');
  recognition.lang = 'ru-RU';
  recognition.continuous = true; // Allow longer speech
  recognition.interimResults = true; // Capture interim results
  recognition.maxAlternatives = 1;
  recognition.maxDuration = 60000; // 60 seconds max duration

  console.log('[MIC] Attaching onstart handler');
  recognition.onstart = () => {
    console.log('[MIC] EVENT: onstart fired');
    setIsListening(true);
  };

  console.log('[MIC] Attaching onspeechstart handler');
  recognition.onspeechstart = () => {
    console.log('[MIC] EVENT: onspeechstart fired');
  };

  console.log('[MIC] Attaching onspeechend handler');
  let silenceTimeout;
  recognition.onspeechend = () => {
    console.log('[MIC] EVENT: onspeechend fired - auto-stopping after 6s silence');
    // Auto-stop after 6 seconds of silence (allow time for doctor to think)
    silenceTimeout = setTimeout(() => {
      console.log('[MIC] Silence timeout - stopping recognition');
      recognition.stop();
    }, 6000);
  };

  console.log('[MIC] Attaching onresult handler');
  recognition.onresult = (event) => {
    console.log('[MIC] EVENT: onresult fired');
    console.log('[MIC] onresult details - resultIndex:', event.resultIndex, 'results.length:', event.results.length);

    let finalTranscript = '';
    let interimTranscript = '';

    for (let i = event.resultIndex; i < event.results.length; i++) {
      const transcript = event.results[i][0].transcript;
      const confidence = event.results[i][0].confidence;
      const isFinal = event.results[i].isFinal;

      console.log(`[MIC] Result[${i}]: "${transcript}" (confidence: ${confidence.toFixed(2)}, final: ${isFinal})`);

      if (isFinal) {
        finalTranscript += transcript + ' ';
      } else {
        interimTranscript += transcript;
      }
    }

    console.log('[MIC] Final transcript:', JSON.stringify(finalTranscript.trim()));
    console.log('[MIC] Interim transcript:', JSON.stringify(interimTranscript));

    const cleaned = finalTranscript.trim();
    if (!cleaned) {
      console.log('[MIC] onresult: transcript empty, returning');
      return;
    }

    console.log('[MIC] onresult: calling handleTranscript with:', JSON.stringify(cleaned));
    handleTranscript(cleaned, setDialogue);
  };

  console.log('[MIC] Attaching onerror handler');
  recognition.onerror = (event) => {
    console.log('[MIC] EVENT: onerror -', event.error);
    if (silenceTimeout) {
      clearTimeout(silenceTimeout);
    }
    setIsListening(false);
  };

  console.log('[MIC] Attaching onend handler');
  recognition.onend = () => {
    console.log('[MIC] EVENT: onend fired');
    if (silenceTimeout) {
      clearTimeout(silenceTimeout);
    }
    recognitionStarted = false;
    setIsListening(false);

    setTimeout(() => {
      console.log('[MIC] onend: restarting after 500ms');
      initializeRecognition(setIsListening, setDialogue);
    }, 500);
  };

  recognitionInstanceRef.current = recognition;
  recognitionStarted = true;

  console.log('[MIC] Calling recognition.start()');
  try {
    recognition.start();
    console.log('[MIC] recognition.start() succeeded');
  } catch (e) {
    console.log('[MIC] FATAL: recognition.start() error:', e.message);
    recognitionStarted = false;
    recognitionInstanceRef.current = null;
  }
}

function handleTranscript(transcript, setDialogue) {
  console.log('[APP] handleTranscript received:', JSON.stringify(transcript));

  console.log('[APP] Adding doctor message to dialogue');
  setDialogue((prev) => [
    ...prev,
    {
      id: prev.length + 1,
      speaker: 'Doctor',
      text: transcript,
      timestamp: new Date().toLocaleTimeString(),
    },
  ]);

  console.log('[APP] Calling mockParser');
  const result = mockParser(transcript);
  console.log('[PARSER] mockParser returned:', JSON.stringify(result));

  console.log('[APP] Dispatching diagnosticsUpdate CustomEvent');
  window.dispatchEvent(new CustomEvent('diagnosticsUpdate', { detail: result }));
  console.log('[APP] CustomEvent dispatched with:', JSON.stringify(result));

  console.log('[APP] Adding AYRA response to dialogue');
  setDialogue((prev) => [
    ...prev,
    {
      id: prev.length + 1,
      speaker: 'AYRA',
      text: result.message,
      timestamp: new Date().toLocaleTimeString(),
    },
  ]);

  console.log('[APP] handleTranscript complete');
}

export default function MicrophoneButton({ setStatus, setDialogue, setDiagnostics }) {
  const [isListening, setIsListening] = useState(false);

  useEffect(() => {
    initializeRecognition(setIsListening, setDialogue);

    return () => {
      // NO CLEANUP - let recognition run forever
    };
  }, []);

  return (
    <div className="ayra-section">
      <div className="ayra-section-title">Голос</div>
      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          gap: '8px',
          padding: '12px',
          background: isListening ? 'rgba(34, 197, 94, 0.1)' : 'rgba(59, 130, 246, 0.1)',
          border: `2px solid ${isListening ? '#22c55e' : '#3b82f6'}`,
          borderRadius: '8px',
          transition: 'all 0.3s ease',
        }}
      >
        <span style={{ fontSize: '28px', animation: isListening ? 'pulse 1s infinite' : 'none' }}>
          🎤
        </span>
        <span style={{ fontSize: '11px', fontWeight: 600, color: '#e0e7ff' }}>
          {isListening ? '● Слушаю' : '○ Готова'}
        </span>
      </div>
    </div>
  );
}
