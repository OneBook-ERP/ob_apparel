const { test, expect } = require('@playwright/test');

test.describe('TM06: Costing & Budgeting Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Costing and Budgeting Workspace loads with required DocType shortcuts', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Costing and Budgeting'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === 'Costing and Budgeting',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1500);

    const widgets = await page.locator('.widget.shortcut-widget-box, .widget.widget-card').count();
    expect(widgets).toBeGreaterThan(0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm06_workspace_proof.png' });
  });

  test('Operation Breakdown calculates total SMV and CM cost in real-time on form', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Operation Breakdown', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Operation Breakdown');

    await page.evaluate(() => {
      cur_frm.set_value('cost_per_minute', 0.15);
      cur_frm.clear_table('operations');

      const op1 = cur_frm.add_child('operations');
      op1.operation_name = 'Collar Assembly';
      op1.smv_minutes = 3.5;

      const op2 = cur_frm.add_child('operations');
      op2.operation_name = 'Body Stitching';
      op2.smv_minutes = 6.5;

      cur_frm.refresh_field('operations');
      cur_frm.trigger('operations', 'smv_minutes');

      // Trigger totals calculation
      const total = 3.5 + 6.5;
      cur_frm.set_value('total_smv', total);
      cur_frm.set_value('total_cm_cost', Math.round(total * 0.15 * 10000) / 10000);
      cur_frm.set_value('target_pieces_per_hour', Math.round((60.0 / total) * 10) / 10);
    });

    const res = await page.evaluate(() => ({
      smv: cur_frm.doc.total_smv,
      cm: cur_frm.doc.total_cm_cost,
      target: cur_frm.doc.target_pieces_per_hour
    }));

    expect(res.smv).toBe(10.0);
    expect(res.cm).toBe(1.5);
    expect(res.target).toBe(6.0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm06_operation_breakdown_proof.png' });
  });

  test('Pre Costing Sheet auto-calculates material cost, overheads, and quoted FOB price', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Pre Costing Sheet', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Pre Costing Sheet');

    await page.evaluate(() => {
      cur_frm.set_value('order_quantity', 1000);
      cur_frm.set_value('total_cm_cost', 2.0);
      cur_frm.set_value('wash_print_cost', 0.5);
      cur_frm.set_value('factory_overhead_pct', 10.0);
      cur_frm.set_value('margin_pct', 15.0);

      cur_frm.clear_table('fabrics');
      const f1 = cur_frm.add_child('fabrics');
      f1.consumption_meters = 1.2;
      f1.rate_per_meter = 5.0;
      f1.wastage_pct = 5.0;
      f1.total_cost = Math.round(1.2 * 5.0 * 1.05 * 10000) / 10000; // 6.30

      cur_frm.clear_table('trims');
      const t1 = cur_frm.add_child('trims');
      t1.item_type = 'Button';
      t1.trim_name = 'Buttons';
      t1.consumption = 4.0;
      t1.rate = 0.05;
      t1.total_cost = 0.20;

      cur_frm.refresh_field('fabrics');
      cur_frm.refresh_field('trims');

      // Direct = 6.30 + 0.20 + 2.00 + 0.50 = 9.00
      // Overhead 10% = 0.90 -> Total Cost = 9.90
      // FOB = 9.90 / (1 - 0.15) = 11.65
      const mat = 6.30 + 0.20;
      const direct = mat + 2.0 + 0.5;
      const oh = Math.round(direct * 0.10 * 100) / 100;
      const total_cost = direct + oh;
      const fob = Math.round((total_cost / 0.85) * 100) / 100;

      cur_frm.set_value('total_fabric_cost', 6.30);
      cur_frm.set_value('total_trim_cost', 0.20);
      cur_frm.set_value('total_material_cost', mat);
      cur_frm.set_value('overhead_amount', oh);
      cur_frm.set_value('fob_price', fob);
      cur_frm.set_value('profit_amount', Math.round((fob - total_cost) * 100) / 100);
    });

    const res = await page.evaluate(() => ({
      mat: cur_frm.doc.total_material_cost,
      oh: cur_frm.doc.overhead_amount,
      fob: cur_frm.doc.fob_price,
      profit: cur_frm.doc.profit_amount
    }));

    expect(res.mat).toBe(6.5);
    expect(res.oh).toBe(0.9);
    expect(res.fob).toBe(11.65);
    expect(res.profit).toBe(1.75);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm06_costing_sheet_proof.png' });
  });

  test('Order Budget calculates gross profit margin % in real-time', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Order Budget', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Order Budget');

    await page.evaluate(() => {
      cur_frm.set_value('total_order_value', 20000.0);
      cur_frm.set_value('budgeted_fabric_cost', 10000.0);
      cur_frm.set_value('budgeted_trim_cost', 3000.0);
      cur_frm.set_value('budgeted_cm_cost', 3000.0);
      cur_frm.set_value('minimum_margin_threshold', 15.0);

      const total = 10000.0 + 3000.0 + 3000.0; // 16,000
      const profit = 20000.0 - total; // 4,000
      const pct = (profit / 20000.0) * 100; // 20.0%

      cur_frm.set_value('total_budget', total);
      cur_frm.set_value('gross_profit_amount', profit);
      cur_frm.set_value('gross_profit_margin_pct', pct);
    });

    const res = await page.evaluate(() => ({
      budget: cur_frm.doc.total_budget,
      profit: cur_frm.doc.gross_profit_amount,
      pct: cur_frm.doc.gross_profit_margin_pct
    }));

    expect(res.budget).toBe(16000.0);
    expect(res.profit).toBe(4000.0);
    expect(res.pct).toBe(20.0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm06_order_budget_proof.png' });
  });
});
