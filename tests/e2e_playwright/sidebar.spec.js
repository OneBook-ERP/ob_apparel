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

    // Verify Style and PLM has concise non-truncating section breaks
    const styleItems = await page.evaluate(() => {
      const sb = frappe.boot.module_sidebars['Style and PLM'];
      return sb ? sb.items.map(i => ({ label: i.label, type: i.type, child: i.child, indent: i.indent })) : [];
    });

    const styleLabels = styleItems.map(i => i.label);
    expect(styleLabels).toContain('Styles & Specs');
    expect(styleLabels).toContain('Sampling & G3');

    // Verify child items have child=1
    const styleMaster = styleItems.find(i => i.label === 'Style Master');
    expect(styleMaster).toBeDefined();
    expect(styleMaster.child).toBe(1);

    const sectionBreak = styleItems.find(i => i.label === 'Styles & Specs');
    expect(sectionBreak.type).toBe('Section Break');
    expect(sectionBreak.indent).toBe(1);

    // Verify Costing & Budgeting uses direct flat tabs (No section break overhead for 2 items)
    const costingItems = await page.evaluate(() => {
      const sb = frappe.boot.module_sidebars['Costing and Budgeting'];
      return sb ? sb.items.map(i => ({ label: i.label, type: i.type })) : [];
    });
    const costingLabels = costingItems.map(i => i.label);
    expect(costingLabels).toContain('Pre Costing Sheet');
    expect(costingLabels).toContain('Order Budget');
    expect(costingItems.filter(i => i.type === 'Section Break').length).toBe(0);
  });

  test('Style and PLM sidebar renders grouped sections and items in Desk DOM', async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);

    // Navigate to Style and PLM workspace
    await page.evaluate(() => frappe.set_route('Workspaces', 'Style and PLM'));
    await page.waitForFunction(() => frappe.get_route() && frappe.get_route()[1] === 'Style and PLM');
    await page.waitForTimeout(1000);

    // Verify sidebar contains section breaks and child items
    const sidebar = page.locator('.body-sidebar');
    await expect(sidebar).toBeVisible();

    const catalogText = await page.locator('.body-sidebar').innerText();
    expect(catalogText).toContain('Styles & Specs');
    expect(catalogText).toContain('Sampling & G3');
    expect(catalogText).toContain('Style Master');
    expect(catalogText).toContain('Tech Pack');

    // Take screenshot of rich sidebar
    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/sidebar_style_and_plm_user_friendly.png', fullPage: true });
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
