// AYRA Live Interface - State Management & Living Cognitive Sphere

// Debug logging
window.DEBUG_LOG = [];
window.addDebugLog = function(msg) {
    console.log('[DEBUG]', msg);
    window.DEBUG_LOG.push(new Date().toISOString() + ' ' + msg);
};

window.addDebugLog('App.js loaded');

// ============================================================================
// STATE
// ============================================================================

let sphere = null; // Will hold the LivingCognitiveSphere instance

// Import the sphere module when ready
async function importSphere() {
    try {
        const { LivingCognitiveSphere } = await import('./sphere.js');
        window.LivingCognitiveSphere = LivingCognitiveSphere;
        return LivingCognitiveSphere;
    } catch (e) {
        console.error('Failed to import sphere module:', e);
        return null;
    }
}

const state = {
    findings: {},
    diagnosticDirections: {},
    activeDiagnosisActivations: {},
    nextQuestion: null,
    draftReport: '',
    completeness: 30,
    unknownCritical: ['Плевра', 'Медиастинальные лимфоузлы'],
};

const graphData = {
    nodes: [
        // Findings
        { id: 'ground_glass', label: 'Матовое стекло', type: 'finding', category: 'Находки' },
        { id: 'consolidation', label: 'Консолидация', type: 'finding', category: 'Находки' },
        { id: 'air_bronchogram', label: 'Воздушная бронхограмма', type: 'finding', category: 'Находки' },

        // Syndromes
        { id: 'inflammatory_syndrome', label: 'Inflammatory Syndrome', type: 'syndrome', category: 'Синдромы' },
        { id: 'infectious_syndrome', label: 'Infectious Syndrome', type: 'syndrome', category: 'Синдромы' },

        // Diagnostic directions
        { id: 'OP', label: 'Организующаяся пневмония', type: 'diagnosis', category: 'Диагностические направления' },
        { id: 'viral', label: 'Вирусная пневмония', type: 'diagnosis', category: 'Диагностические направления' },
        { id: 'NSIP', label: 'NSIP', type: 'diagnosis', category: 'Диагностические направления' },
        { id: 'UIP', label: 'UIP', type: 'diagnosis', category: 'Диагностические направления' },
    ],
    edges: [
        { source: 'ground_glass', target: 'inflammatory_syndrome', weight: 0.6 },
        { source: 'ground_glass', target: 'viral', weight: 0.4 },
        { source: 'consolidation', target: 'inflammatory_syndrome', weight: 0.8 },
        { source: 'consolidation', target: 'OP', weight: 0.7 },
        { source: 'consolidation', target: 'infectious_syndrome', weight: 0.5 },
        { source: 'air_bronchogram', target: 'OP', weight: 0.85 },
        { source: 'air_bronchogram', target: 'infectious_syndrome', weight: 0.6 },
        { source: 'inflammatory_syndrome', target: 'OP', weight: 0.75 },
        { source: 'inflammatory_syndrome', target: 'viral', weight: 0.4 },
        { source: 'infectious_syndrome', target: 'OP', weight: 0.65 },
        { source: 'infectious_syndrome', target: 'viral', weight: 0.6 },
    ]
};

// ============================================================================
// DIALOGUE MANAGEMENT
// ============================================================================

function addDialogueItem(speaker, text) {
    const history = document.getElementById('dialogueHistory');
    const item = document.createElement('div');
    item.className = `dialogue-item ${speaker.toLowerCase()}`;
    item.innerHTML = `
        <div class="speaker">${speaker}</div>
        <div class="text">${text}</div>
        <div class="timestamp">только что</div>
    `;
    history.appendChild(item);
    history.scrollTop = history.scrollHeight;
}

function setStatusText(text, className = 'ready') {
    const statusText = document.getElementById('statusText');
    const statusDot = document.getElementById('statusDot');
    statusText.textContent = text;
    statusDot.className = 'status-dot';
    if (className === 'listening') {
        statusDot.style.boxShadow = '0 0 12px #3b82f6';
    } else if (className === 'analyzing') {
        statusDot.style.animation = 'pulse 1s ease-in-out infinite';
    }
}

// ============================================================================
// LIVING COGNITIVE SPHERE
// ============================================================================

