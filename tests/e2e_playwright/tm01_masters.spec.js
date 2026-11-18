const { test, expect } = require('@playwright/test');

test.describe('TM01: Masters Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Open Fibre Type Form and verify controls', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Fibre Type', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fibre Type');

    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await expect(saveButton).toBeVisible();

    const hasFields = await page.evaluate(() => {
      return Boolean(cur_frm.fields_dict.fibre_code && cur_frm.fields_dict.fibre_name);
    });
    expect(hasFields).toBe(true);
  });

  test('Create a valid Fibre Type record via Desk form', async ({ page }) => {
    const testCode = `FIB-${Date.now().toString().slice(-4)}`;
    
    await page.evaluate(() => frappe.set_route('Form', 'Fibre Type', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fibre Type');

    await page.evaluate((code) => {
      cur_frm.set_value('fibre_code', code);
      cur_frm.set_value('fibre_name', `Poly Test ${code}`);
      cur_frm.set_value('fibre_category', 'Synthetic');
      cur_frm.set_value('standard_moisture_regain_percent', 0.4);
    }, testCode);

    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await saveButton.click();

    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

    const docname = await page.evaluate(() => cur_frm.doc.name);
    expect(docname).toBe(testCode);
  });

  test('Create a valid Machine Master via Desk form', async ({ page }) => {
    const testCode = `MC-${Date.now().toString().slice(-4)}`;
    
    await page.evaluate(() => frappe.set_route('Form', 'Machine Master', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Machine Master');

    await page.evaluate((code) => {
      cur_frm.set_value('machine_code', code.toLowerCase());
      cur_frm.set_value('machine_name', `Spinning Frame ${code}`);
      cur_frm.set_value('department', 'Spinning');
      cur_frm.set_value('machine_type', 'Ring Spinning');
      cur_frm.set_value('capacity_per_shift', 500);
    }, testCode);

    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await saveButton.click();

    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

    const data = await page.evaluate(() => ({
      name: cur_frm.doc.name,
      barcode: cur_frm.doc.machine_barcode,
      dept: cur_frm.doc.department
    }));
    expect(data.name).toBe(testCode.toUpperCase());
    expect(data.barcode).toBe(`MC-${testCode.toUpperCase()}`);
    expect(data.dept).toBe('Spinning');
  });

  test('Create a valid Shift Master via Desk form with auto net hours calculation', async ({ page }) => {
    const testCode = `SH-${Date.now().toString().slice(-4)}`;
    
    await page.evaluate(() => frappe.set_route('Form', 'Shift Master', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Shift Master');

    await page.evaluate((code) => {
      cur_frm.set_value('shift_code', code.toLowerCase());
      cur_frm.set_value('shift_name', `General Shift ${code}`);
      cur_frm.set_value('start_time', '08:00:00');
      cur_frm.set_value('end_time', '16:30:00');
      cur_frm.set_value('break_duration_minutes', 30);
    }, testCode);

    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await saveButton.click();

    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

    const hours = await page.evaluate(() => cur_frm.doc.working_hours);
    expect(hours).toBe(8.0);
  });

  test('Create a valid Yarn Count Master via Desk form with Ne/Denier/Tex conversion', async ({ page }) => {
    const testCode = `CNT-${Date.now().toString().slice(-4)}`;
    
    await page.evaluate(() => frappe.set_route('Form', 'Yarn Count Master', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Yarn Count Master');

    await page.evaluate((code) => {
      cur_frm.set_value('count_code', code.toLowerCase());
      cur_frm.set_value('count_name', `40s Ne ${code}`);
      cur_frm.set_value('count_system', 'English Cotton Count (Ne)');
      cur_frm.set_value('nominal_value', 40.0);
    }, testCode);

    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await saveButton.click();

    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

    const result = await page.evaluate(() => ({
      name: cur_frm.doc.name,
      ne: cur_frm.doc.english_cotton_count_ne,
      denier: cur_frm.doc.denier,
      tex: cur_frm.doc.tex
    }));
    expect(result.name).toBe(testCode.toUpperCase());
    expect(result.ne).toBe(40.0);
    expect(Math.round(result.denier)).toBe(133);
    expect(Math.round(result.tex)).toBe(15);
  });
});
