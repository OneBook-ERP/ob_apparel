const { test, expect } = require('@playwright/test');

test.describe('Desk UI - Textile Sidebar & Workspaces', () => {
  test('Desk loads successfully with authenticated session', async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);

    // Verify user is Administrator
    const user = await page.evaluate(() => frappe.session.user);
    expect(user).toBe('Administrator');
  });

  test('Module sidebars boot correctly with optimized structures for all 13 modules', async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot && frappe.boot.module_sidebars);

    // Verify all 13 ob_apparel modules exist in frappe.boot.module_sidebars
    const sidebars = await page.evaluate(() => Object.keys(frappe.boot.module_sidebars || {}));
    
    const expectedModules = [
      'Textile Setup and Masters',
      'Fibre Spinning and Yarn',
      'Fabric and Roll Control',
      'Fabric Inspection',
      'Dyeing and Wet Processing',
      'Style and PLM',
      'Costing and Budgeting',
      'Cutting Room Execution',
      'Sewing Floor',
      'Garment Quality and AQL',
      'Garment Finishing',
      'Packing and Export Logistics',
      'Subcontracting Extension'
    ];

    for (const mod of expectedModules) {
      expect(sidebars, `Sidebar missing for module: ${mod}`).toContain(mod);
    }

    // Verify Style and PLM uses Option A (Clean Flat Single Tabs in chronological workflow order)
    const styleItems = await page.evaluate(() => {
      const sb = frappe.boot.module_sidebars['Style and PLM'];
      return sb ? sb.items.map(i => ({ label: i.label, type: i.type, child: i.child, indent: i.indent })) : [];
    });

    const styleLabels = styleItems.map(i => i.label);
    expect(styleLabels).toContain('Customer Inquiry');
    expect(styleLabels).toContain('Style Master');
    expect(styleLabels).toContain('Tech Pack');
    expect(styleLabels).toContain('Size Scale');
    expect(styleLabels).toContain('Colorway');
    expect(styleLabels).toContain('Sample Request');
    expect(styleLabels).toContain('Sample Approval');
    expect(styleLabels).toContain('Production Handover');

    // In Option A, zero Section Breaks -> pure direct 1-click links
    expect(styleItems.filter(i => i.type === 'Section Break').length).toBe(0);

    // Verify Fibre Spinning uses concise non-truncating section break headers
    const fibreItems = await page.evaluate(() => {
      const sb = frappe.boot.module_sidebars['Fibre Spinning and Yarn'];
      return sb ? sb.items.map(i => ({ label: i.label, type: i.type })) : [];
    });
    const fibreLabels = fibreItems.map(i => i.label);
    expect(fibreLabels).toContain('Bale Intake');
    expect(fibreLabels).toContain('Blending');
    expect(fibreLabels).toContain('Spinning');
    expect(fibreLabels).toContain('Yarn QA (G1)');
  });

  test('Style and PLM sidebar renders clean single flat tabs in Desk DOM', async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);

    // Navigate to Style and PLM workspace
    await page.evaluate(() => frappe.set_route('Workspaces', 'Style and PLM'));
    await page.waitForFunction(() => frappe.get_route() && frappe.get_route()[1] === 'Style and PLM');
    await page.waitForTimeout(1000);

    // Verify sidebar contains flat items
    const sidebar = page.locator('.body-sidebar');
    await expect(sidebar).toBeVisible();

    const sidebarText = await page.locator('.body-sidebar').innerText();
    expect(sidebarText).toContain('Customer Inquiry');
    expect(sidebarText).toContain('Style Master');
    expect(sidebarText).toContain('Tech Pack');
    expect(sidebarText).toContain('Size Scale');
    expect(sidebarText).toContain('Colorway');
    expect(sidebarText).toContain('Sample Request');
    expect(sidebarText).toContain('Sample Approval');
    expect(sidebarText).toContain('Production Handover');

    // Take screenshot of clean Option A flat sidebar
    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/sidebar_style_and_plm_option_a_clean.png', fullPage: true });
  });

  test('Fibre Spinning renders non-truncating concise headers in Desk DOM', async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);

    // Navigate to Fibre Spinning workspace
    await page.evaluate(() => frappe.set_route('Workspaces', 'Fibre Spinning and Yarn'));
    await page.waitForFunction(() => frappe.get_route() && frappe.get_route()[1] === 'Fibre Spinning and Yarn');
    await page.waitForTimeout(1000);

    const sidebarText = await page.locator('.body-sidebar').innerText();
    expect(sidebarText).toContain('Bale Intake');
    expect(sidebarText).toContain('Blending');
    expect(sidebarText).toContain('Spinning');
    expect(sidebarText).toContain('Yarn QA (G1)');

    // Take screenshot of clean Fibre Spinning sidebar
    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/sidebar_fibre_spinning_no_truncation.png', fullPage: true });
  });

  test('Costing and Budgeting renders clean direct flat tabs in Desk DOM', async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);

    // Navigate to Costing and Budgeting workspace
    await page.evaluate(() => frappe.set_route('Workspaces', 'Costing and Budgeting'));
    await page.waitForFunction(() => frappe.get_route() && frappe.get_route()[1] === 'Costing and Budgeting');
    await page.waitForTimeout(1000);

    const sidebarText = await page.locator('.body-sidebar').innerText();
    expect(sidebarText).toContain('Pre Costing Sheet');
    expect(sidebarText).toContain('Order Budget');

    // Take screenshot of clean direct flat sidebar
    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/sidebar_costing_direct_flat.png', fullPage: true });
  });
});