async function initializeSphere() {
    const container = document.getElementById('sphereContainer');
    if (!container) {
        console.error('Sphere container not found');
        addActivationLog('Ошибка: контейнер не найден');
        return;
    }

    try {
        // Wait for THREE.js to load
        let attempts = 0;
        while (!window.THREE && attempts < 50) {
            await new Promise(r => setTimeout(r, 100));
            attempts++;
        }
        console.log('THREE.js wait attempts:', attempts, 'THREE loaded:', !!window.THREE);

        if (!window.THREE) {
            throw new Error('THREE.js failed to load from CDN');
        }

        // Import sphere module
        const SphereModule = await importSphere();
        if (!SphereModule) {
            throw new Error('Failed to import sphere module');
        }

        // Create sphere with callback for when nodes crystallize
        sphere = new SphereModule(container, (nodeId) => {
            // Callback when a node finishes crystallizing
            console.log('Node crystallization complete:', nodeId);
        });
        addActivationLog('AYRA инициализирована');
    } catch (error) {
        console.error('Failed to initialize sphere:', error, error.message);
        addActivationLog('Ошибка: ' + (error.message || 'неизвестная ошибка'));
    }
}

// ============================================================================
// FINDING ACTIVATION
// ============================================================================

function activateFinding(findingId, findingLabel) {
    state.findings[findingId] = {
        name: findingLabel,
        active: true,
        timestamp: new Date()
    };

    // Activate node in sphere
    if (sphere) {
        sphere.activateNode(findingId, null);
    }

    // Log
    addActivationLog(`Активирован: ${findingLabel}`);
}

function updateDiagnosticActivation(diagnosisId, activation, reason = '') {
    state.diagnosticDirections[diagnosisId] = activation;
    state.activeDiagnosisActivations[diagnosisId] = {
        activation: activation,
        reason: reason,
        timestamp: new Date()
    };

    // Update UI
    updateDiagnosticDirections();
}

// ============================================================================
// UI UPDATES
// ============================================================================

function updateDiagnosticDirections() {
    console.log('updateDiagnosticDirections() called');
    const container = document.getElementById('diagnosticDirections');
    if (!container) {
        console.log('ERROR: diagnosticDirections container not found!');
        return;
    }
    container.innerHTML = '';

    const diagnoses = Object.entries(state.diagnosticDirections)
        .sort(([, a], [, b]) => b - a);

    console.log('Diagnoses to render:', diagnoses);

    if (diagnoses.length === 0) {
        console.log('No diagnoses in state, showing placeholder');
        container.innerHTML = '<div class="direction-item"><div class="direction-name">Ожидание описания находок...</div><div class="direction-bar"><div class="bar-fill"></div><span class="bar-value">0%</span></div></div>';
        return;
    }

    diagnoses.forEach(([id, activation]) => {
        const nodeData = graphData.nodes.find(n => n.id === id);
        if (!nodeData) {
            console.log('Warning: No node data found for', id);
            return;
        }

        const item = document.createElement('div');
        item.className = 'direction-item';
        item.innerHTML = `
            <div class="direction-name">${nodeData.label}</div>
            <div class="direction-bar">
                <div class="bar-fill" style="width: ${activation * 100}%"></div>
                <span class="bar-value">${Math.round(activation * 100)}%</span>
            </div>
        `;
        container.appendChild(item);
        console.log(`Added ${id} with activation ${activation * 100}%`);
    });
}

function setNextQuestion(question, why) {
    state.nextQuestion = question;

    const container = document.getElementById('nextQuestion');
    container.innerHTML = `
        <div class="question-text">❓ ${question}</div>
        <div class="question-why">${why}</div>
    `;
}

function updateDraftReport(content) {
    state.draftReport = content;
    document.getElementById('draftReport').innerHTML = `<div class="report-content">${content}</div>`;
}

function updateCompleteness(percent) {
    state.completeness = percent;
    const bar = document.getElementById('completenessBar');
    const value = document.getElementById('completenessValue');
    bar.style.width = `${percent}%`;
    value.textContent = `${percent}%`;
}

function addActivationLog(message) {
    const log = document.getElementById('activationLog');
    const item = document.createElement('div');
    item.className = 'log-item';
    item.textContent = message;
    log.insertBefore(item, log.firstChild);
    if (log.children.length > 5) {
        log.removeChild(log.lastChild);
    }
}

