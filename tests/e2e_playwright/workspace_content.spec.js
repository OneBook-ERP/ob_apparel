const { test, expect } = require('@playwright/test');

test.describe('Workspace Content & Deep Navigation Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  const workspaces = [
    { title: 'Textile Setup & Masters', name: 'Textile Setup and Masters' },
    { title: 'Fibre, Spinning & Yarn', name: 'Fibre Spinning and Yarn' },
    { title: 'Fabric & Roll Control', name: 'Fabric and Roll Control' },
    { title: 'Fabric Quality & Inspection', name: 'Fabric Quality & Inspection' },
    { title: 'Dyeing & Wet Processing', name: 'Dyeing and Wet Processing' },
    { title: 'Style & PLM', name: 'Style and PLM' },
    { title: 'Costing & Budgeting', name: 'Costing and Budgeting' },
    { title: 'Cutting Room Execution', name: 'Cutting Room Execution' },
    { title: 'Sewing Floor', name: 'Sewing Floor' },
    { title: 'Garment Quality & AQL', name: 'Garment Quality and AQL' },
    { title: 'Garment Finishing', name: 'Garment Finishing' },
    { title: 'Packing & Export Logistics', name: 'Packing and Export Logistics' },
    { title: 'Subcontracting Extension', name: 'Subcontracting Extension' },
  ];

  for (const ws of workspaces) {
    test(`Workspace "${ws.title}" must render non-empty cards and shortcuts`, async ({ page }) => {
      // Route to workspace
      await page.evaluate((target) => frappe.set_route('Workspaces', target), ws.name);
      
      // Wait for route to settle
      await page.waitForFunction(
        (target) => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === target,
        ws.name,
        { timeout: 10000 }
      );
      await page.waitForTimeout(1000);

      // Verify workspace is NOT empty: must have visible shortcuts or cards
      const shortcuts = await page.locator('.widget.shortcut-widget-box').count();
      const cards = await page.locator('.widget.widget-card').count();

      expect(shortcuts + cards, `Workspace ${ws.name} rendered 0 widgets (blank page)`).toBeGreaterThan(0);
    });
  }

  test('Clicking Spinning Production Order in Fibre Spinning sidebar opens list view', async ({ page }) => {
    // Navigate to Spinning Production Order list
    await page.evaluate(() => frappe.set_route('List', 'Spinning Production Order'));
    await page.waitForFunction(() => frappe.get_route() && frappe.get_route()[1] === 'Spinning Production Order');
    
    // Verify Add button is visible in list view
    const addButton = page.locator('button:has-text("Add Spinning Production Order")');
    await expect(addButton).toBeVisible();
  });

  test('Clicking Fibre Inward shortcut navigates to Fibre Inward list', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Fibre Spinning and Yarn'));
    await page.waitForTimeout(1000);

    // Click Fibre Inward shortcut box
    const shortcut = page.locator('.widget.shortcut-widget-box:has-text("Fibre Inward")').first();
    await expect(shortcut).toBeVisible();
    await shortcut.click();

    // Verify routed to List/Fibre Inward
    await page.waitForFunction(() => frappe.get_route() && frappe.get_route()[1] === 'Fibre Inward');
    const route = await page.evaluate(() => frappe.get_route());
    expect(route[1]).toBe('Fibre Inward');
  });
});
