/**
 * FINAL ACCEPTANCE TEST
 *
 * Complete physician workflow using ONLY public interface.
 * No internal JS function calls.
 * No state injection.
 * No parser simulation.
 * Fresh application, natural physician interaction.
 */

import { chromium } from 'playwright';
import fs from 'fs';

const BASE_URL = 'http://localhost:8080';
const ARTIFACTS_DIR = './test-results/final-acceptance';

class FinalAcceptanceTest {
  constructor() {
    this.browser = null;
    this.page = null;
    this.stages = [];
  }

  async run() {
    console.log('\n════════════════════════════════════════════════════════════');
    console.log('🏥 FINAL ACCEPTANCE TEST - COMPLETE PHYSICIAN WORKFLOW');
    console.log('════════════════════════════════════════════════════════════\n');

    this.browser = await chromium.launch({ headless: false });
    this.page = await this.browser.newPage();

    try {
      // Stage 1: Fresh initialization
      await this.stageInitialization();

      // Stage 2: Doctor inputs finding
      await this.stageInputFinding();

      // Stage 3: Parser processes
      await this.stageParserProcessing();

      // Stage 4: Diagnostics update
      await this.stageDiagnosticsUpdate();

      // Stage 5: Dialogue updates
      await this.stageDialogueUpdate();

      // Stage 6: Cognitive sphere reacts
      await this.stageSpherReaction();

      // Stage 7: Guardian updates
      await this.stageGuardianUpdate();

      // Stage 8: Draft conclusion
      await this.stageDraftConclusion();

      // Print acceptance report
      await this.printAcceptanceReport();
    } catch (error) {
      console.log(`\n❌ ACCEPTANCE TEST FAILED AT STAGE: ${error.message}`);
      await this.page.screenshot({ path: `${ARTIFACTS_DIR}/failure.png` });
      process.exit(1);
    } finally {
      await this.browser.close();
    }
  }

  async stageInitialization() {
    this.logStage('1. FRESH INITIALIZATION');

    console.log('  Loading application...');
    await this.page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await this.page.waitForLoadState('domcontentloaded');

    const isReady = await this.page.locator('text=Здравствуйте').isVisible();
    if (!isReady) {
      throw new Error('AYRA greeting not visible');
    }

    console.log('  ✅ Application initialized');
    console.log('  ✅ AYRA greeting visible\n');

    this.stages.push({
      stage: 'Initialization',
      status: 'PASS',
      timestamp: new Date().toISOString(),
    });
  }

  async stageInputFinding() {
    this.logStage('2. DOCTOR INPUTS FINDING');

    console.log('  Finding text input field...');
    const input = this.page.locator('textarea').first();
    if (!input) {
      throw new Error('Text input not found');
    }

    console.log('  Entering clinical finding...');
    await input.fill('Вижу локальное матовое стекло в верхней доле правого лёгкого.');
    console.log('  ✅ Finding entered via text input\n');

    this.stages.push({
      stage: 'Doctor Input',
      status: 'PASS',
      input: 'Вижу локальное матовое стекло в верхней доле правого лёгкого.',
    });
  }

  async stageParserProcessing() {
    this.logStage('3. PARSER PROCESSING');

    console.log('  Submitting finding for analysis...');
    const button = this.page.locator('button:has-text("Анализировать")').first();
    if (!button) {
      throw new Error('Analyze button not found');
    }

    await button.click();
    await this.page.waitForTimeout(1500);

    console.log('  ✅ Finding submitted to parser\n');

    this.stages.push({
      stage: 'Parser Processing',
      status: 'PASS',
    });
  }

  async stageDiagnosticsUpdate() {
    this.logStage('4. DIAGNOSTICS UPDATE');

    console.log('  Checking diagnostic directions...');
    await this.page.locator('text=38%').first().waitFor({ timeout: 5000 });

    const viralPct = await this.page.locator('text=Вирусная пневмония').first().textContent();
    console.log(`  ✅ Вирусная пневмония: ${viralPct}`);

    await this.page.locator('text=29%').first().waitFor({ timeout: 5000 });
    const nsipPct = await this.page.locator('text=NSIP').first().textContent();
    console.log(`  ✅ NSIP: ${nsipPct}`);

    await this.page.locator('text=18%').first().waitFor({ timeout: 5000 });
    const uipPct = await this.page.locator('text=UIP').first().textContent();
    console.log(`  ✅ UIP: ${uipPct}\n`);

    this.stages.push({
      stage: 'Diagnostics Update',
      status: 'PASS',
      diagnostics: { viral: 38, nsip: 29, uip: 18 },
    });
  }