// ============================================================================
// DEMO WORKFLOW
// ============================================================================

function runFullDemo() {
    console.log('FULL DEMO STARTED');
    resetStudy();
    addDialogueItem('AYRA', 'Запуск полного демонстрационного сценария...');

    setTimeout(() => simulatePhrase1(), 800);
    setTimeout(() => simulatePhrase2(), 4000);
    setTimeout(() => simulatePhrase3(), 7500);
    setTimeout(() => askWhatMissed(), 11000);

    console.log('Full demo scheduled');
}

function simulatePhrase1() {
    try {
        window.addDebugMessage('SIMULATE PHRASE 1 CALLED');
        window.addDebugLog('=== SIMULATE PHRASE 1 CALLED ===');
        console.log('=== SIMULATE PHRASE 1 STARTED ===');
        addDialogueItem('Врач', 'Вижу локальное матовое стекло в S6 справа, субплеврально.');
        setStatusText('Анализирую...', 'analyzing');
        window.addDebugLog('Dialogue added, waiting for processing...');

        setTimeout(() => {
            try {
                window.addDebugLog('PHRASE 1 PROCESSING');
                console.log('PHRASE 1 PROCESSING - updating diagnostic activation');
                addDialogueItem('AYRA', 'Понял. Матовое стекло зафиксировано. Проверяю связи в графе...');

                activateFinding('ground_glass', 'Матовое стекло');
                window.addDebugLog('Before updateDiagnosticActivation - state:' + JSON.stringify(state.diagnosticDirections));
                console.log('Before updateDiagnosticActivation - state:', state.diagnosticDirections);
                updateDiagnosticActivation('viral', 0.38, 'Вирусная пневмония возможна');
                window.addDebugLog('After viral - state:' + JSON.stringify(state.diagnosticDirections));
                console.log('After viral update - state:', state.diagnosticDirections);
                updateDiagnosticActivation('NSIP', 0.29, 'NSIP в списке дифференциального');
                updateDiagnosticActivation('UIP', 0.18, 'UIP менее вероятен без других признаков');
                window.addDebugLog('Final state:' + JSON.stringify(state.diagnosticDirections));
                console.log('Final state:', state.diagnosticDirections);
                updateCompleteness(35);

                setNextQuestion(
                    'Есть ли консолидация?',
                    'Консолидация повысит вероятность OP и бактериальной пневмонии'
                );

                addActivationLog('Матовое стекло → Viral +0.38');
                addActivationLog('Матовое стекло → NSIP +0.29');

                setStatusText('Готова', 'ready');
                window.addDebugLog('PHRASE 1 COMPLETE');
            } catch (e) {
                window.addDebugLog('ERROR in phrase 1 processing: ' + e.message);
                console.error('Phrase 1 error:', e);
            }
        }, 500);
    } catch (e) {
        window.addDebugLog('ERROR in phrase 1 setup: ' + e.message);
        console.error('Phrase 1 setup error:', e);
    }
}

function simulatePhrase2() {
    addDialogueItem('Врач', 'Есть консолидация.');
    setStatusText('Анализирую...', 'analyzing');

    setTimeout(() => {
        addDialogueItem('AYRA', 'Консолидация отмечена. OP становится приоритетом...');

        activateFinding('consolidation', 'Консолидация');
        updateDiagnosticActivation('OP', 0.72, 'OP - лидирующее направление');
        updateDiagnosticActivation('viral', 0.38, 'Вирусная остается возможной');
        updateDiagnosticActivation('NSIP', 0.29, 'NSIP менее вероятна');
        updateCompleteness(50);

        setNextQuestion(
            'Есть ли воздушная бронхограмма?',
            'Воздушные бронхограммы - ключевой признак OP и бактериальной инфекции'
        );

        addActivationLog('Консолидация → OP +0.72');
        addActivationLog('Синдром: Inflammatory активирован');

        setStatusText('Готова', 'ready');
    }, 500);
}

