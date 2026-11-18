const { test, expect } = require('@playwright/test');

test.describe('TM02: Fibre, Spinning & Yarn Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Create a valid Fibre Origin record with auto-capitalized code', async ({ page }) => {
    const originCode = `ORG-${Date.now().toString().slice(-4)}`;

    await page.evaluate(() => frappe.set_route('Form', 'Fibre Origin', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fibre Origin');

    await page.evaluate((code) => {
      cur_frm.set_value('origin_code', code.toLowerCase());
      cur_frm.set_value('origin_name', `Gujarat Zone ${code}`);
      cur_frm.set_value('country', 'India');
      cur_frm.set_value('region_or_state', 'Gujarat');
      cur_frm.set_value('ginning_zone', 'Saurashtra');
    }, originCode);

    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await saveButton.click();

    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

    const name = await page.evaluate(() => cur_frm.doc.name);
    expect(name).toBe(originCode.toUpperCase());
  });

  test('Create Fibre Inward with auto net weight and commercial weight calculation', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Fibre Inward', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fibre Inward');

    await page.evaluate(() => {
      cur_frm.set_value('gross_weight_kg', 17500.0);
      cur_frm.set_value('tare_weight_kg', 500.0);
      cur_frm.set_value('standard_moisture_regain_percent', 8.5);
      cur_frm.set_value('moisture_probe_percent', 9.5);
      cur_frm.set_value('invoice_weight_kg', 17000.0);
      cur_frm.trigger('gross_weight_kg');
    });

    const values = await page.evaluate(() => ({
      net: cur_frm.doc.net_weight_kg,
      comm: cur_frm.doc.commercial_dry_weight_kg
    }));

    expect(values.net).toBe(17000.0);
    // 17000 * 108.5 / 109.5 = 16844.75 kg
    expect(Math.round(values.comm)).toBe(16845);
  });

  test('Create Blend Recipe enforcing 100% mass balance', async ({ page }) => {
    const recipeCode = `REC-${Date.now().toString().slice(-4)}`;

    await page.evaluate(() => frappe.set_route('Form', 'Blend Recipe', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Blend Recipe');

    await page.evaluate((code) => {
      cur_frm.set_value('recipe_code', code);
      cur_frm.set_value('recipe_name', `Combed Cotton Blend ${code}`);
      cur_frm.clear_table('lines');
      
      const r1 = cur_frm.add_child('lines');
      r1.fibre_type = 'COT';
      r1.percentage = 70.0;
      
      const r2 = cur_frm.add_child('lines');
      r2.fibre_type = 'POLY';
      r2.percentage = 30.0;
      
      cur_frm.refresh_field('lines');
    }, recipeCode);

    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await saveButton.click();

    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

    const savedDoc = await page.evaluate(() => ({
      name: cur_frm.doc.name,
      totalPct: cur_frm.doc.lines.reduce((acc, l) => acc + (l.percentage || 0), 0)
    }));

    expect(savedDoc.name).toBe(recipeCode);
    expect(savedDoc.totalPct).toBe(100.0);
  });

  test('Create Yarn Test Report with auto CSP calculation', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Yarn Test Report', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Yarn Test Report');

    await page.evaluate(() => {
      cur_frm.set_value('actual_count_ne', 30.0);
      cur_frm.set_value('lea_breaking_load_lbs', 95.0);
      cur_frm.set_value('min_csp_required', 2700.0);
      cur_frm.trigger('actual_count_ne');
    });

    const result = await page.evaluate(() => ({
      csp: cur_frm.doc.csp,
      gateG1: cur_frm.doc.gate_g1_status
    }));

    // 30.0 * 95.0 = 2850.0
    expect(result.csp).toBe(2850.0);
    expect(result.gateG1).toBe('Passed Gate G1');
  });
});
