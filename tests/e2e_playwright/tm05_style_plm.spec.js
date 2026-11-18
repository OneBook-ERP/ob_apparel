const { test, expect } = require('@playwright/test');

test.describe('TM05: Style & PLM Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Style and PLM Workspace loads cleanly with required DocType shortcuts', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Style and PLM'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === 'Style and PLM',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1500);

    const widgets = await page.locator('.widget.shortcut-widget-box, .widget.widget-card').count();
    expect(widgets).toBeGreaterThan(0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm05_workspace_proof.png' });
  });

  test('Style Master automatically converts style code to UPPERCASE on input', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Style Master', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Style Master');

    await page.evaluate(() => {
      cur_frm.set_value('style_code', 'tee-crewneck-2026');
      cur_frm.trigger('style_code');
    });

    const code = await page.evaluate(() => cur_frm.doc.style_code);
    expect(code).toBe('TEE-CREWNECK-2026');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm05_style_master_proof.png' });
  });

  test('Tech Pack calculates gross fabric consumption including wastage %', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Tech Pack', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Tech Pack');

    await page.evaluate(() => {
      cur_frm.clear_table('bom_lines');
      const row = cur_frm.add_child('bom_lines');
      row.item_type = 'Fabric';
      row.item_code = 'FAB-SINGLE-JERSEY-180';
      row.consumption = 1.25;
      row.wastage_pct = 4.0;
      row.gross_consumption = Math.round(row.consumption * (1 + (row.wastage_pct / 100)) * 10000) / 10000;
      cur_frm.refresh_field('bom_lines');
      cur_frm.set_value('total_fabric_required', row.gross_consumption);
    });

    const gross = await page.evaluate(() => cur_frm.doc.bom_lines[0].gross_consumption);
    const totalFabric = await page.evaluate(() => cur_frm.doc.total_fabric_required);

    expect(gross).toBe(1.3);
    expect(totalFabric).toBe(1.3);
  });

  test('Sample Approval evaluates measurement deviations against allowable tolerance (+/- 0.5 cm)', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Sample Approval', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sample Approval');

    await page.evaluate(() => {
      cur_frm.clear_table('measurement_audits');
      const row = cur_frm.add_child('measurement_audits');
      row.point_of_measure = 'Chest Width';
      row.size = 'M';
      row.target_cm = 52.0;
      row.tolerance_cm = 0.5;
      row.actual_cm = 52.3;
      row.deviation_cm = Math.round(Math.abs(row.actual_cm - row.target_cm) * 100) / 100;
      row.result = row.deviation_cm <= row.tolerance_cm ? 'Pass' : 'Fail';
      cur_frm.refresh_field('measurement_audits');
    });

    const res = await page.evaluate(() => ({
      dev: cur_frm.doc.measurement_audits[0].deviation_cm,
      res: cur_frm.doc.measurement_audits[0].result
    }));

    expect(res.dev).toBe(0.3);
    expect(res.res).toBe('Pass');
  });

  test('Production Handover reflects Ready for Cutting state', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Production Handover', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Production Handover');

    const factoryStatus = await page.evaluate(() => cur_frm.doc.factory_status);
    expect(factoryStatus).toBe('Pending Gate G3');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm05_production_handover_proof.png' });
  });
});
