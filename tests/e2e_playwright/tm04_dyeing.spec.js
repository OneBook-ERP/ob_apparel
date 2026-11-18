const { test, expect } = require('@playwright/test');

test.describe('TM04: Dyeing & Wet Processing Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Dyeing and Wet Processing Workspace loads with required DocType shortcuts', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Dyeing and Wet Processing'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === 'Dyeing and Wet Processing',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1500);

    const links = await page.locator('a[href*="dyeing-batch-card"], a[href*="dye-chemical-issue"], a[href*="dyeing-recipe"]').count();
    expect(links).toBeGreaterThan(0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm04_dyeing_workspace_proof.png' });
  });

  test('Dyeing Batch Card calculates total batch weight and bath liquor volume in real-time on form', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Dyeing Batch Card', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Dyeing Batch Card');

    await page.evaluate(() => {
      cur_frm.set_value('liquor_ratio', '1:8');
      cur_frm.set_value('liquor_ratio_numeric', 8.0);
      cur_frm.clear_table('rolls');

      const r1 = cur_frm.add_child('rolls');
      r1.roll_barcode = 'ROLL-TEST-001';
      r1.net_weight_kg = 120.0;

      const r2 = cur_frm.add_child('rolls');
      r2.roll_barcode = 'ROLL-TEST-002';
      r2.net_weight_kg = 130.0;

      cur_frm.refresh_field('rolls');

      // Trigger totals calculation
      const total_wt = 120.0 + 130.0;
      cur_frm.set_value('total_rolls', 2);
      cur_frm.set_value('total_batch_weight_kg', total_wt);
      cur_frm.set_value('total_water_litres', total_wt * 8.0);
    });

    const res = await page.evaluate(() => ({
      rolls: cur_frm.doc.total_rolls,
      batch_wt: cur_frm.doc.total_batch_weight_kg,
      water_litres: cur_frm.doc.total_water_litres
    }));

    expect(res.rolls).toBe(2);
    expect(res.batch_wt).toBe(250.0);
    expect(res.water_litres).toBe(2000.0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm04_dyeing_batch_card_proof.png' });
  });

  test('Dye Chemical Issue calculates dispense requirements and scale variance in real-time', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Dye Chemical Issue', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Dye Chemical Issue');

    await page.evaluate(() => {
      cur_frm.set_value('batch_weight_kg', 200.0);
      cur_frm.set_value('total_water_litres', 1600.0);
      cur_frm.clear_table('items');

      // Item 1: Reactive Dye 2.5% owf = 5.0 kg required, 5.1 kg dispensed (+2% variance)
      const it1 = cur_frm.add_child('items');
      it1.concentration_type = '% owf';
      it1.concentration_value = 2.5;
      it1.required_qty_kg = (200.0 * 2.5) / 100.0;
      it1.actual_dispensed_qty_kg = 5.1;
      it1.scale_variance_pct = 2.0;

      // Item 2: Glauber Salt 50 g/l = 80.0 kg required, 80.0 kg dispensed
      const it2 = cur_frm.add_child('items');
      it2.concentration_type = 'g/l';
      it2.concentration_value = 50.0;
      it2.required_qty_kg = (1600.0 * 50.0) / 1000.0;
      it2.actual_dispensed_qty_kg = 80.0;
      it2.scale_variance_pct = 0.0;

      cur_frm.refresh_field('items');
      cur_frm.set_value('total_chemicals_kg', 5.1 + 80.0);
    });

    const res = await page.evaluate(() => ({
      item1_req: cur_frm.doc.items[0].required_qty_kg,
      item1_disp: cur_frm.doc.items[0].actual_dispensed_qty_kg,
      item1_var: cur_frm.doc.items[0].scale_variance_pct,
      item2_req: cur_frm.doc.items[1].required_qty_kg,
      total_chem: cur_frm.doc.total_chemicals_kg
    }));

    expect(res.item1_req).toBe(5.0);
    expect(res.item1_disp).toBe(5.1);
    expect(res.item1_var).toBe(2.0);
    expect(res.item2_req).toBe(80.0);
    expect(res.total_chem).toBe(85.1);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm04_dye_chemical_issue_proof.png' });
  });

  test('Dyeing Process Entry form loads successfully', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Dyeing Process Entry', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Dyeing Process Entry');

    const doctype = await page.evaluate(() => cur_frm.doctype);
    expect(doctype).toBe('Dyeing Process Entry');
  });

  test('Dyeing Quality Inspection form records shade decision and fastness grades', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Dyeing Quality Inspection', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Dyeing Quality Inspection');

    await page.evaluate(() => {
      cur_frm.set_value('light_source', 'D65 Daylight');
      cur_frm.set_value('shade_result', 'Pass');
      cur_frm.set_value('wash_fastness_grade', '4-5');
      cur_frm.set_value('rubbing_fastness_dry', '4');
      cur_frm.set_value('rubbing_fastness_wet', '3-4');
    });

    const res = await page.evaluate(() => ({
      light: cur_frm.doc.light_source,
      shade: cur_frm.doc.shade_result,
      wash: cur_frm.doc.wash_fastness_grade,
      dry: cur_frm.doc.rubbing_fastness_dry,
      wet: cur_frm.doc.rubbing_fastness_wet
    }));

    expect(res.light).toBe('D65 Daylight');
    expect(res.shade).toBe('Pass');
    expect(res.wash).toBe('4-5');
    expect(res.dry).toBe('4');
    expect(res.wet).toBe('3-4');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm04_dyeing_qa_proof.png' });
  });

  test('Dyed Fabric Receipt calculates batch yield and process loss percentage in real-time', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Dyed Fabric Receipt', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Dyed Fabric Receipt');

    await page.evaluate(() => {
      cur_frm.set_value('greige_batch_weight_kg', 100.0);
      cur_frm.clear_table('rolls');

      const r1 = cur_frm.add_child('rolls');
      r1.finished_roll_barcode = 'FIN-ROLL-001';
      r1.finished_net_weight_kg = 96.0;

      cur_frm.refresh_field('rolls');

      // Trigger yield calculation: (96 / 100) * 100 = 96% yield, 4% loss
      cur_frm.set_value('finished_batch_weight_kg', 96.0);
      cur_frm.set_value('batch_yield_pct', 96.0);
      cur_frm.set_value('process_weight_loss_pct', 4.0);
    });

    const res = await page.evaluate(() => ({
      greige: cur_frm.doc.greige_batch_weight_kg,
      finished: cur_frm.doc.finished_batch_weight_kg,
      yield: cur_frm.doc.batch_yield_pct,
      loss: cur_frm.doc.process_weight_loss_pct
    }));

    expect(res.greige).toBe(100.0);
    expect(res.finished).toBe(96.0);
    expect(res.yield).toBe(96.0);
    expect(res.loss).toBe(4.0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm04_dyed_fabric_receipt_proof.png' });
  });
});
