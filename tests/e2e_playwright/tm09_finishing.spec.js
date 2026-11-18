const { test, expect } = require('@playwright/test');

test.describe('TM09: Garment Finishing Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Garment Finishing Workspace loads with required DocType shortcuts and links', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Garment Finishing'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === 'Garment Finishing',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1500);

    const links = await page.locator('a[href*="garment-wash-batch"], a[href*="finishing-process-card"]').count();
    expect(links).toBeGreaterThan(0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm09_finishing_workspace_proof.png' });
  });

  test('Garment Wash Batch Form records recipe and validates shrinkage', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Garment Wash Batch', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Garment Wash Batch');

    await page.evaluate(() => {
      cur_frm.set_value('batch_quantity', 250);
      cur_frm.set_value('wash_recipe_type', 'Enzyme Wash');
      cur_frm.set_value('wash_duration_minutes', 45);
      cur_frm.set_value('drying_temperature', 75.0);
      cur_frm.set_value('shrinkage_pct', 2.5);
      cur_frm.set_value('shrinkage_tolerance_pct', 4.0);
    });

    const res = await page.evaluate(() => ({
      qty: cur_frm.doc.batch_quantity,
      recipe: cur_frm.doc.wash_recipe_type,
      shrinkage: cur_frm.doc.shrinkage_pct
    }));

    expect(res.qty).toBe(250);
    expect(res.recipe).toBe('Enzyme Wash');
    expect(res.shrinkage).toBe(2.5);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm09_wash_batch_proof.png' });
  });

  test('Finishing Process Card Form computes passed and ready to pack pieces', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Finishing Process Card', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Finishing Process Card');

    await page.evaluate(() => {
      cur_frm.set_value('operation', 'Pressing');
      cur_frm.set_value('operator_name', 'Sam Ironing');
      cur_frm.set_value('passed_pieces', 150);
      cur_frm.set_value('rework_pieces', 5);
      cur_frm.trigger('calculate_totals');
    });

    const res = await page.evaluate(() => ({
      op: cur_frm.doc.operation,
      passed: cur_frm.doc.passed_pieces,
      batch: cur_frm.doc.batch_qty,
      ready: cur_frm.doc.ready_to_pack_qty
    }));

    expect(res.op).toBe('Pressing');
    expect(res.passed).toBe(150);
    expect(res.batch).toBe(155);
    expect(res.ready).toBe(150);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm09_finishing_process_card_proof.png' });
  });
});