function simulatePhrase3() {
    addDialogueItem('Врач', 'Есть воздушная бронхограмма.');
    setStatusText('Анализирую...', 'analyzing');

    setTimeout(() => {
        addDialogueItem('AYRA', 'Отлично. Организующаяся пневмония - основной диагноз. Нужно проверить плевру и медиастинальные лимфоузлы.');

        activateFinding('air_bronchogram', 'Воздушная бронхограмма');
        updateDiagnosticActivation('OP', 0.85, 'Организующаяся пневмония - главное направление');
        updateDiagnosticActivation('viral', 0.22, 'Вирусная менее вероятна');
        updateCompleteness(65);

        setNextQuestion(
            'Что я еще мог пропустить?',
            'Плевра и медиастинальные узлы имеют высокий риск пропуска'
        );

        const report = `<strong>Основной диагноз:</strong> Организующаяся пневмония (OP)<br><br>
        <strong>Находки:</strong> Матовое стекло с консолидацией и воздушными бронхограммами в S6 справа.<br><br>
        <strong>Рекомендации:</strong> Проверить наличие плевральных изменений и медиастинальной лимфаденопатии перед финализацией заключения.`;

        updateDraftReport(report);

        addActivationLog('Воздушная бронхограмма → OP +0.85');
        addActivationLog('OP активация достигла 85%');

        setStatusText('Готова', 'ready');
    }, 500);
}

function askWhatMissed() {
    addDialogueItem('Врач', 'Что я мог пропустить?');
    setStatusText('Анализирую...', 'analyzing');

    setTimeout(() => {
        addDialogueItem('AYRA', 'Anti-Miss Guardian выявляет: плевра (не оценена - средний риск), медиастинальные лимфоузлы (не оценены - высокий риск). Рекомендую проверить перед заключением.');
        setStatusText('Готова', 'ready');
    }, 300);
}

function resetStudy() {
    state.findings = {};
    state.diagnosticDirections = {};
    state.activeDiagnosisActivations = {};
    state.nextQuestion = null;
    state.draftReport = '';
    state.completeness = 30;

    // Reset UI
    document.getElementById('diagnosticDirections').innerHTML = '<div class="direction-item"><div class="direction-name">Ожидание описания находок...</div><div class="direction-bar"><div class="bar-fill"></div><span class="bar-value">0%</span></div></div>';
    document.getElementById('nextQuestion').innerHTML = '<div class="question-text">Ожидание описания находок...</div>';
    document.getElementById('draftReport').innerHTML = '<div class="report-placeholder">Заключение обновится по мере анализа...</div>';
    updateCompleteness(30);

    const history = document.getElementById('dialogueHistory');
    history.innerHTML = '<div class="dialogue-item ayra-intro"><div class="speaker">AYRA</div><div class="text">Здравствуйте. Я готова помочь с анализом КТ грудной клетки.</div><div class="timestamp">сейчас</div></div>';

    setStatusText('Готова', 'ready');
}

// ============================================================================
// MICROPHONE BUTTON & SPEECH RECOGNITION
// ============================================================================

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;

if (SpeechRecognition) {
    recognition = new SpeechRecognition();
    recognition.lang = 'ru-RU';
    recognition.continuous = false;
    recognition.interimResults = false;
}

document.getElementById('micButton').addEventListener('click', function() {
    console.log('MIC BUTTON CLICKED');

    if (!recognition) {
        console.log('WEB SPEECH API NOT AVAILABLE');
        addDialogueItem('AYRA', '⚠️ Web Speech API не поддерживается в этом браузере. Используйте Chrome, Edge или Safari.');
        return;
    }

    const statusText = document.getElementById('statusText');

    if (statusText.textContent === 'Готова') {
        console.log('REQUESTING MICROPHONE PERMISSION');
        setStatusText('Слушаю...', 'listening');
        document.getElementById('voiceState').textContent = '🎤 Говорите...';
        addActivationLog('Микрофон активирован...');

        recognition.onstart = function() {
            console.log('SPEECH RECOGNITION STARTED');
            addActivationLog('Распознавание речи начато');
        };

        recognition.onresult = function(event) {
            let transcript = '';
            for (let i = event.resultIndex; i < event.results.length; i++) {
                transcript += event.results[i][0].transcript;
            }
            console.log('SPEECH RESULT:', transcript);
            addDialogueItem('Врач', transcript);
            addActivationLog('Распознано: ' + transcript);

            // Process the speech input
            simulatePhrase1(); // For now, trigger demo workflow
        };

        recognition.onerror = function(event) {
            console.log('MICROPHONE ERROR:', event.error);
            if (event.error === 'no-speech') {
                console.log('NO SPEECH DETECTED');
                addDialogueItem('AYRA', '⚠️ Речь не обнаружена. Попробуйте снова.');
            } else if (event.error === 'network') {
                console.log('NETWORK ERROR');
                addDialogueItem('AYRA', '⚠️ Ошибка сети. Проверьте интернет.');
            } else if (event.error === 'not-allowed') {
                console.log('MIC PERMISSION DENIED');
                addDialogueItem('AYRA', '⚠️ Доступ к микрофону запрещен. Включите в настройках браузера.');
            } else {
                addDialogueItem('AYRA', '⚠️ Ошибка микрофона: ' + event.error);
            }
        };

        recognition.onend = function() {
            console.log('SPEECH RECOGNITION ENDED');
            setStatusText('Готова', 'ready');
            document.getElementById('voiceState').textContent = '';
        };

        try {
            recognition.start();
        } catch (e) {
            console.log('MICROPHONE PERMISSION DENIED');
            addDialogueItem('AYRA', '⚠️ Не удалось запустить микрофон. Проверьте разрешения.');
            setStatusText('Готова', 'ready');
        }
    }
});

