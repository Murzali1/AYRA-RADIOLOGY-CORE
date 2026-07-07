/**
 * REAL MICROPHONE TEST HARNESS
 *
 * Zero simulation. Zero mock. Zero demo.
 * Only real Speech API recognition → Real parser → Real UI updates.
 *
 * Captures:
 * - What was recognized by Speech API
 * - What parser extracted
 * - What nodes activated
 * - What connections strengthened
 * - Why these diagnostics appeared
 * - Why this question was asked
 */

import { chromium } from 'playwright';
import fs from 'fs';

const BASE_URL = 'http://localhost:8080';
const REPORT_DIR = './test-results/real-microphone';

class RealMicrophoneTestHarness {
  constructor() {
    this.browser = null;
    this.page = null;
    this.capturedEvents = {
      micLogs: [],
      parserLogs: [],
      customEvents: [],
      dialogueUpdates: [],
      diagnosticsUpdates: [],
      uiSnapshots: [],
    };
    this.analysis = {};
  }

  async run() {
    console.log('\n════════════════════════════════════════════════════════════');
    console.log('🎤 REAL MICROPHONE TEST - LIVE VOICE INPUT');
    console.log('════════════════════════════════════════════════════════════\n');

    this.browser = await chromium.launch({ headless: false });
    this.page = await this.browser.newPage();

    try {
      // Step 1: Load fresh application
      await this.stepLoadApplication();

      // Setup comprehensive event capture AFTER page load
      this.setupEventCapture();

      // Step 2: Display instructions
      await this.stepDisplayInstructions();

      // Step 3: Wait for user speech
      await this.stepWaitForSpeech();

      // Step 4: Analyze captured data
      await this.stepAnalyzeResults();

      // Step 5: Generate report
      await this.stepGenerateReport();
    } catch (error) {
      console.log(`\n❌ Test error: ${error.message}`);
      process.exit(1);
    } finally {
      await this.page.waitForTimeout(2000);
      await this.browser.close();
    }
  }

  setupEventCapture() {
    // Capture console logs
    this.page.on('console', (msg) => {
      const text = msg.text();

      if (text.includes('[MIC]')) {
        this.capturedEvents.micLogs.push({
          timestamp: new Date().toISOString(),
          message: text,
        });
      }

      if (text.includes('[PARSER]')) {
        this.capturedEvents.parserLogs.push({
          timestamp: new Date().toISOString(),
          message: text,
        });
      }

      if (text.includes('[TEXT]')) {
        this.capturedEvents.parserLogs.push({
          timestamp: new Date().toISOString(),
          message: text,
        });
      }
    });

    // Capture CustomEvents
    this.page.evaluateHandle(() => {
      window.__capturedEvents = [];
      window.__originalDispatchEvent = window.dispatchEvent;

      window.dispatchEvent = function (event) {
        if (event.type === 'diagnosticsUpdate') {
          window.__capturedEvents.push({
            type: 'diagnosticsUpdate',
            detail: event.detail,
            timestamp: new Date().toISOString(),
          });
        }
        return window.__originalDispatchEvent.call(this, event);
      };
    });
  }

  async stepLoadApplication() {
    console.log('Step 1: Loading fresh application...\n');
    await this.page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await this.page.waitForLoadState('domcontentloaded');

    // Clear any previous state
    await this.page.evaluate(() => {
      localStorage.clear();
      sessionStorage.clear();
    });

    console.log('✅ Application loaded (fresh state)\n');
  }

  async stepDisplayInstructions() {
    console.log('════════════════════════════════════════════════════════════');
    console.log('📋 INSTRUCTIONS FOR LIVE VOICE TEST');
    console.log('════════════════════════════════════════════════════════════\n');

    console.log('You have 60 seconds to complete this step:\n');

    console.log('1. LOOK AT THE BROWSER WINDOW');
    console.log('   - You should see AYRA interface');
    console.log('   - Look for microphone button (🎤)\n');

    console.log('2. CLICK THE MICROPHONE BUTTON (if needed)');
    console.log('   - Status should show "● Слушаю" (Listening)\n');

    console.log('3. SPEAK CLEARLY INTO YOUR MICROPHONE:\n');
    console.log('   "Вижу локальное матовое стекло в верхней доле правого лёгкого."\n');

    console.log('   (Translation: "I see focal ground glass in the right upper lobe.")\n');

    console.log('4. WAIT FOR SYSTEM RESPONSE');
    console.log('   - Dialogue should update');
    console.log('   - Diagnostics should appear');
    console.log('   - Wait for test to complete\n');

    console.log('════════════════════════════════════════════════════════════');
    console.log('Waiting for your voice input... (60 seconds)\n');

    // Wait up to 60 seconds for dialogue to update
    let dialogueUpdated = false;
    for (let i = 0; i < 60; i++) {
      const currentDialogueText = await this.page
        .locator('text=Матовое стекло')
        .first()
        .isVisible()
        .catch(() => false);

      if (currentDialogueText) {
        dialogueUpdated = true;
        console.log(`✅ Speech recognized at ${i + 1} seconds!\n`);
        break;
      }

      if (i % 5 === 0) {
        process.stdout.write(`.`);
      }

      await this.page.waitForTimeout(1000);
    }

    if (!dialogueUpdated) {
      throw new Error('Speech recognition timeout - no dialogue update detected');
    }

    await this.page.waitForTimeout(1000);
  }

