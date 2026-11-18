const { test, expect } = require('@playwright/test');

test.describe('TM04: Fabric Quality & ASTM 4-Point Inspection Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Fabric Inspection rejects save when mandatory fields are missing', async ({ page }) => {
    await page.evaluate(() => frappe.new_doc('Fabric Inspection'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fabric Inspection', { timeout: 15000 });

    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await saveButton.click();

    const dialog = page.locator('.modal-content:visible, .msgprint:visible');
    await expect(dialog.first()).toBeVisible({ timeout: 8000 });
  });

  test('Fabric Inspection calculates ASTM 4-Point score and Grade A automatically on form', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Fabric Inspection', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fabric Inspection');

    await page.evaluate(() => {
      cur_frm.set_value('inspected_length_m', 100.0);
      cur_frm.set_value('fabric_width_inches', 60.0);
      cur_frm.clear_table('defect_lines');

      const d1 = cur_frm.add_child('defect_lines');
      d1.defect = 'SLUB';
      d1.position_meters = 15.0;
      d1.penalty_points = 2;

      const d2 = cur_frm.add_child('defect_lines');
      d2.defect = 'SLUB';
      d2.position_meters = 35.0;
      d2.penalty_points = 2;

      cur_frm.refresh_field('defect_lines');
      cur_frm.trigger('calculate_points');
    });

    const res = await page.evaluate(() => ({
      total_pts: cur_frm.doc.total_defect_points,
      score: cur_frm.doc.points_per_100_sq_yds,
      grade: cur_frm.doc.calculated_grade,
      status: cur_frm.doc.overall_status
    }));

    // (4 * 3600) / (109.361 * 60) = 14400 / 6561.66 = 2.19
    expect(res.total_pts).toBe(4);
    expect(res.score).toBeLessThanOrEqual(28.0);
    expect(res.grade).toBe('Grade A');
    expect(res.status).toBe('Passed');
  });

  test('Fabric Lab Test Report auto-evaluates Failed status when shrinkage exceeds 5.0%', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Fabric Lab Test Report', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fabric Lab Test Report');

    await page.evaluate(() => {
      cur_frm.set_value('length_shrinkage_pct', -6.5);
      cur_frm.set_value('width_shrinkage_pct', -2.0);
      cur_frm.set_value('spirality_pct', 2.0);
      cur_frm.trigger('length_shrinkage_pct');
    });

    const res = await page.evaluate(() => ({
      result: cur_frm.doc.overall_result,
      released: cur_frm.doc.gate_g4_released
    }));

    expect(res.result).toBe('Failed');
    expect(res.released).toBe(0);
  });

  test('Fabric Lab Test Report passes when shrinkage and spirality are within 5.0%', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Fabric Lab Test Report', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fabric Lab Test Report');

    await page.evaluate(() => {
      cur_frm.set_value('length_shrinkage_pct', -3.0);
      cur_frm.set_value('width_shrinkage_pct', -2.5);
      cur_frm.set_value('spirality_pct', 1.5);
      cur_frm.trigger('length_shrinkage_pct');
    });

    const res = await page.evaluate(() => ({
      result: cur_frm.doc.overall_result,
      released: cur_frm.doc.gate_g4_released
    }));

    expect(res.result).toBe('Passed');
    expect(res.released).toBe(1);
  });

  test('Verify Fabric Quality & Inspection workspace navigation and content rendering', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Fabric Quality & Inspection'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === 'Fabric Quality & Inspection',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1000);

    const shortcuts = await page.locator('.widget.shortcut-widget-box').count();
    const cards = await page.locator('.widget.widget-card').count();
    expect(shortcuts + cards).toBeGreaterThan(0);
  });
});
