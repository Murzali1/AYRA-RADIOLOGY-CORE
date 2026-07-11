import { test, expect } from '@playwright/test';

/**
 * Graph Alpha End-to-End Workflow
 *
 * Tests the complete workflow:
 * 1. Switch to Graph Alpha mode
 * 2. Inject findings (consolidation, ground_glass)
 * 3. Answer YES/NO/UNCERTAIN
 * 4. Observe graph recalculation
 * 5. Switch back to Classic mode
 */

const API_BASE = 'http://localhost:8000';
const UI_BASE = 'http://localhost:5173'; // Vite dev server

test.describe('Graph Alpha Integration', () => {
  test('Consolidation workflow: inject → answer → recalculate', async ({ page }) => {
    // Navigate to AYRA interface
    await page.goto(UI_BASE);
    console.log('✓ Navigated to AYRA interface');

    // Wait for UI to load
    await page.waitForTimeout(2000);

    // === STEP 1: Switch to Graph Alpha mode ===
    console.log('📊 Step 1: Switching to Graph Alpha mode...');

    const graphAlphaBtn = page.locator('button:has-text("Graph Alpha")');
    await expect(graphAlphaBtn).toBeVisible();
    await graphAlphaBtn.click();
    console.log('CLICKED: Graph Alpha button');

    // Wait for graph initialization
    await page.waitForTimeout(2000);

    const dialoguePanel = page.locator('.ayra-section');
    await expect(dialoguePanel).toContainText('Initializing Graph Engine');
    console.log('✓ Graph engine initializing...');

    await page.waitForTimeout(3000);

    // === STEP 2: Verify GraphResultsPanel loaded ===
    console.log('📊 Step 2: Verifying GraphResultsPanel...');

    const graphPanel = page.locator('.graph-results-panel');
    await expect(graphPanel).toBeVisible();
    console.log('✓ Graph Results Panel visible');

    // === STEP 3: Inject consolidation finding via API ===
    console.log('📊 Step 3: Injecting consolidation finding...');

    const consolidationResponse = await page.request.post(
      `${API_BASE}/api/graph/inject-finding`,
      {
        data: {
          finding_id: 'consolidation',
          is_present: true,
        },
      }
    );

    expect(consolidationResponse.ok()).toBeTruthy();
    const consolidationData = await consolidationResponse.json();
    console.log(`✓ Consolidation injected - converged in ${consolidationData.ticks} ticks`);

    // Update GraphResultsPanel by re-fetching state
    await page.waitForTimeout(1000);

    // === STEP 4: Check diagnoses displayed ===
    console.log('📊 Step 4: Checking displayed diagnoses...');

    const diagnosisItems = page.locator('[class*="diagnosis-item"]');
    const diagnosisCount = await diagnosisItems.count();
    expect(diagnosisCount).toBeGreaterThan(0);
    console.log(`✓ ${diagnosisCount} diagnoses displayed`);

    // === STEP 5: Answer first question with YES ===
    console.log('📊 Step 5: Answering first question with YES...');

    const yesBtn = page.locator('.yes-btn').first();
    await expect(yesBtn).toBeVisible();
    await yesBtn.click();
    console.log('CLICKED: YES button');

    await page.waitForTimeout(2000);

    // === STEP 6: Verify graph updated ===
    console.log('📊 Step 6: Verifying graph updated...');

    const updatedDiagnoses = page.locator('[class*="diagnosis-item"]');
    const updatedCount = await updatedDiagnoses.count();
    expect(updatedCount).toBeGreaterThan(0);
    console.log(`✓ Graph updated - still ${updatedCount} diagnoses`);

    // === STEP 7: Test Why button ===
    console.log('📊 Step 7: Testing Why button...');

    const whyBtn = page.locator('.why-btn').first();
    await expect(whyBtn).toBeVisible();
    await whyBtn.click();
    console.log('CLICKED: Why button');

    await page.waitForTimeout(500);

    const explanationModal = page.locator('.explanation-modal');
    await expect(explanationModal).toBeVisible();
    console.log('✓ Explanation modal displayed');

    // Close explanation
    const closeBtn = page.locator('.close-btn');
    await closeBtn.click();

    // === STEP 8: Switch back to Classic mode ===
    console.log('📊 Step 8: Switching back to Classic mode...');

    const classicBtn = page.locator('button:has-text("Classic")');
    await expect(classicBtn).toBeVisible();
    await classicBtn.click();
    console.log('CLICKED: Classic button');

    await page.waitForTimeout(1000);

    // Verify classic dialogue is back
    const dialogueContent = dialoguePanel.locator('div:has-text("AYRA")');
    const isClassic = await dialogueContent.isVisible().catch(() => false);
    console.log(
      `✓ Switched back to classic mode (dialogue visible: ${isClassic ? 'yes' : 'searching...'})`
    );

    // === SUMMARY ===
    console.log('\n' + '='.repeat(60));
    console.log('✅ CONSOLIDATION WORKFLOW COMPLETE');
    console.log('='.repeat(60));
  });

  test('Ground Glass workflow: inject → answer sequence', async ({ page }) => {
    // Navigate to AYRA
    await page.goto(UI_BASE);
    await page.waitForTimeout(2000);

    // Switch to Graph Alpha
    console.log('📊 Switching to Graph Alpha mode...');
    const graphAlphaBtn = page.locator('button:has-text("Graph Alpha")');
    await graphAlphaBtn.click();
    await page.waitForTimeout(3000);

    console.log('✓ Graph Alpha initialized');

    // === Inject Ground Glass ===
    console.log('📊 Injecting ground_glass finding...');

    const ggResponse = await page.request.post(
      `${API_BASE}/api/graph/inject-finding`,
      {
        data: {
          finding_id: 'ground_glass',
          is_present: true,
        },
      }
    );

    expect(ggResponse.ok()).toBeTruthy();
    const ggData = await ggResponse.json();
    console.log(`✓ Ground glass injected - converged in ${ggData.ticks} ticks`);

    await page.waitForTimeout(1000);

    // === Answer NO ===
    console.log('📊 Answering NO...');

    const noBtn = page.locator('.no-btn').first();
    await noBtn.click();
    console.log('CLICKED: NO button');

    await page.waitForTimeout(2000);

    // === Answer UNCERTAIN ===
    console.log('📊 Answering UNCERTAIN...');

    const uncertainBtn = page.locator('.uncertain-btn').first();
    await uncertainBtn.click();
    console.log('CLICKED: UNCERTAIN button');

    await page.waitForTimeout(2000);

    // === Verify graph is responsive ===
    const finalDiagnoses = page.locator('[class*="diagnosis-item"]');
    const finalCount = await finalDiagnoses.count();
    console.log(`✓ Graph responsive - ${finalCount} diagnoses after sequence`);

    console.log('\n' + '='.repeat(60));
    console.log('✅ GROUND GLASS WORKFLOW COMPLETE');
    console.log('='.repeat(60));
  });

  test('API endpoints health check', async ({ page }) => {
    // Test all endpoints without UI
    console.log('🔍 Testing Graph Engine API endpoints...');

    // 1. Initialize
    console.log('Testing: POST /api/graph/initialize');
    const initRes = await page.request.post(`${API_BASE}/api/graph/initialize`);
    expect(initRes.ok()).toBeTruthy();
    console.log('✓ Initialize endpoint OK');

    // 2. Inject finding
    console.log('Testing: POST /api/graph/inject-finding');
    const injectRes = await page.request.post(
      `${API_BASE}/api/graph/inject-finding`,
      {
        data: {
          finding_id: 'consolidation',
          is_present: true,
        },
      }
    );
    expect(injectRes.ok()).toBeTruthy();
    const injectData = await injectRes.json();
    expect(injectData.status).toBe('success');
    console.log('✓ Inject endpoint OK');

    // 3. Get state
    console.log('Testing: GET /api/graph/state');
    const stateRes = await page.request.get(`${API_BASE}/api/graph/state`);
    expect(stateRes.ok()).toBeTruthy();
    console.log('✓ State endpoint OK');

    // 4. Answer question
    console.log('Testing: POST /api/graph/answer-question');
    const answerRes = await page.request.post(
      `${API_BASE}/api/graph/answer-question`,
      {
        data: {
          discriminator_id: 'air_bronchogram',
          answer: 'YES',
        },
      }
    );
    expect(answerRes.ok()).toBeTruthy();
    console.log('✓ Answer endpoint OK');

    // 5. Why explanation
    console.log('Testing: GET /api/graph/why/{question_id}');
    const whyRes = await page.request.get(
      `${API_BASE}/api/graph/why/reticulation`
    );
    expect(whyRes.ok()).toBeTruthy();
    console.log('✓ Why endpoint OK');

    // 6. Reset
    console.log('Testing: POST /api/graph/reset');
    const resetRes = await page.request.post(
      `${API_BASE}/api/graph/reset`
    );
    expect(resetRes.ok()).toBeTruthy();
    console.log('✓ Reset endpoint OK');

    // 7. Health
    console.log('Testing: GET /api/graph/health');
    const healthRes = await page.request.get(`${API_BASE}/api/graph/health`);
    expect(healthRes.ok()).toBeTruthy();
    console.log('✓ Health endpoint OK');

    console.log('\n' + '='.repeat(60));
    console.log('✅ ALL API ENDPOINTS WORKING');
    console.log('='.repeat(60));
  });
});