// ============================================================================
// INITIALIZATION
// ============================================================================

window.addEventListener('load', function() {
    window.addDebugLog('Window load event');
    try {
        initializeSphere();
        updateDiagnosticDirections();
        window.addDebugLog('Initialization complete');
    } catch (e) {
        window.addDebugLog('ERROR during init: ' + e.message);
        console.error('Init error:', e);
    }
});

// Global error handler
window.addEventListener('error', function(e) {
    window.addDebugLog('ERROR: ' + e.message);
    console.error('Global error:', e);
});

window.addEventListener('resize', function() {
    if (sphere) {
        sphere.onWindowResize();
    }
});

// ============================================================================
// EXPORT TO WINDOW (ES6 Module Scope Fix)
// ============================================================================
// Attach all public functions to window so onclick handlers can access them

(function() {
    console.log('[WINDOW ATTACH] Starting function attachment...');

    try {
        window.simulatePhrase1 = simulatePhrase1;
        window.simulatePhrase2 = simulatePhrase2;
        window.simulatePhrase3 = simulatePhrase3;
        window.askWhatMissed = askWhatMissed;
        window.resetStudy = resetStudy;
        window.runFullDemo = runFullDemo;
        window.activateFinding = activateFinding;
        window.updateDiagnosticActivation = updateDiagnosticActivation;
        window.updateDiagnosticDirections = updateDiagnosticDirections;
        window.initializeSphere = initializeSphere;
        console.log('[WINDOW ATTACH] All functions attached');
    } catch (e) {
        console.error('[WINDOW ATTACH] Error attaching functions:', e);
    }

    // Also attach via addEventListener for buttons
    window.addEventListener('DOMContentLoaded', function() {
        console.log('[BUTTON SETUP] Setting up button event listeners...');

        document.querySelectorAll('[onclick*="simulatePhrase1"]').forEach(btn => {
            console.log('[BUTTON SETUP] Found Phrase 1 button, attaching listener');
            btn.addEventListener('click', function(e) {
                console.log('[BUTTON CLICK] Фраза 1 button clicked!');
                e.preventDefault();
                try {
                    simulatePhrase1();
                    console.log('[BUTTON CLICK] simulatePhrase1() executed');
                } catch (err) {
                    console.error('[BUTTON CLICK] Error executing simulatePhrase1:', err);
                }
            });
        });

        document.querySelectorAll('[onclick*="runFullDemo"]').forEach(btn => {
            console.log('[BUTTON SETUP] Found runFullDemo button, attaching listener');
            btn.addEventListener('click', function(e) {
                console.log('[BUTTON CLICK] runFullDemo button clicked!');
                e.preventDefault();
                try {
                    runFullDemo();
                    console.log('[BUTTON CLICK] runFullDemo() executed');
                } catch (err) {
                    console.error('[BUTTON CLICK] Error executing runFullDemo:', err);
                }
            });
        });
    });

    if (window.addDebugMessage) {
        window.addDebugMessage('Functions attached to window');
    }
})();
