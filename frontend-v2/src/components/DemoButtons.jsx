import React from 'react';

const phrases = [
  { id: 'phrase1', label: 'Фраза 1: Матовое стекло', text: 'В верхней доле правого легкого определяется участок матового стекла' },
  { id: 'phrase2', label: 'Фраза 2: Консолидация', text: 'Определяется консолидация в нижней доле правого легкого' },
  { id: 'phrase3', label: 'Фраза 3: Воздушная бронхограмма', text: 'Виден воздушный бронхограмм в центре консолидации' },
];

// Mock parser for demonstration - matches TextInputPanel/MicrophoneButton format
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
  ];

  // Check each pattern
  for (const pattern of patterns) {
    const found = pattern.keywords.filter(kw => lower.includes(kw));
    if (found.length > 0) {
      entities.add(pattern.entity);
    }
  }

  // LOCATIONS (Shell 4) - check for right/left + lobe type
  // Right side: matches "право" in any case (правого, правой, справа, право...)
  if (lower.includes('право') || lower.includes('справа')) {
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

  // Left side: matches "лев" in any case (левого, левой, слева, лева...)
  if (lower.includes('лев') || lower.includes('слева')) {
    if (lower.includes('верхн') || lower.includes('верх')) {
      entities.add('left_upper_lobe');
    }
    if (lower.includes('нижн') || lower.includes('низ')) {
      entities.add('left_lower_lobe');
    }
  }

  const entityArray = Array.from(entities);

  if (entityArray.length === 0) {
    message = 'Повторите находки подробнее.';
  }

  return { entities: entityArray, message };
}

export default function DemoButtons({ setDialogue, setDiagnostics }) {
  React.useEffect(() => {
    window.__demoButtonsMounted = true;
    window.__demoButtonsClickCount = 0;
    console.log('[DEMO] DemoButtons mounted');
  }, []);

  const handlePhrase = async (text) => {
    window.__demoButtonsClickCount = (window.__demoButtonsClickCount || 0) + 1;
    console.log('[DEMO] Phrase:', text, '(click #' + window.__demoButtonsClickCount + ')');
    // Store that handlePhrase was called
    window.__lastDemoPhraseText = text;
    window.__lastDemoPhraseTime = Date.now();

    // Add to dialogue
    setDialogue((prev) => [
      ...prev,
      {
        id: prev.length + 1,
        speaker: 'Doctor',
        text,
        timestamp: new Date().toLocaleTimeString(),
      },
    ]);

    // Parse with mock
    try {
      console.log('[PARSER] Extracting findings...');
      const result = mockParser(text);
      console.log('[PARSER] Result:', result);
      console.log('[PARSER] Entities:', result.entities);

      // Dispatch diagnosticsUpdate with entities
      console.log('[PARSER] Dispatching diagnosticsUpdate with entities:', result.entities);
      console.log('[PARSER] Event detail:', result);
      const event = new CustomEvent('diagnosticsUpdate', { detail: result });
      console.log('[PARSER] About to dispatch event:', event);
      window.dispatchEvent(event);
      console.log('[PARSER] diagnosticsUpdate dispatched successfully');

      // Add AYRA response
      setDialogue((prev) => [
        ...prev,
        {
          id: prev.length + 1,
          speaker: 'AYRA',
          text: result.message,
          timestamp: new Date().toLocaleTimeString(),
        },
      ]);
    } catch (e) {
      console.log('[PARSER] Error:', e.message);
    }
  };

  return (
    <div className="ayra-section">
      <div className="ayra-section-title">Demo Сценарии</div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        {phrases.map((phrase) => (
          <button
            key={phrase.id}
            onClick={(e) => {
              console.log('[DEMO] Button clicked:', e);
              window.__lastButtonClickEvent = Date.now();
              handlePhrase(phrase.text);
            }}
            style={{
              padding: '8px 12px',
              fontSize: '11px',
              textAlign: 'left',
            }}
          >
            {phrase.label}
          </button>
        ))}
      </div>
    </div>
  );
}
