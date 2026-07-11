import { test } from '@playwright/test';

test('Check React rendering', async ({ page }) => {
  page.on('console', (msg) => console.log(`[${msg.type()}] ${msg.text()}`));
  page.on('pageerror', (err) => console.log(`[ERROR] ${err}`));

  await page.goto('http://localhost:8081', { waitUntil: 'networkidle' });
  await page.waitForTimeout(3000);

  // Check React root
  const rootExists = await page.evaluate(() => {
    const root = document.getElementById('root');
    return root ? `exists, children: ${root.children.length}` : 'NOT FOUND';
  });
  console.log(`\n✓ Root element: ${rootExists}`);

  // Check for ayra-section
  const sectionCount = await page.locator('.ayra-section').count();
  console.log(`✓ .ayra-section count: ${sectionCount}`);

  // Check for ayra-center-panel
  const centerCount = await page.locator('.ayra-center-panel').count();
  console.log(`✓ .ayra-center-panel count: ${centerCount}`);

  // List all top-level divs
  const topDivs = await page.evaluate(() => {
    return Array.from(document.body.children)
      .map((el) => `${el.tagName} [${el.className}]`)
      .slice(0, 5);
  });
  console.log(`\n✓ Top divs:`);
  topDivs.forEach((div) => console.log(`  - ${div}`));
});
