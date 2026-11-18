const { test, expect } = require('@playwright/test');

test.describe('TM03: Fabric & Roll Control Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Verify Fabric Inward delivery weight variance auto-calculation on Desk Form', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Fabric Inward', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fabric Inward');

    await page.evaluate(() => {
      cur_frm.set_value('mill_invoiced_weight_kg', 100.0);
      cur_frm.set_value('physical_scale_weight_kg', 95.0);
      cur_frm.trigger('mill_invoiced_weight_kg');
    });

    const values = await page.evaluate(() => ({
      diff: cur_frm.doc.weight_variance_kg,
      pct: cur_frm.doc.weight_variance_percent,
      status: cur_frm.doc.variance_status
    }));

    expect(values.diff).toBe(-5.0);
    expect(values.pct).toBe(-5.0);
    expect(values.status).toBe('Excess Deviation Alert');
  });

  test('Verify Fabric Roll net weight auto-calculation from gross and tare on Desk Form', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Fabric Roll', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fabric Roll');

    await page.evaluate(() => {
      cur_frm.set_value('gross_weight_kg', 28.5);
      cur_frm.set_value('tare_weight_kg', 0.5);
      cur_frm.trigger('gross_weight_kg');
    });

    const net = await page.evaluate(() => cur_frm.doc.net_weight_kg);
    expect(net).toBe(28.0);
  });

  test('Create and Save a valid Fabric Lot with uppercase autonaming', async ({ page }) => {
    const lotNumber = `LOT-${Date.now().toString().slice(-4)}`;

    await page.evaluate(() => frappe.set_route('Form', 'Fabric Lot', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fabric Lot');

    await page.evaluate((lot) => {
      cur_frm.set_value('lot_number', lot.toLowerCase());
      cur_frm.set_value('fabric_item', 'FAB-SJ-180GSM');
    }, lotNumber);

    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await saveButton.click();

    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

    const name = await page.evaluate(() => cur_frm.doc.name);
    expect(name).toBe(lotNumber.toUpperCase());
  });

  test('Create and Save a valid Fabric Roll with barcode and rack location', async ({ page }) => {
    const rollBarcode = `ROL-${Date.now().toString().slice(-4)}`;

    await page.evaluate(() => frappe.set_route('Form', 'Fabric Roll', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fabric Roll');

    await page.evaluate((code) => {
      cur_frm.set_value('roll_barcode', code.toLowerCase());
      cur_frm.set_value('fabric_item', 'FAB-SJ-180GSM');
      cur_frm.set_value('gross_weight_kg', 25.5);
      cur_frm.set_value('tare_weight_kg', 0.5);
      cur_frm.set_value('length_meters', 110.0);
      cur_frm.set_value('measured_gsm', 160.0);
      cur_frm.set_value('rack_location', 'RACK-B01');
    }, rollBarcode);

    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await saveButton.click();

    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

    const savedData = await page.evaluate(() => ({
      name: cur_frm.doc.name,
      net: cur_frm.doc.net_weight_kg,
      rack: cur_frm.doc.rack_location
    }));

    expect(savedData.name).toBe(rollBarcode.toUpperCase());
    expect(savedData.net).toBe(25.0);
    expect(savedData.rack).toBe('RACK-B01');
  });

  test('Verify Fabric and Roll Control sidebar and workspace navigation', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Fabric and Roll Control'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === 'Fabric and Roll Control',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1000);

    const shortcuts = await page.locator('.widget.shortcut-widget-box').count();
    const cards = await page.locator('.widget.widget-card').count();

    expect(shortcuts + cards).toBeGreaterThan(0);
  });
});
