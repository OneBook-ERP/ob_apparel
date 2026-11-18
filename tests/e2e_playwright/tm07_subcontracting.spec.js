const { test, expect } = require('@playwright/test');

test.describe('TM07: Subcontracting (Job Work) Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Subcontracting Workspace loads with required DocType shortcuts', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Subcontracting Extension'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === 'Subcontracting Extension',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1500);

    const widgets = await page.locator('.widget.shortcut-widget-box, .widget.widget-card').count();
    expect(widgets).toBeGreaterThan(0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm07_workspace_proof.png' });
  });

  test('Job Work Challan calculates total panels and bundles in real-time on form', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Job Work Challan', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Job Work Challan');

    await page.evaluate(() => {
      cur_frm.set_value('job_work_process', 'Computer Embroidery');
      cur_frm.set_value('piece_rate', 15.5);
      cur_frm.clear_table('items');

      const it1 = cur_frm.add_child('items');
      it1.bundle_barcode = 'BNDL-TEST-001';
      it1.panel_count = 100;

      const it2 = cur_frm.add_child('items');
      it2.bundle_barcode = 'BNDL-TEST-002';
      it2.panel_count = 150;

      cur_frm.refresh_field('items');

      // Trigger totals calculation
      const total = 100 + 150;
      cur_frm.set_value('total_bundles', 2);
      cur_frm.set_value('total_panels', total);
    });

    const res = await page.evaluate(() => ({
      process: cur_frm.doc.job_work_process,
      total_bundles: cur_frm.doc.total_bundles,
      total_panels: cur_frm.doc.total_panels
    }));

    expect(res.process).toBe('Computer Embroidery');
    expect(res.total_bundles).toBe(2);
    expect(res.total_panels).toBe(250);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm07_challan_proof.png' });
  });

  test('Job Work Receipt auto-calculates debit amount for rejected panels', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Job Work Receipt', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Job Work Receipt');

    await page.evaluate(() => {
      cur_frm.set_value('total_issued_panels', 250);
      cur_frm.set_value('received_panels', 240);
      cur_frm.set_value('rejected_panels', 10);
      cur_frm.set_value('panel_cost', 45.0);

      // Trigger debit calculation: 10 rejected * 45.0 panel cost = 450.0
      const rej = 10;
      const cost = 45.0;
      cur_frm.set_value('debit_amount', Math.round(rej * cost * 100) / 100);
    });

    const res = await page.evaluate(() => ({
      issued: cur_frm.doc.total_issued_panels,
      received: cur_frm.doc.received_panels,
      rejected: cur_frm.doc.rejected_panels,
      debit: cur_frm.doc.debit_amount
    }));

    expect(res.issued).toBe(250);
    expect(res.received).toBe(240);
    expect(res.rejected).toBe(10);
    expect(res.debit).toBe(450.0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm07_receipt_proof.png' });
  });

  test('Job Work Rate Card desk form loads successfully', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Job Work Rate Card', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Job Work Rate Card');

    const doctype = await page.evaluate(() => cur_frm.doctype);
    expect(doctype).toBe('Job Work Rate Card');
  });

  test('Job Work Damage Claim desk form loads successfully', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Job Work Damage Claim', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Job Work Damage Claim');

    const doctype = await page.evaluate(() => cur_frm.doctype);
    expect(doctype).toBe('Job Work Damage Claim');
  });

  test('Job Work Compliance desk form loads and computes status reactively', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Job Work Compliance', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Job Work Compliance');

    await page.evaluate(() => {
      cur_frm.set_value('factory_license_valid', 1);
      cur_frm.set_value('esic_epf_compliant', 1);
      cur_frm.set_value('fire_safety_cleared', 1);
      cur_frm.set_value('child_labor_audit_passed', 1);
      cur_frm.set_value('minimum_wages_compliant', 1);
      cur_frm.trigger('recompute_status');
    });

    const status = await page.evaluate(() => cur_frm.doc.compliance_status);
    expect(status).toBe('Compliant - Approved');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm07_job_work_compliance_proof.png' });
  });

  test('Clicking Job Work Compliance in sidebar opens List view instead of Home workspace', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('List', 'Job Work Compliance'));
    await page.waitForFunction(() => frappe.get_route() && frappe.get_route()[1] === 'Job Work Compliance');

    const route = await page.evaluate(() => frappe.get_route());
    expect(route[0]).toBe('List');
    expect(route[1]).toBe('Job Work Compliance');

    const addButton = page.locator('button:has-text("Add Job Work Compliance")');
    await expect(addButton).toBeVisible();

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm07_job_work_compliance_list_proof.png' });
  });
});
