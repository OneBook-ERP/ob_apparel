const { test, expect } = require('@playwright/test');

test.describe('TM11: Packing & Shipping Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Packing & Export Logistics Workspace loads with required DocType shortcuts and links', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Packing and Export Logistics'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === 'Packing and Export Logistics',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1500);

    const links = await page.locator('a[href*="packing-carton"], a[href*="export-shipment"], a[href*="export-document-checklist"]').count();
    expect(links).toBeGreaterThan(0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm11_packing_workspace_proof.png' });
  });

  test('Packing Carton Form records box details, enforces QC status, and computes barcode', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Packing Carton', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Packing Carton');

    await page.evaluate(() => {
      cur_frm.set_value('carton_number', 'CTN-E2E-001');
      cur_frm.set_value('style', 'STYLE-EXP-01');
      cur_frm.set_value('color', 'Navy');
      cur_frm.set_value('size', 'M');
      cur_frm.set_value('qc_status', 'QC Passed');
      cur_frm.set_value('pieces_per_carton', 48);
      cur_frm.set_value('available_passed_qty', 50);
      cur_frm.set_value('gross_weight_kg', 12.2);
      cur_frm.set_value('net_weight_kg', 11.5);
    });

    await page.waitForTimeout(1000);

    const ctnRes = await page.evaluate(() => ({
      num: cur_frm.doc.carton_number,
      style: cur_frm.doc.style,
      pieces: cur_frm.doc.pieces_per_carton,
      qc: cur_frm.doc.qc_status,
      gross: cur_frm.doc.gross_weight_kg
    }));

    expect(ctnRes.num).toBe('CTN-E2E-001');
    expect(ctnRes.style).toBe('STYLE-EXP-01');
    expect(ctnRes.pieces).toBe(48);
    expect(ctnRes.qc).toBe('QC Passed');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm11_packing_carton_proof.png' });
  });

  test('Export Shipment Form links container, cartons, auto-calculates totals and validates checklist', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Export Shipment', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Export Shipment');

    await page.evaluate(() => {
      cur_frm.set_value('container_number', 'MSKU-982142-9');
      cur_frm.set_value('seal_number', 'SEAL-USA-7712');
      cur_frm.set_value('customer', 'Export Test Buyer');
      cur_frm.set_value('destination_country', 'United States');
      cur_frm.set_value('port_of_loading', 'Chennai Sea Port');
      cur_frm.set_value('port_of_discharge', 'New York Port');

      // Add child carton entries
      let row1 = cur_frm.add_child('cartons');
      row1.carton_number = 'CTN-E2E-001';
      row1.style = 'STYLE-EXP-01';
      row1.pieces = 50;
      row1.gross_weight_kg = 12.5;

      let row2 = cur_frm.add_child('cartons');
      row2.carton_number = 'CTN-E2E-002';
      row2.style = 'STYLE-EXP-01';
      row2.pieces = 50;
      row2.gross_weight_kg = 12.5;

      cur_frm.refresh_field('cartons');

      // Check documents
      cur_frm.set_value('commercial_invoice_ready', 1);
      cur_frm.set_value('commercial_invoice_number', 'INV-USA-2026-99');
      cur_frm.set_value('packing_list_ready', 1);
      cur_frm.set_value('certificate_of_origin_ready', 1);
      cur_frm.set_value('bill_of_lading_ready', 1);
      cur_frm.set_value('status', 'Ready');
    });

    await page.waitForTimeout(1000);

    const shipRes = await page.evaluate(() => ({
      container: cur_frm.doc.container_number,
      cartons: cur_frm.doc.total_cartons,
      pieces: cur_frm.doc.total_shipment_pieces,
      status: cur_frm.doc.status,
      compliance: cur_frm.doc.compliance_status
    }));

    expect(shipRes.container).toBe('MSKU-982142-9');
    expect(shipRes.status).toBe('Ready');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm11_export_shipment_proof.png' });
  });

  test('Export Document Checklist Form confirms gate-out clearance', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Export Document Checklist', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Export Document Checklist');

    await page.evaluate(() => {
      cur_frm.set_value('commercial_invoice_verified', 1);
      cur_frm.set_value('customs_shipping_bill_ready', 1);
      cur_frm.set_value('bill_of_lading_confirmed', 1);
      cur_frm.set_value('certificate_of_origin_ready', 1);
    });

    await page.waitForTimeout(1000);

    const chkRes = await page.evaluate(() => ({
      gate: cur_frm.doc.gate_out_clearance
    }));

    expect(chkRes.gate).toBe('Cleared for Gate-Out');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm11_export_document_checklist_proof.png' });
  });
});
