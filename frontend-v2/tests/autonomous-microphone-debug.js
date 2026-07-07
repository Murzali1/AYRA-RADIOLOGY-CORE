/**
 * AUTONOMOUS MICROPHONE DEBUG TEST
 *
 * Complete console capture using Playwright.
 * No user interaction needed for DevTools.
 * Traces every step from speech → parser → diagnostics.
 */

import { chromium } from 'playwright';
import fs from 'fs';

const BASE_URL = 'http://localhost:8080';
const REPORT_DIR = './test-results/autonomous-debug';

class AutonomousMicrophoneDebugger {
  constructor() {
    this.browser = null;
    this.page = null;
    this.consoleLogs = [];
    this.customEvents = [];
    this.screenshots = [];
  }

  async run() {
    console.log('\n════════════════════════════════════════════════════════════');
    console.log('🔬 AUTONOMOUS MICROPHONE DEBUG - NO USER INTERVENTION');
    console.log('════════════════════════════════════════════════════════════\n');

    this.browser = await chromium.launch({ headless: false });
    this.page = await this.browser.newPage();

    // Capture ALL console output
    this.page.on('console', (msg) => {
      const text = msg.text();
      const type = msg.type();

      if (
        text.includes('[MIC]') ||
        text.includes('[APP]') ||
        text.includes('[PARSER]') ||
        text.includes('[GRAPH]') ||
        text.includes('[DIAGNOSTICS]')
      ) {
        this.consoleLogs.push({
          timestamp: new Date().toISOString(),
          type: type,
          message: text,
        });
        console.log(`[CAPTURED] ${text}`);
      }
    });

    this.page.on('pageerror', (error) => {
      this.consoleLogs.push({
        timestamp: new Date().toISOString(),
        type: 'error',
        message: `PAGE ERROR: ${error.message}`,
      });
      console.log(`[ERROR] ${error.message}`);
    });

    try {
      // Load application
      console.log('Loading application...\n');
      await this.page.goto(BASE_URL, { waitUntil: 'networkidle' });
      await this.page.waitForLoadState('domcontentloaded');
      console.log('✅ Application loaded\n');

      // Wait for microphone initialization
      console.log('Waiting for microphone to initialize (5 seconds)...\n');
      await this.page.waitForTimeout(5000);

      // Take screenshot before speech
      const beforePath = `${REPORT_DIR}/01-before-speech.png`;
      await this.page.screenshot({ path: beforePath });
      this.screenshots.push(beforePath);
      console.log('Screenshot saved\n');

      // Display waiting message
      console.log('════════════════════════════════════════════════════════════');
      console.log('🎤 BROWSER IS LISTENING FOR MICROPHONE INPUT');
      console.log('════════════════════════════════════════════════════════════');
      console.log('\nPlease speak now:\n');
      console.log('  "Вижу локальное матовое стекло в верхней доле правого лёгкого."\n');
      console.log('Waiting 60 seconds for speech...\n');

      // Wait for speech detection
      let speechDetected = false;
      for (let i = 0; i < 60; i++) {
        // Check if onresult was called
        const onresultCalled = this.consoleLogs.some((log) => log.message.includes('[MIC] EVENT: onresult fired'));

        if (onresultCalled && !speechDetected) {
          speechDetected = true;
          console.log(`✅ onresult fired at ${i}s!\n`);
          break;
        }

        // Check for transcript
        const hasTranscript = this.consoleLogs.some((log) => log.message.includes('[MIC] Final transcript:'));
        if (hasTranscript && !speechDetected) {
          speechDetected = true;
          console.log(`✅ Transcript received at ${i}s!\n`);
          break;
        }

        // Check for diagnostics update
        const hasDiagnostics = this.consoleLogs.some((log) => log.message.includes('[APP] CustomEvent dispatched'));
        if (hasDiagnostics && !speechDetected) {
          speechDetected = true;
          console.log(`✅ Diagnostics update dispatched at ${i}s!\n`);
          break;
        }

        if (i % 10 === 0 && i > 0) {
          console.log(`[${i}s] Waiting for speech...`);
        }

        await this.page.waitForTimeout(1000);
      }

      if (!speechDetected) {
        console.log('⚠️  Speech not detected within 60 seconds\n');
      }

      // Wait for processing
      await this.page.waitForTimeout(2000);

      // Take screenshot after speech
      const afterPath = `${REPORT_DIR}/02-after-speech.png`;
      await this.page.screenshot({ path: afterPath });
      this.screenshots.push(afterPath);

      // Analyze results
      await this.analyzeResults();

    } catch (error) {
      console.log(`\n❌ Test error: ${error.message}`);
    } finally {
      await this.page.waitForTimeout(1000);
      await this.browser.close();
    }
  }