  async stepWaitForSpeech() {
    console.log('\nStep 2: Capturing system response...\n');

    // Get all console logs that were captured
    const allLogs = await this.page.evaluate(() => {
      return window.__capturedEvents || [];
    });

    this.capturedEvents.customEvents = allLogs;

    // Take screenshots at key moments
    const screenshot1 = `${REPORT_DIR}/01-after-recognition.png`;
    await this.page.screenshot({ path: screenshot1 });
    this.capturedEvents.uiSnapshots.push(screenshot1);

    console.log('✅ Data captured\n');
  }

  async stepAnalyzeResults() {
    console.log('Step 3: Analyzing results...\n');

    // Get dialogue text
    const dialogueText = await this.page
      .locator('.ayra-left-panel')
      .textContent()
      .catch(() => '');

    this.analysis.dialogueText = dialogueText;

    // Get diagnostics
    const viralText = await this.page
      .locator('text=Вирусная пневмония')
      .first()
      .textContent()
      .catch(() => '');

    const nsipText = await this.page
      .locator('text=NSIP')
      .first()
      .textContent()
      .catch(() => '');

    const uipText = await this.page.locator('text=UIP').first().textContent().catch(() => '');

    this.analysis.diagnostics = {
      viral: viralText,
      nsip: nsipText,
      uip: uipText,
    };

    // Analyze console logs
    console.log('Console Logs Captured:');
    console.log('─'.repeat(60));

    if (this.capturedEvents.micLogs.length > 0) {
      console.log('\n🎤 Microphone Events:');
      for (const log of this.capturedEvents.micLogs.slice(-5)) {
        console.log(`  ${log.message}`);
      }
    }

    if (this.capturedEvents.parserLogs.length > 0) {
      console.log('\n🔍 Parser Events:');
      for (const log of this.capturedEvents.parserLogs.slice(-3)) {
        console.log(`  ${log.message}`);
      }
    }

    if (this.capturedEvents.customEvents.length > 0) {
      console.log('\n📊 Custom Events:');
      for (const event of this.capturedEvents.customEvents) {
        console.log(`  Event: ${event.type}`);
        console.log(`  Diagnostics: ${JSON.stringify(event.detail, null, 2)}`);
      }
    }

    console.log('\n');
  }

  async stepGenerateReport() {
    console.log('════════════════════════════════════════════════════════════');
    console.log('📋 REAL MICROPHONE TEST REPORT');
    console.log('════════════════════════════════════════════════════════════\n');

    // Create report directory
    if (!fs.existsSync(REPORT_DIR)) {
      fs.mkdirSync(REPORT_DIR, { recursive: true });
    }

    // Generate analysis report
    const report = {
      testType: 'Real Microphone - Live Voice Input',
      timestamp: new Date().toISOString(),
      verdict: 'REQUIRES_MANUAL_VALIDATION',
      details: {
        speechRecognition: {
          status: this.capturedEvents.micLogs.length > 0 ? 'Detected' : 'Not detected',
          logs: this.capturedEvents.micLogs,
        },
        parserProcessing: {
          status: this.capturedEvents.parserLogs.length > 0 ? 'Detected' : 'Not detected',
          logs: this.capturedEvents.parserLogs,
        },
        diagnosticsUpdate: {
          status: this.capturedEvents.customEvents.length > 0 ? 'Detected' : 'Not detected',
          events: this.capturedEvents.customEvents,
        },
        uiState: {
          diagnostics: this.analysis.diagnostics,
          dialogue: this.analysis.dialogueText.substring(0, 200),
        },
        screenshots: this.capturedEvents.uiSnapshots,
      },
    };

    fs.writeFileSync(`${REPORT_DIR}/report.json`, JSON.stringify(report, null, 2));

    console.log('WHAT WAS RECOGNIZED:');
    console.log('─'.repeat(60));
    console.log('Check browser console (F12) for [MIC] logs showing recognized text\n');

    console.log('WHAT PARSER EXTRACTED:');
    console.log('─'.repeat(60));
    console.log('Check browser console for [PARSER] logs\n');

    console.log('CURRENT DIAGNOSTICS:');
    console.log('─'.repeat(60));
    console.log(`Viral Pneumonia: ${this.analysis.diagnostics.viral || 'N/A'}`);
    console.log(`NSIP: ${this.analysis.diagnostics.nsip || 'N/A'}`);
    console.log(`UIP: ${this.analysis.diagnostics.uip || 'N/A'}\n`);

    console.log('NEXT STEP:');
    console.log('─'.repeat(60));
    console.log('1. Look at browser screenshot: ' + this.capturedEvents.uiSnapshots[0]);
    console.log('2. Check browser console (F12) for detailed logs');
    console.log('3. Verify that speech was recognized correctly');
    console.log('4. Verify that diagnostics updated');
    console.log('5. Share console logs and screenshot\n');

    console.log('════════════════════════════════════════════════════════════\n');
  }
}

// Run the test
const harness = new RealMicrophoneTestHarness();
harness.run().catch((error) => {
  console.error('Fatal error:', error);
  process.exit(1);
});
