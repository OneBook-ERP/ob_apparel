const { test, expect } = require('@playwright/test');

test.describe('TM04: Quality Gate G4 - Fabric Inspection Form Validation', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Fabric Inspection rejects save when mandatory fields are missing', async ({ page }) => {
    await page.evaluate(() => frappe.new_doc('Fabric Inspection'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fabric Inspection', { timeout: 15000 });

    // Attempt to save without mandatory fields
    const saveButton = page.locator('.page-actions button:has-text("Save")');
    await saveButton.click();

    // Verify modal error dialog pops up
    const dialog = page.locator('.modal-content:visible, .msgprint:visible');
    await expect(dialog.first()).toBeVisible({ timeout: 8000 });
  });

  test('Fabric Lab Test Report form loads with testing standard and physical parameters', async ({ page }) => {
    await page.evaluate(() => frappe.new_doc('Fabric Lab Test Report'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fabric Lab Test Report', { timeout: 15000 });

    // Check fields exist in form
    const hasField = await page.evaluate(() => {
      return Boolean(
        cur_frm.fields_dict.testing_standard &&
        cur_frm.fields_dict.length_shrinkage_pct &&
        cur_frm.fields_dict.overall_result
      );
    });
    expect(hasField).toBe(true);
  });
});
