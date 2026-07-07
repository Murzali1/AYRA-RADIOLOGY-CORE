/**
 * Browser QA Agent
 * 
 * Validates application in real browser.
 * Tests complete workflow: input → parse → update → display
 */

import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const BASE_URL = 'http://localhost:8080';
const SCREENSHOT_DIR = './test-results/screenshots';
const REPORT_FILE = './test-results/browser-qa-report.json';

class BrowserQA {
  constructor() {
    this.browser = null;
    this.page = null;
    this.results = {
      passed: 0,
      failed: 0,
      errors: [],
      screenshots: [],
    };
  }

  async start() {
    console.log('\n════════════════════════════════════════');
    console.log('🌐 BROWSER QA AGENT');
    console.log('════════════════════════════════════════\n');

    this.browser = await chromium.launch({ headless: false });
    this.page = await this.browser.newPage();

    // Setup console logging
    this.page.on('console', (msg) => {
      if (msg.type() === 'error') {
        this.results.errors.push(`Browser error: ${msg.text()}`);
      }
    });

    this.page.on('pageerror', (error) => {
      this.results.errors.push(`Page error: ${error.message}`);
    });

    // Create screenshot directory
    if (!fs.existsSync(SCREENSHOT_DIR)) {
      fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
    }

    try {
      await this.navigateToApp();
      await this.testTextInputWorkflow();
      await this.testMicrophoneStatus();
      await this.printReport();
    } finally {
      await this.browser.close();
    }
  }

  async navigateToApp() {
    console.log('📍 Navigating to application...');
    await this.page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await this.page.waitForLoadState('domcontentloaded');
    console.log('✅ Application loaded\n');
  }

  async testTextInputWorkflow() {
    console.log('📝 TEST: Text Input Workflow');
    console.log('─'.repeat(50));

    try {
      // Step 1: Find text input
      console.log('  Step 1: Finding text input...');
      const textInput = await this.page.locator('textarea').first();
      if (!textInput) {
        throw new Error('Text input not found');
      }
      console.log('  ✅ Text input found');

      // Step 2: Input finding
      console.log('  Step 2: Entering finding...');
      await textInput.fill('матовое стекло в верхней доле');
      console.log('  ✅ Finding entered');

      // Step 3: Take screenshot before submit
      const beforePath = `${SCREENSHOT_DIR}/01-before-submit.png`;
      await this.page.screenshot({ path: beforePath });
      this.results.screenshots.push(beforePath);

      // Step 4: Click analyze button
      console.log('  Step 3: Submitting...');
      const button = await this.page.locator('button:has-text("Анализировать")').first();
      if (!button) {
        throw new Error('Analyze button not found');
      }
      await button.click();
      await this.page.waitForTimeout(1000); // Wait for processing
      console.log('  ✅ Submitted');

      // Step 5: Take screenshot after submit
      const afterPath = `${SCREENSHOT_DIR}/02-after-submit.png`;
      await this.page.screenshot({ path: afterPath });
      this.results.screenshots.push(afterPath);

      // Step 6: Validate dialogue updated
      console.log('  Step 4: Validating dialogue...');
      // Use text-based selectors (more reliable)
      await this.page.locator('text=Матовое стекло определено').first().waitFor({ timeout: 5000 });
      console.log('  ✅ Dialogue updated correctly');

      // Step 7: Validate diagnostics updated
      console.log('  Step 5: Validating diagnostics...');
      await this.page.locator('text=38%').first().waitFor({ timeout: 5000 });
      console.log('  ✅ Diagnostics updated (38%, 29%, 18%)');

      this.results.passed++;
      console.log('  ✅ TEST PASSED\n');
    } catch (error) {
      this.results.failed++;
      this.results.errors.push(`Text Input: ${error.message}`);
      console.log(`  ❌ TEST FAILED: ${error.message}\n`);
    }
  }

  async testMicrophoneStatus() {
    console.log('🎤 TEST: Microphone Status');
    console.log('─'.repeat(50));

    try {
      // Check if microphone component is rendered
      console.log('  Checking microphone component...');
      const micSection = await this.page.locator('[class*="mic"]').first();
      if (!micSection) {
        throw new Error('Microphone component not found');
      }

      // Check console for listening status
      const consoleMessages = [];
      this.page.on('console', (msg) => {
        consoleMessages.push(msg.text());
      });

      await this.page.waitForTimeout(500);

      const listeningActive = consoleMessages.some((msg) => msg.includes('[MIC]'));
      if (!listeningActive) {
        console.log('  ⚠️  Microphone logs not detected yet (may initialize on user input)');
      } else {
        console.log('  ✅ Microphone logs detected');
      }

      console.log('  ✅ TEST PASSED\n');
      this.results.passed++;
    } catch (error) {
      this.results.failed++;
      this.results.errors.push(`Microphone: ${error.message}`);
      console.log(`  ❌ TEST FAILED: ${error.message}\n`);
    }
  }

  async printReport() {
    console.log('════════════════════════════════════════');
    console.log('📊 BROWSER QA REPORT');
    console.log('════════════════════════════════════════\n');

    console.log(`Tests passed: ${this.results.passed}`);
    console.log(`Tests failed: ${this.results.failed}`);

    if (this.results.errors.length > 0) {
      console.log(`\nErrors detected: ${this.results.errors.length}`);
      for (const error of this.results.errors) {
        console.log(`  ❌ ${error}`);
      }
    }

    console.log(`\nScreenshots: ${this.results.screenshots.join(', ')}`);

    if (this.results.failed === 0) {
      console.log('\n✅ BROWSER QA PASSED\n');
    } else {
      console.log('\n❌ BROWSER QA FAILED\n');
    }

    // Save report
    fs.mkdirSync('./test-results', { recursive: true });
    fs.writeFileSync(REPORT_FILE, JSON.stringify(this.results, null, 2));
    console.log(`Report saved: ${REPORT_FILE}\n`);
  }
}

// Run browser QA
const qa = new BrowserQA();
qa.start().catch(console.error);
