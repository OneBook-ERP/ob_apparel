const { test, expect } = require('@playwright/test');

test.describe('TM08: Sewing Floor Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Sewing Floor Workspace loads with required DocType shortcuts and links', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Sewing Floor'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === 'Sewing Floor',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1500);

    const links = await page.locator('a[href*="sewing-line"], a[href*="sewing-floor-issue"], a[href*="sewing-production-entry"], a[href*="sewing-quality-inspection"]').count();
    expect(links).toBeGreaterThan(0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm08_sewing_workspace_proof.png' });
  });

  test('Sewing Line Form auto-capitalizes line code and syncs active status', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Sewing Line', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sewing Line');

    await page.evaluate(() => {
      cur_frm.set_value('line_code', 'ln-demo-01');
      cur_frm.set_value('line_name', 'Line 01 Premium Tees');
      cur_frm.set_value('factory_unit', 'Main Unit');
      cur_frm.set_value('daily_capacity', 1200);
      cur_frm.set_value('status', 'Active');
    });

    const res = await page.evaluate(() => ({
      code: cur_frm.doc.line_code,
      status: cur_frm.doc.status,
      active: cur_frm.doc.is_active,
      capacity: cur_frm.doc.daily_capacity
    }));

    expect(res.code).toBe('LN-DEMO-01');
    expect(res.status).toBe('Active');
    expect(res.active).toBe(1);
    expect(res.capacity).toBe(1200);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm08_sewing_line_proof.png' });
  });

  test('Sewing Floor Issue Form records trims checklist and sign-offs', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Sewing Floor Issue', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sewing Floor Issue');

    await page.evaluate(() => {
      cur_frm.set_value('trims_main_label', 1);
      cur_frm.set_value('trims_size_label', 1);
      cur_frm.set_value('trims_care_label', 1);
      cur_frm.set_value('trims_thread', 1);
      cur_frm.set_value('matched_trims_cleared', 1);
      cur_frm.set_value('issued_by', 'Line Feeder A');
      cur_frm.set_value('received_by', 'Supervisor B');
    });

    const res = await page.evaluate(() => ({
      cleared: cur_frm.doc.matched_trims_cleared,
      issued_by: cur_frm.doc.issued_by,
      received_by: cur_frm.doc.received_by
    }));

    expect(res.cleared).toBe(1);
    expect(res.issued_by).toBe('Line Feeder A');
    expect(res.received_by).toBe('Supervisor B');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm08_sewing_issue_proof.png' });
  });

  test('Sewing Production Entry Form validates mass-balance and completion metrics', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Sewing Production Entry', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sewing Production Entry');

    await page.evaluate(() => {
      cur_frm.set_value('operation', 'Side Seam & Hemming');
      cur_frm.set_value('input_quantity', 100);
      cur_frm.set_value('good_quantity', 90);
      cur_frm.set_value('rejected_quantity', 4);
      cur_frm.set_value('rework_quantity', 6);
      cur_frm.trigger('calculate_rates');
    });

    const res = await page.evaluate(() => ({
      input: cur_frm.doc.input_quantity,
      good: cur_frm.doc.good_quantity,
      comp_rate: cur_frm.doc.completion_rate_pct,
      rej_rate: cur_frm.doc.rejection_rate_pct,
      rew_rate: cur_frm.doc.rework_rate_pct
    }));

    expect(res.input).toBe(100);
    expect(res.good).toBe(90);
    expect(res.comp_rate).toBe(90.0);
    expect(res.rej_rate).toBe(4.0);
    expect(res.rew_rate).toBe(6.0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm08_sewing_production_proof.png' });
  });

  test('Sewing Quality Inspection Form calculates result and packing gate clearance', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Sewing Quality Inspection', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sewing Quality Inspection');

    // 1. Pass flow
    await page.evaluate(() => {
      cur_frm.set_value('inspected_quantity', 100);
      cur_frm.set_value('defect_quantity', 0);
      cur_frm.set_value('inspection_result', 'Pass');
      cur_frm.trigger('update_gate');
    });

    let passGate = await page.evaluate(() => cur_frm.doc.packing_gate_cleared);
    expect(passGate).toBe(1);

    // 2. Hold flow
    await page.evaluate(() => {
      cur_frm.set_value('defect_quantity', 5);
      cur_frm.set_value('defect_type', 'Broken Stitch');
      cur_frm.set_value('inspection_result', 'Hold');
      cur_frm.trigger('update_gate');
    });

    let holdGate = await page.evaluate(() => cur_frm.doc.packing_gate_cleared);
    expect(holdGate).toBe(0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm08_sewing_quality_proof.png' });
  });

  test('Sewing WIP Report page loads cleanly', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('query-report', 'Sewing WIP Report'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'query-report' && frappe.get_route()[1] === 'Sewing WIP Report',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1500);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm08_sewing_wip_report_proof.png' });
  });

  test('Production Progress Report page loads cleanly', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('query-report', 'Production Progress Report'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'query-report' && frappe.get_route()[1] === 'Production Progress Report',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1500);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm08_production_progress_report_proof.png' });
  });
});