  async analyzeResults() {
    console.log('\n════════════════════════════════════════════════════════════');
    console.log('📊 ANALYSIS OF CAPTURED LOGS');
    console.log('════════════════════════════════════════════════════════════\n');

    // Create report directory
    if (!fs.existsSync(REPORT_DIR)) {
      fs.mkdirSync(REPORT_DIR, { recursive: true });
    }

    // Analyze flow
    const micInitialized = this.consoleLogs.some((l) => l.message.includes('[MIC] initializeRecognition called'));
    const onStartFired = this.consoleLogs.some((l) => l.message.includes('[MIC] EVENT: onstart fired'));
    const speechStartFired = this.consoleLogs.some((l) => l.message.includes('[MIC] EVENT: onspeechstart fired'));
    const speechEndFired = this.consoleLogs.some((l) => l.message.includes('[MIC] EVENT: onspeechend fired'));
    const onResultFired = this.consoleLogs.some((l) => l.message.includes('[MIC] EVENT: onresult fired'));
    const transcriptReceived = this.consoleLogs.find((l) => l.message.includes('[MIC] Final transcript:'));
    const parserCalled = this.consoleLogs.some((l) => l.message.includes('[APP] Calling mockParser'));
    const customEventDispatched = this.consoleLogs.some((l) => l.message.includes('[APP] CustomEvent dispatched'));

    console.log('EVENT FLOW:\n');
    console.log(`1. [MIC] initializeRecognition called: ${micInitialized ? '✅' : '❌'}`);
    console.log(`2. [MIC] EVENT: onstart fired: ${onStartFired ? '✅' : '❌'}`);
    console.log(`3. [MIC] EVENT: onspeechstart fired: ${speechStartFired ? '✅' : '❌'}`);
    console.log(`4. [MIC] EVENT: onspeechend fired: ${speechEndFired ? '✅' : '❌'}`);
    console.log(`5. [MIC] EVENT: onresult fired: ${onResultFired ? '✅' : '❌'}`);
    console.log(`6. [MIC] Final transcript: ${transcriptReceived ? '✅' : '❌'}`);
    console.log(`7. [APP] Calling mockParser: ${parserCalled ? '✅' : '❌'}`);
    console.log(`8. [APP] CustomEvent dispatched: ${customEventDispatched ? '✅' : '❌'}\n`);

    if (transcriptReceived) {
      console.log(`TRANSCRIPT RECEIVED: ${transcriptReceived.message}\n`);
    }

    // Find failure point
    if (!onResultFired) {
      console.log('❌ FAILURE POINT: onresult not firing');
      console.log('   Cause: Web Speech API not invoking onresult handler\n');
    } else if (!transcriptReceived) {
      console.log('❌ FAILURE POINT: No transcript extracted from onresult');
      console.log('   Cause: event.results empty or isFinal=false for all results\n');
    } else if (!parserCalled) {
      console.log('❌ FAILURE POINT: Parser not invoked');
      console.log('   Cause: handleTranscript not called or callback chain broken\n');
    } else if (!customEventDispatched) {
      console.log('❌ FAILURE POINT: CustomEvent not dispatched');
      console.log('   Cause: mockParser ran but CustomEvent dispatch failed\n');
    } else {
      console.log('✅ FULL PIPELINE SUCCESSFUL');
      console.log('   All stages fired: speech → transcript → parser → customEvent\n');
    }

    // Save full report
    const report = {
      timestamp: new Date().toISOString(),
      eventFlow: {
        micInitialized,
        onStartFired,
        speechStartFired,
        speechEndFired,
        onResultFired,
        transcriptReceived: !!transcriptReceived,
        parserCalled,
        customEventDispatched,
      },
      consoleLogs: this.consoleLogs,
      screenshots: this.screenshots,
    };

    fs.writeFileSync(`${REPORT_DIR}/debug-report.json`, JSON.stringify(report, null, 2));
    console.log(`Report saved: ${REPORT_DIR}/debug-report.json`);

    // Print relevant logs
    console.log('\nCAPTURED LOGS:\n');
    for (const log of this.consoleLogs.slice(-20)) {
      console.log(`${log.message}`);
    }

    console.log('\n════════════════════════════════════════════════════════════\n');
  }
}

const debugger_ = new AutonomousMicrophoneDebugger();
debugger_.run().catch(console.error);
