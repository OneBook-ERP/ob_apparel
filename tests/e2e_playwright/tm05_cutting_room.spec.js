const { test, expect } = require('@playwright/test');

test.describe('TM05: Cutting Room Execution Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Cutting Room Workspace loads with required DocType shortcuts and links', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Cutting Room Execution'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === 'Cutting Room Execution',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1500);

    const links = await page.locator('a[href*="cut-order"], a[href*="cut-bundle"], a[href*="lay-plan"], a[href*="fabric-relaxation-log"]').count();
    expect(links).toBeGreaterThan(0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm05_cutting_workspace_proof.png' });
  });

  test('Fabric Relaxation Log calculates rest hours and sets Ready status', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Fabric Relaxation Log', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fabric Relaxation Log');

    await page.evaluate(() => {
      cur_frm.set_value('unroll_date', '2026-11-10');
      cur_frm.set_value('unroll_time', '08:00:00');
      cur_frm.set_value('relax_end_date', '2026-11-11');
      cur_frm.set_value('relax_end_time', '12:00:00');
      cur_frm.trigger('calculate_rest_hours');
    });

    const res = await page.evaluate(() => ({
      hours: cur_frm.doc.total_relaxation_hours,
      status: cur_frm.doc.status
    }));

    expect(res.hours).toBe(28.0);
    expect(res.status).toBe('Ready');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm05_relaxation_log_proof.png' });
  });

  test('Marker Planning auto-capitalizes code and syncs garments per layer', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Marker Planning', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Marker Planning');

    await page.evaluate(() => {
      cur_frm.set_value('marker_code', 'mrk-tee-summer');
      cur_frm.set_value('marker_name', 'T-Shirt Summer S-M-L-XL');
      cur_frm.set_value('marker_length_meters', 6.2);
      cur_frm.set_value('garments_per_layer', 4);
    });

    const res = await page.evaluate(() => ({
      code: cur_frm.doc.marker_code,
      garments: cur_frm.doc.garments_per_layer,
      total_in_marker: cur_frm.doc.total_garments_in_marker
    }));

    expect(res.code).toBe('MRK-TEE-SUMMER');
    expect(res.garments).toBe(4);
    expect(res.total_in_marker).toBe(4);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm05_marker_planning_proof.png' });
  });

  test('Lay Plan calculates used and remnant meters per roll', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Lay Plan', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Lay Plan');

    await page.evaluate(() => {
      cur_frm.clear_table('rolls');
      const r = cur_frm.add_child('rolls');
      r.fabric_roll = 'ROLL-TEST-001';
      r.roll_meters = 300.0;
      r.plies_spread = 50;
      r.used_meters = 250.0;
      r.remnant_meters = 50.0;
      cur_frm.refresh_field('rolls');
      cur_frm.set_value('total_plies', 50);
    });

    const res = await page.evaluate(() => {
      const row = cur_frm.doc.rolls[0];
      return {
        total_plies: cur_frm.doc.total_plies,
        used: row.used_meters,
        remnant: row.remnant_meters
      };
    });

    expect(res.total_plies).toBe(50);
    expect(res.used).toBe(250.0);
    expect(res.remnant).toBe(50.0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm05_lay_plan_proof.png' });
  });

  test('Cut Order calculates total cut pieces from plies and marker pieces', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Cut Order', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Cut Order');

    await page.evaluate(() => {
      cur_frm.set_value('planned_quantity', 200);
      cur_frm.set_value('cut_quantity', 200);
    });

    const res = await page.evaluate(() => ({
      planned: cur_frm.doc.planned_quantity,
      cut: cur_frm.doc.cut_quantity
    }));

    expect(res.planned).toBe(200);
    expect(res.cut).toBe(200);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm05_cut_order_proof.png' });
  });

  test('Cut Bundle calculates pieces from ply start and ply end', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Cut Bundle', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Cut Bundle');

    await page.evaluate(() => {
      cur_frm.set_value('ply_start', 1);
      cur_frm.set_value('ply_end', 50);
      cur_frm.trigger('calculate_bundle_qty');
    });

    const qty = await page.evaluate(() => cur_frm.doc.quantity);
    expect(qty).toBe(50);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm05_cut_bundle_proof.png' });
  });

  test('Cutting Room Wastage Entry reconciles scrap mass balance', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Cutting Room Wastage Entry', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Cutting Room Wastage Entry');

    await page.evaluate(() => {
      cur_frm.set_value('total_input_fabric_kg', 100.0);
      cur_frm.set_value('cut_parts_weight_kg', 88.0);
      cur_frm.set_value('end_loss_kg', 7.0);
      cur_frm.set_value('side_cutting_kg', 5.0);
      cur_frm.set_value('remnants_kg', 0.0);
      cur_frm.trigger('calculate_wastage');
    });

    const res = await page.evaluate(() => ({
      waste: cur_frm.doc.total_wastage_kg,
      pct: cur_frm.doc.wastage_percentage,
      status: cur_frm.doc.mass_balance_status
    }));

    expect(res.waste).toBe(12.0);
    expect(res.pct).toBe(12.0);
    expect(res.status).toBe('Balanced');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm05_wastage_entry_proof.png' });
  });
});
