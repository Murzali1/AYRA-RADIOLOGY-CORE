/**
 * INTERACTIVE MICROPHONE DEBUG TEST
 *
 * Opens browser with visible console.
 * Guides user to speak.
 * Shows LIVE console logs as microphone processes speech.
 */

import { chromium } from 'playwright';

async function runTest() {
  console.log('\n════════════════════════════════════════════════════════════');
  console.log('🎤 INTERACTIVE MICROPHONE DEBUG TEST');
  console.log('════════════════════════════════════════════════════════════\n');

  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();

  // Capture and print all console messages in real-time
  page.on('console', (msg) => {
    const text = msg.text();
    if (text.includes('[MIC]') || text.includes('[PARSER]') || text.includes('[TEXT]')) {
      console.log(`[BROWSER CONSOLE] ${text}`);
    }
  });

  page.on('pageerror', (error) => {
    console.log(`[BROWSER ERROR] ${error.message}`);
  });

  try {
    console.log('Loading application...\n');
    await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });

    console.log('════════════════════════════════════════════════════════════');
    console.log('✅ APPLICATION LOADED');
    console.log('════════════════════════════════════════════════════════════\n');

    console.log('INSTRUCTIONS:');
    console.log('─'.repeat(60));
    console.log('1. Look at the browser window (it\'s open now)');
    console.log('2. Open DevTools: Press F12 or Cmd+Option+I');
    console.log('3. Go to "Console" tab');
    console.log('4. SPEAK INTO YOUR MICROPHONE:\n');
    console.log('   "Вижу локальное матовое стекло в верхней доле правого лёгкого."\n');
    console.log('5. Watch THIS window for [MIC] and [PARSER] logs');
    console.log('6. Each log will appear here in REAL TIME\n');
    console.log('═'.repeat(60) + '\n');

    console.log('⏳ WAITING FOR MICROPHONE INPUT (90 seconds)...\n');
    console.log('Log stream:\n');

    // Wait for user to speak (90 seconds max)
    let speechDetected = false;
    for (let i = 0; i < 90; i++) {
      // Check if dialogue updated
      try {
        const hasUpdate = await page
          .locator('text=матовое|стекло|Матовое')
          .first()
          .isVisible({ timeout: 1000 })
          .catch(() => false);

        if (hasUpdate && !speechDetected) {
          speechDetected = true;
          console.log(
            `\n✅ SPEECH DETECTED at ${i + 1} seconds!\n`
          );
        }
      } catch (e) {
        // Ignore timeout
      }

      if (i > 0 && i % 10 === 0) {
        console.log(`[${i}s elapsed...]`);
      }

      await page.waitForTimeout(1000);
    }

    console.log('\n════════════════════════════════════════════════════════════');
    console.log('TEST COMPLETE');
    console.log('════════════════════════════════════════════════════════════\n');

    console.log('WHAT TO CHECK NOW:');
    console.log('─'.repeat(60));
    console.log('1. Look at browser console (F12) - you should see:');
    console.log('   - [MIC] 🎤 Listening (or similar)');
    console.log('   - [MIC] Got: <recognized text>');
    console.log('   - [PARSER] Extracting...');
    console.log('   - [PARSER] Result: {...}\n');
    console.log('2. Check AYRA panel on the right - diagnostics should show:');
    console.log('   - Вирусная пневмония: 38%');
    console.log('   - NSIP: 29%');
    console.log('   - UIP: 18%\n');
    console.log('3. Screenshot browser state for analysis\n');
    console.log('════════════════════════════════════════════════════════════\n');

    // Take screenshot
    const screenshotPath = './test-results/real-microphone/browser-state.png';
    await page.screenshot({ path: screenshotPath });
    console.log(`Screenshot saved: ${screenshotPath}\n`);

    console.log('Browser window remains open. Close it when done.');
  } finally {
    // Keep browser open for inspection
    await page.waitForTimeout(5000);
    await browser.close();
  }
}

runTest().catch(console.error);