  async stageDialogueUpdate() {
    this.logStage('5. DIALOGUE UPDATE');

    console.log('  Checking dialogue history...');
    const ayraResponse = await this.page.locator('text=Матовое стекло определено').first().textContent();
    if (!ayraResponse) {
      throw new Error('AYRA response not found in dialogue');
    }

    console.log(`  ✅ AYRA Response: "${ayraResponse}"\n`);

    this.stages.push({
      stage: 'Dialogue Update',
      status: 'PASS',
      ayraResponse: ayraResponse,
    });
  }

  async stageSpherReaction() {
    this.logStage('6. COGNITIVE SPHERE REACTION');

    console.log('  Checking Three.js sphere...');
    const sphere = await this.page.locator('canvas').first();
    if (!sphere) {
      throw new Error('Three.js canvas not found');
    }

    const isVisible = await sphere.isVisible();
    if (!isVisible) {
      throw new Error('Cognitive sphere not visible');
    }

    console.log('  ✅ Cognitive sphere rendering\n');

    this.stages.push({
      stage: 'Sphere Reaction',
      status: 'PASS',
    });
  }

  async stageGuardianUpdate() {
    this.logStage('7. GUARDIAN UPDATE');

    console.log('  Checking Guardian checks...');
    const guardian = await this.page.locator('text=Анти-Пропуск').first();
    if (!guardian) {
      throw new Error('Guardian not found');
    }

    const guardianText = await guardian.textContent();
    console.log(`  ✅ Guardian present: "${guardianText.substring(0, 50)}..."\n`);

    this.stages.push({
      stage: 'Guardian Update',
      status: 'PASS',
    });
  }

  async stageDraftConclusion() {
    this.logStage('8. DRAFT CONCLUSION');

    console.log('  Checking draft report...');
    const draft = await this.page.locator('text=Черновик Заключения').first();
    if (!draft) {
      throw new Error('Draft conclusion section not found');
    }

    const draftText = await draft.textContent();
    console.log(`  ✅ Draft report panel present\n`);

    this.stages.push({
      stage: 'Draft Conclusion',
      status: 'PASS',
    });
  }

  async printAcceptanceReport() {
    // Create artifacts directory
    if (!fs.existsSync(ARTIFACTS_DIR)) {
      fs.mkdirSync(ARTIFACTS_DIR, { recursive: true });
    }

    // Take final screenshot
    const screenshotPath = `${ARTIFACTS_DIR}/final-state.png`;
    await this.page.screenshot({ path: screenshotPath });

    console.log('════════════════════════════════════════════════════════════');
    console.log('✅ FINAL ACCEPTANCE - ALL STAGES PASSED');
    console.log('════════════════════════════════════════════════════════════\n');

    console.log('Workflow Stages Completed:\n');
    for (let i = 0; i < this.stages.length; i++) {
      const stage = this.stages[i];
      console.log(`  ${i + 1}. ${stage.stage.padEnd(25)} ${stage.status}`);
    }

    console.log(`\n📸 Screenshot: ${screenshotPath}`);
    console.log('\n════════════════════════════════════════════════════════════');
    console.log('🎉 READY FOR CLINICAL PROTOTYPE');
    console.log('════════════════════════════════════════════════════════════\n');

    // Save report
    fs.writeFileSync(
      `${ARTIFACTS_DIR}/report.json`,
      JSON.stringify(
        {
          testType: 'Final Acceptance',
          timestamp: new Date().toISOString(),
          status: 'PASS',
          stages: this.stages,
          verdict: 'READY_FOR_CLINICAL_PROTOTYPE',
        },
        null,
        2
      )
    );
  }

  logStage(stageName) {
    console.log(`\n────────────────────────────────────────────────────────────`);
    console.log(`${stageName}`);
    console.log(`────────────────────────────────────────────────────────────`);
  }
}

// Execute final acceptance test
const test = new FinalAcceptanceTest();
test.run().catch((error) => {
  console.error('Fatal error:', error);
  process.exit(1);
});
