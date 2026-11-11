const { test, expect } = require('@playwright/test');

test.describe('Desk UI - Textile Sidebar & Workspaces', () => {
  test('Desk loads successfully with authenticated session', async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);

    // Verify user is Administrator
    const user = await page.evaluate(() => frappe.session.user);
    expect(user).toBe('Administrator');
  });

  test('Module sidebars boot correctly with nested section breaks', async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot && frappe.boot.module_sidebars);

    // Verify all 5 ob_apparel modules exist in frappe.boot.module_sidebars
    const sidebars = await page.evaluate(() => Object.keys(frappe.boot.module_sidebars || {}));
    
    expect(sidebars).toContain('Textile Setup and Masters');
    expect(sidebars).toContain('Fibre Spinning and Yarn');
    expect(sidebars).toContain('Fabric and Roll Control');
    expect(sidebars).toContain('Fabric Inspection');
    expect(sidebars).toContain('Dyeing and Wet Processing');

    // Verify Textile Setup and Masters has collapsible section breaks
    const items = await page.evaluate(() => {
      const sb = frappe.boot.module_sidebars['Textile Setup and Masters'];
      return sb ? sb.items.map(i => ({ label: i.label, type: i.type, child: i.child, indent: i.indent })) : [];
    });

    const labels = items.map(i => i.label);
    expect(labels).toContain('Raw Materials');
    expect(labels).toContain('Fabric Masters');
    expect(labels).toContain('Factory Setup');
    expect(labels).toContain('System Setup');
    expect(labels).toContain('Reports & Analytics');

    // Verify child items have child=1
    const fibreType = items.find(i => i.label === 'Fibre Type');
    expect(fibreType).toBeDefined();
    expect(fibreType.child).toBe(1);

    const sectionBreak = items.find(i => i.label === 'Raw Materials');
    expect(sectionBreak.type).toBe('Section Break');
    expect(sectionBreak.indent).toBe(1);
  });
});

