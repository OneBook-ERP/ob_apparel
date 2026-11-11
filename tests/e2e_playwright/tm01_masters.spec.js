const { test, expect } = require('@playwright/test');

test.describe('TM01: Masters Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Open Fibre Type Form and verify controls', async ({ page }) => {
    // Navigate via official Frappe route
    await page.evaluate(() => frappe.set_route('Form', 'Fibre Type', 'new'));
    
    // Wait for form to load
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fibre Type');

    // Check that form has save button
    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await expect(saveButton).toBeVisible();

    // Verify fields exist
    const hasFields = await page.evaluate(() => {
      return Boolean(cur_frm.fields_dict.fibre_code && cur_frm.fields_dict.fibre_name);
    });
    expect(hasFields).toBe(true);
  });

  test('Create a valid Fibre Type record via Desk form', async ({ page }) => {
    const testCode = `FIB-${Date.now().toString().slice(-4)}`;
    
    await page.evaluate(() => frappe.set_route('Form', 'Fibre Type', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fibre Type');

    // Fill form fields
    await page.evaluate((code) => {
      cur_frm.set_value('fibre_code', code);
      cur_frm.set_value('fibre_name', `Poly Test ${code}`);
      cur_frm.set_value('fibre_category', 'Synthetic');
      cur_frm.set_value('standard_moisture_regain_percent', 0.4);
    }, testCode);

    // Click Save
    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await saveButton.click();

    // Wait until document is saved (not dirty)
    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

    // Verify document name is set
    const docname = await page.evaluate(() => cur_frm.doc.name);
    expect(docname).toBe(testCode);
  });
});
