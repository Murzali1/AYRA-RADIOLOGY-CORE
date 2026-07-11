import { test, expect } from '@playwright/test';

test('Check browser console', async ({ page }) => {
  const consoleErrors = [];
  
  page.on('console', (msg) => {
    console.log(`[${msg.type()}] ${msg.text()}`);
    if (msg.type() === 'error') {
      consoleErrors.push(msg.text());
    }
  });

  page.on('pageerror', (error) => {
    console.log(`[PAGE ERROR] ${error}`);
    consoleErrors.push(error.toString());
  });

  await page.goto('http://localhost:8080', { waitUntil: 'networkidle' });
  await page.waitForTimeout(2000);

  console.log(`\n✓ Page loaded`);
  console.log(`Errors: ${consoleErrors.length}`);
  consoleErrors.forEach((e) => console.log(`  - ${e}`));

  // Check if ayra-section exists
  const section = await page.locator('.ayra-section').count();
  console.log(`\n✓ ayra-section elements: ${section}`);

  // Check all elements
  const allElements = await page.evaluate(() => {
    return Array.from(document.querySelectorAll('*')).map((el) => el.className).filter(c => c.includes('ayra'));
  });
  console.log(`\nAll ayra classes: ${allElements.length}`);
  allElements.slice(0, 5).forEach((c) => console.log(`  - ${c}`));
});
