import React, { useState } from 'react';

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

  // All patterns already checked above using the pattern array approach
  // No additional distribution checks needed here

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

  // Convert Set back to Array for return
  const entityArray = Array.from(entities);

  if (entityArray.length === 0) {
    message = 'Повторите находки подробнее.';
  }

  return { entities: entityArray, message };
}

export default function TextInputPanel({ setDialogue }) {
  const [text, setText] = useState('');

  React.useEffect(() => {
    window.__textInputMounted = true;
    window.__textInputAnalyzeCount = 0;
  }, []);

  const handleSubmit = () => {
    if (!text.trim()) return;

    window.__textInputAnalyzeCount = (window.__textInputAnalyzeCount || 0) + 1;
    console.log('[TEXT] Submitting:', text, '(click #' + window.__textInputAnalyzeCount + ')');
    const lower = text.toLowerCase();
    console.log('[TEXT] Lowercase:', lower);
    console.log('[TEXT] Contains уплотнение?', lower.includes('уплотнение'));
    console.log('[TEXT] Contains консолид?', lower.includes('консолид'));

    // Add doctor's input
    setDialogue((prev) => [
      ...prev,
      {
        id: prev.length + 1,
        speaker: 'Doctor',
        text: text,
        timestamp: new Date().toLocaleTimeString(),
      },
    ]);

    // Parse findings
    const result = mockParser(text);
    console.log('[TEXT] Parser result:', result);
    console.log('[TEXT] Entities returned:', result.entities);
    console.log('[TEXT] Entities length:', result.entities.length);
    if (result.entities.length === 0) {
      console.error('[TEXT] ❌ PARSER FAILED: No entities recognized from:', text);
    } else {
      console.log('[TEXT] ✅ Parser recognized:', result.entities.join(', '));
    }
    console.log('[TEXT] Dispatching diagnosticsUpdate with entities:', result.entities);
    window.dispatchEvent(new CustomEvent('diagnosticsUpdate', { detail: result }));
    console.log('[TEXT] diagnosticsUpdate dispatched');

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

    // Clear input
    setText('');
  };

  return (
    <div className="ayra-section">
      <div className="ayra-section-title">Описание находок (text)</div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyPress={(e) => {
            if (e.key === 'Enter' && e.ctrlKey) {
              handleSubmit();
            }
          }}
          placeholder="Введи описание находок (например: матовое стекло в верхней доле)"
          style={{
            padding: '10px',
            borderRadius: '6px',
            border: '1px solid rgba(59, 130, 246, 0.3)',
            background: 'rgba(15, 23, 42, 0.8)',
            color: '#e0e7ff',
            fontFamily: 'monospace',
            fontSize: '12px',
            minHeight: '60px',
            resize: 'none',
          }}
        />
        <button
          onClick={handleSubmit}
          onMouseDown={(e) => {
            console.log('[BUTTON] onMouseDown triggered');
            window.__textInputMouseDown = true;
          }}
          style={{
            padding: '8px 12px',
            fontSize: '12px',
            fontWeight: 600,
            background: 'linear-gradient(90deg, #3b82f6, #06d4ff)',
            color: '#000',
            border: 'none',
            borderRadius: '6px',
            cursor: 'pointer',
            transition: 'opacity 0.2s',
          }}
          onMouseEnter={(e) => (e.target.style.opacity = '0.8')}
          onMouseLeave={(e) => (e.target.style.opacity = '1')}
        >
          Анализировать (Ctrl+Enter)
        </button>
      </div>
    </div>
  );
}
