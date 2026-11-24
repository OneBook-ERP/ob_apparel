const { test, expect } = require('@playwright/test');

test.describe.configure({ mode: 'serial' });

test.describe('Baby Apparel Subcontracting & Tech Pack Comprehensive E2E Flow', () => {
  let page;

  async function saveDoc(p) {
    const saveBtn = p.locator('button.primary-action:visible:has-text("Save")');
    await saveBtn.click();
    await p.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 15000 });
  }

  async function submitDoc(p) {
    await p.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 }).catch(() => {});
    const submitBtn = p.locator('button.primary-action:visible:has-text("Submit")');
    if (await submitBtn.isVisible()) {
      await submitBtn.click();
      const confirmYes = p.locator('.modal.show button:has-text("Yes"):visible, .modal-dialog button.btn-primary:visible');
      try {
        await confirmYes.first().waitFor({ state: 'visible', timeout: 3000 });
        await confirmYes.first().click();
      } catch (e) {}
    } else {
      await p.evaluate(() => cur_frm && cur_frm.savesubmit());
      const confirmYes = p.locator('.modal.show button:has-text("Yes"):visible, .modal-dialog button.btn-primary:visible');
      try {
        await confirmYes.first().waitFor({ state: 'visible', timeout: 3000 });
        await confirmYes.first().click();
      } catch (e) {}
    }
    await p.waitForFunction(() => cur_frm && cur_frm.doc.docstatus === 1, { timeout: 15000 });
  }

  test.beforeAll(async ({ browser }) => {
    const context = await browser.newContext({
      viewport: { width: 1440, height: 900 }
    });
    page = await context.newPage();
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot, { timeout: 20000 });
  });

  test('STEP 1 - Baby Apparel Style & Complete Tech Pack (All Tabs Tested) via Desk UI', async () => {
    // Navigate to Tech Pack new form
    await page.evaluate(() => frappe.set_route('Form', 'Tech Pack', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Tech Pack', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('style', 'STYLE-BABY-ROMP-01');
      await cur_frm.set_value('revision_no', 'Rev 1.0 - Infant Safety Production');
      await cur_frm.set_value('stitch_spi', 14);
      await cur_frm.set_value('seam_spec', 'Baby-Soft 4-Thread Overlock + Flatlock Safety Seams');
      await cur_frm.set_value('status', 'Approved');

      // TAB 1: Bill of Materials (BOM Lines)
      cur_frm.clear_table('bom_lines');
      
      const b1 = cur_frm.add_child('bom_lines');
      await frappe.model.set_value(b1.doctype, b1.name, 'item_type', 'Fabric');
      await frappe.model.set_value(b1.doctype, b1.name, 'item_code', 'FAB-SJ-180GSM');
      await frappe.model.set_value(b1.doctype, b1.name, 'description', '100% Organic Cotton Single Jersey 180 GSM');
      await frappe.model.set_value(b1.doctype, b1.name, 'consumption', 0.45);
      await frappe.model.set_value(b1.doctype, b1.name, 'uom', 'Mtr');
      await frappe.model.set_value(b1.doctype, b1.name, 'wastage_pct', 5.0);

      const b2 = cur_frm.add_child('bom_lines');
      await frappe.model.set_value(b2.doctype, b2.name, 'item_type', 'Button');
      await frappe.model.set_value(b2.doctype, b2.name, 'item_code', 'TRIM-SNAP-NKL-FREE');
      await frappe.model.set_value(b2.doctype, b2.name, 'description', 'YKK Nickel-Free Baby Crotch Snaps');
      await frappe.model.set_value(b2.doctype, b2.name, 'consumption', 5.0);
      await frappe.model.set_value(b2.doctype, b2.name, 'uom', 'Nos');
      await frappe.model.set_value(b2.doctype, b2.name, 'wastage_pct', 2.0);

      const b3 = cur_frm.add_child('bom_lines');
      await frappe.model.set_value(b3.doctype, b3.name, 'item_type', 'Label');
      await frappe.model.set_value(b3.doctype, b3.name, 'item_code', 'TRIM-CARE-ORGANIC');
      await frappe.model.set_value(b3.doctype, b3.name, 'description', 'Organic Cotton Printed Infant Care Label');
      await frappe.model.set_value(b3.doctype, b3.name, 'consumption', 1.0);
      await frappe.model.set_value(b3.doctype, b3.name, 'uom', 'Nos');
      await frappe.model.set_value(b3.doctype, b3.name, 'wastage_pct', 1.0);

      // TAB 2: Measurement Specs (Infant Size 3-6M Specs)
      cur_frm.clear_table('measurement_specs');

      const m1 = cur_frm.add_child('measurement_specs');
      await frappe.model.set_value(m1.doctype, m1.name, 'pom_code', 'CHEST');
      await frappe.model.set_value(m1.doctype, m1.name, 'point_of_measure', 'Half Chest Width');
      await frappe.model.set_value(m1.doctype, m1.name, 'size', '3-6M');
      await frappe.model.set_value(m1.doctype, m1.name, 'target_dimension_cm', 25.0);
      await frappe.model.set_value(m1.doctype, m1.name, 'tolerance_plus_minus_cm', 0.5);

      const m2 = cur_frm.add_child('measurement_specs');
      await frappe.model.set_value(m2.doctype, m2.name, 'pom_code', 'BODY_LEN');
      await frappe.model.set_value(m2.doctype, m2.name, 'point_of_measure', 'Body Length (HSP to Crotch)');
      await frappe.model.set_value(m2.doctype, m2.name, 'size', '3-6M');
      await frappe.model.set_value(m2.doctype, m2.name, 'target_dimension_cm', 40.0);
      await frappe.model.set_value(m2.doctype, m2.name, 'tolerance_plus_minus_cm', 0.5);

      const m3 = cur_frm.add_child('measurement_specs');
      await frappe.model.set_value(m3.doctype, m3.name, 'pom_code', 'LEG_OPEN');
      await frappe.model.set_value(m3.doctype, m3.name, 'point_of_measure', 'Leg Opening Circumference');
      await frappe.model.set_value(m3.doctype, m3.name, 'size', '3-6M');
      await frappe.model.set_value(m3.doctype, m3.name, 'target_dimension_cm', 18.0);
      await frappe.model.set_value(m3.doctype, m3.name, 'tolerance_plus_minus_cm', 0.5);

      const m4 = cur_frm.add_child('measurement_specs');
      await frappe.model.set_value(m4.doctype, m4.name, 'pom_code', 'NECK_WIDTH');
      await frappe.model.set_value(m4.doctype, m4.name, 'point_of_measure', 'Envelope Neck Width');
      await frappe.model.set_value(m4.doctype, m4.name, 'size', '3-6M');
      await frappe.model.set_value(m4.doctype, m4.name, 'target_dimension_cm', 12.0);
      await frappe.model.set_value(m4.doctype, m4.name, 'tolerance_plus_minus_cm', 0.3);

      cur_frm.refresh_field('bom_lines');
      cur_frm.refresh_field('measurement_specs');
    });

    await saveDoc(page);
    await submitDoc(page);

    const tpName = await page.evaluate(() => cur_frm.doc.name);
    const fabricGross = await page.evaluate(() => cur_frm.doc.total_fabric_required);
    console.log(`[UI SUCCESS] Baby Apparel Tech Pack Submitted: ${tpName} (Total Fabric Gross: ${fabricGross} Mtr)`);
    expect(fabricGross).toBeGreaterThan(0);
  });

  test('STEP 2 - Subcontractor Compliance & Rate Card for Screen Printing via Desk UI', async () => {
    // 1. Job Work Compliance for Screen Printing Vendor
    await page.evaluate(() => frappe.set_route('Form', 'Job Work Compliance', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Job Work Compliance', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('vendor', 'Tirupur Screen Printers & Processors');
      await cur_frm.set_value('valid_till', frappe.datetime.add_days(frappe.datetime.nowdate(), 365));
      await cur_frm.set_value('factory_license_valid', 1);
      await cur_frm.set_value('esic_epf_compliant', 1);
      await cur_frm.set_value('fire_safety_cleared', 1);
      await cur_frm.set_value('child_labor_audit_passed', 1);
      await cur_frm.set_value('minimum_wages_compliant', 1);
      await cur_frm.set_value('remarks', 'Baby garment non-toxic ink & zero child-labor certified.');
    });

    await saveDoc(page);
    const jwcStatus = await page.evaluate(() => cur_frm.doc.compliance_status);
    console.log(`[UI SUCCESS] Job Work Compliance Submitted: Status = ${jwcStatus}`);
    expect(jwcStatus).toBe('Compliant - Approved');

    // 2. Job Work Rate Card for Screen Printing
    const rateCardCode = `RC-PRNT-${Date.now().toString().slice(-4)}`;
    await page.evaluate(() => frappe.set_route('Form', 'Job Work Rate Card', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Job Work Rate Card', { timeout: 15000 });

    await page.evaluate(async (rc) => {
      await cur_frm.set_value('rate_card_code', rc);
      await cur_frm.set_value('vendor', 'Tirupur Screen Printers & Processors');
      await cur_frm.set_value('operation_type', 'Screen Printing');
      await cur_frm.set_value('rate_per_piece', 12.0);
      await cur_frm.set_value('process_loss_allowance_pct', 2.0);
      await cur_frm.set_value('effective_from', frappe.datetime.nowdate());
    }, rateCardCode);

    await saveDoc(page);
    console.log(`[UI SUCCESS] Job Work Rate Card Created: ${rateCardCode}`);
  });

  test('STEP 3 - Subcontracting Outside Printing: Job Work Challan & Job Work Receipt via Desk UI', async () => {
    // Ensure Cut Bundle is in Available status for dispatch
    await page.evaluate(async () => {
      try {
        await frappe.db.set_value('Cut Bundle', 'BDL-BABY-001', 'status', 'Available');
      } catch (e) {}
    });

    // 1. Job Work Challan (Outward Dispatch of Cut Panels for Chest Print)
    await page.evaluate(() => frappe.set_route('Form', 'Job Work Challan', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Job Work Challan', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('supplier', 'Tirupur Screen Printers & Processors');
      await cur_frm.set_value('vendor', 'Tirupur Screen Printers & Processors');
      await cur_frm.set_value('operation_type', 'Screen Printing');
      await cur_frm.set_value('job_work_process', 'Screen Print');
      await cur_frm.set_value('dispatch_date', frappe.datetime.nowdate());
      await cur_frm.set_value('delivery_date', frappe.datetime.add_days(frappe.datetime.nowdate(), 2));

      cur_frm.clear_table('items');
      const row = cur_frm.add_child('items');
      await frappe.model.set_value(row.doctype, row.name, 'bundle_barcode', 'BDL-BABY-001');
      await frappe.model.set_value(row.doctype, row.name, 'style', 'STYLE-BABY-ROMP-01');
      await frappe.model.set_value(row.doctype, row.name, 'colorway', 'Pastel Sage');
      await frappe.model.set_value(row.doctype, row.name, 'panel_count', 50);
      await frappe.model.set_value(row.doctype, row.name, 'gross_weight_kg', 4.5);
      cur_frm.refresh_field('items');
    });

    await saveDoc(page);
    await submitDoc(page);

    const jwcName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Subcontracting Outward Job Work Challan Submitted: ${jwcName}`);

    // 2. Job Work Receipt (Inward of Printed Panels with 1 Damaged Panel Claim)
    await page.evaluate(() => frappe.set_route('Form', 'Job Work Receipt', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Job Work Receipt', { timeout: 15000 });

    await page.evaluate(async (challan) => {
      await cur_frm.set_value('job_work_challan', challan);
      await cur_frm.set_value('supplier', 'Tirupur Screen Printers & Processors');
      await cur_frm.set_value('receipt_date', frappe.datetime.nowdate());
      await cur_frm.set_value('received_panels', 49);
      await cur_frm.set_value('rejected_panels', 1);
      await cur_frm.set_value('damage_reason', 'Print Misregistration');
      await cur_frm.set_value('panel_cost', 85.0);
      await cur_frm.set_value('remarks', 'Baby print Woodland Animals chest print inward. 1 panel misregistered, debit claim logged.');
    }, jwcName);

    await saveDoc(page);
    await submitDoc(page);

    const jwrName = await page.evaluate(() => cur_frm.doc.name);
    const debitClaim = await page.evaluate(() => cur_frm.doc.debit_amount);
    console.log(`[UI SUCCESS] Subcontracting Inward Job Work Receipt Submitted: ${jwrName} (Debit Claim: ₹${debitClaim})`);
    expect(debitClaim).toBe(85.0);
  });

  test('STEP 4 - In-House Baby Romper Stitching Operations, Wages & QA Inspection via Desk UI', async () => {
    // 1. Operation Breakdown with Operator Piece-Rate Wages for Baby Romper
    await page.evaluate(() => frappe.set_route('Form', 'Operation Breakdown', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Operation Breakdown', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('style', 'STYLE-BABY-ROMP-01');
      await cur_frm.set_value('cost_per_minute', 0.15);
      await cur_frm.set_value('total_smv', 8.0);
      cur_frm.clear_table('operations');

      const op1 = cur_frm.add_child('operations');
      await frappe.model.set_value(op1.doctype, op1.name, 'operation_name', 'Envelope Neck Binding & Shoulder Join');
      await frappe.model.set_value(op1.doctype, op1.name, 'machine_type', 'Juki Lockstitch WS-01');
      await frappe.model.set_value(op1.doctype, op1.name, 'smv_minutes', 2.0);
      await frappe.model.set_value(op1.doctype, op1.name, 'operator_piece_rate', 4.0);

      const op2 = cur_frm.add_child('operations');
      await frappe.model.set_value(op2.doctype, op2.name, 'operation_name', 'Crotch Snap Button Placket Stitching');
      await frappe.model.set_value(op2.doctype, op2.name, 'machine_type', 'Kansai Special WS-04');
      await frappe.model.set_value(op2.doctype, op2.name, 'smv_minutes', 3.5);
      await frappe.model.set_value(op2.doctype, op2.name, 'operator_piece_rate', 6.5);

      const op3 = cur_frm.add_child('operations');
      await frappe.model.set_value(op3.doctype, op3.name, 'operation_name', 'Side Seam & Inseam Baby Overlock');
      await frappe.model.set_value(op3.doctype, op3.name, 'machine_type', 'Siruba Overlock WS-02');
      await frappe.model.set_value(op3.doctype, op3.name, 'smv_minutes', 2.5);
      await frappe.model.set_value(op3.doctype, op3.name, 'operator_piece_rate', 5.0);

      cur_frm.refresh_field('operations');
    });

    await saveDoc(page);
    await submitDoc(page);

    const obdName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Baby Romper Operation Breakdown Submitted: ${obdName}`);

    // 2. Sewing Production Entry (Shift 1, Operator Anitha R)
    await page.evaluate(() => frappe.set_route('Form', 'Sewing Production Entry', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sewing Production Entry', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('posting_date', frappe.datetime.nowdate());
      await cur_frm.set_value('sewing_line', 'SEW-LINE-01');
      await cur_frm.set_value('style', 'STYLE-BABY-ROMP-01');
      await cur_frm.set_value('operation', 'Crotch Snap Button Placket Stitching');
      await cur_frm.set_value('operator', 'Anitha R (EMP-003)');
      await cur_frm.set_value('shift', 'Shift 1 (Morning)');
      await cur_frm.set_value('input_quantity', 49);
      await cur_frm.set_value('good_quantity', 48);
      await cur_frm.set_value('rework_quantity', 1);
      await cur_frm.set_value('rejected_quantity', 0);
    });

    await saveDoc(page);
    await submitDoc(page);

    const speName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Baby Romper Sewing Production Entry Submitted: ${speName}`);

    // 3. Sewing Quality & Infant Safety Inspection (Snap Pull Test & Metal Detector)
    await page.evaluate(() => frappe.set_route('Form', 'Sewing Quality Inspection', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sewing Quality Inspection', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('inspection_date', frappe.datetime.nowdate());
      await cur_frm.set_value('sewing_line', 'SEW-LINE-01');
      await cur_frm.set_value('style', 'STYLE-BABY-ROMP-01');
      await cur_frm.set_value('color', 'Pastel Sage');
      await cur_frm.set_value('size', '3-6M');
      await cur_frm.set_value('inspected_quantity', 48);
      await cur_frm.set_value('defect_quantity', 0);
      await cur_frm.set_value('inspection_result', 'Pass');
      await cur_frm.set_value('remarks', 'Baby snap button 90N pull test verified. 9-point metal detector passed.');
    });

    await saveDoc(page);
    await submitDoc(page);

    const sqiName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Baby Romper Infant Safety QA Inspection Submitted: ${sqiName}`);
  });

  test('STEP 5 - Baby Romper Finishing, Ironing & Infant Safety Packing Cartons via Desk UI', async () => {
    // 1. Finishing Process Card (Steam Ironing & Soft Packaging into Finished Goods - BVK)
    await page.evaluate(() => frappe.set_route('Form', 'Finishing Process Card', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Finishing Process Card', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('style', 'STYLE-BABY-ROMP-01');
      await cur_frm.set_value('operation', 'Pressing');
      await cur_frm.set_value('passed_pieces', 48);
      await cur_frm.set_value('operator_name', 'Lakshmi P');
    });

    await saveDoc(page);
    await submitDoc(page);

    const fpcName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Baby Romper Finishing & Ironing Process Card Submitted: ${fpcName}`);

    // 2. Packing Carton (Infant Safety Cleared Export Carton)
    await page.evaluate(() => frappe.set_route('Form', 'Packing Carton', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Packing Carton', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('packing_date', frappe.datetime.nowdate());
      await cur_frm.set_value('carton_number', `CTN-BABY-${Date.now().toString().slice(-4)}`);
      await cur_frm.set_value('style', 'STYLE-BABY-ROMP-01');
      await cur_frm.set_value('color', 'Pastel Sage');
      await cur_frm.set_value('size', '3-6M');
      await cur_frm.set_value('pieces_per_carton', 48);
      await cur_frm.set_value('available_passed_qty', 48);
      await cur_frm.set_value('gross_weight_kg', 9.6);
      await cur_frm.set_value('net_weight_kg', 8.8);
      await cur_frm.set_value('qc_status', 'QC Passed');
    });

    await saveDoc(page);
    await submitDoc(page);

    const ctnName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Baby Romper Export Packing Carton Submitted: ${ctnName}`);
  });

  test('STEP 6 - Global Export Shipment, Remittance & Digital Product Passport (DPP) via Desk UI', async () => {
    // 1. Export Shipment Creation
    await page.evaluate(() => frappe.set_route('Form', 'Export Shipment', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Export Shipment', { timeout: 15000 });

    const cartons = await page.evaluate(async () => {
      return await frappe.db.get_list('Packing Carton', {
        fields: ['name', 'carton_number', 'style', 'color', 'size', 'pieces_per_carton', 'gross_weight_kg'],
        filters: { style: 'STYLE-BABY-ROMP-01' },
        order_by: 'creation desc',
        limit: 1
      });
    });

    await page.evaluate(async (ctns) => {
      await cur_frm.set_value('shipment_number', `EXP-BABY-${Date.now().toString().slice(-4)}`);
      await cur_frm.set_value('container_number', 'MSKU-BABY-9021');
      await cur_frm.set_value('seal_number', 'ML-BABY-3311');
      await cur_frm.set_value('customer', 'Zara Global Retail');
      await cur_frm.set_value('destination_country', 'Spain');
      await cur_frm.set_value('port_of_loading', 'Tuticorin Port (IN)');
      await cur_frm.set_value('port_of_discharge', 'Valencia Port (ES)');

      await cur_frm.set_value('commercial_invoice_ready', 1);
      await cur_frm.set_value('commercial_invoice_number', 'CI-2026-BABY-001');
      await cur_frm.set_value('packing_list_ready', 1);
      await cur_frm.set_value('certificate_of_origin_ready', 1);
      await cur_frm.set_value('bill_of_lading_ready', 1);

      cur_frm.clear_table('cartons');
      for (const c of ctns) {
        const row = cur_frm.add_child('cartons');
        await frappe.model.set_value(row.doctype, row.name, 'carton', c.name);
        await frappe.model.set_value(row.doctype, row.name, 'carton_number', c.carton_number);
        await frappe.model.set_value(row.doctype, row.name, 'style', c.style);
        await frappe.model.set_value(row.doctype, row.name, 'color', c.color);
        await frappe.model.set_value(row.doctype, row.name, 'size', c.size);
        await frappe.model.set_value(row.doctype, row.name, 'pieces', c.pieces_per_carton);
        await frappe.model.set_value(row.doctype, row.name, 'gross_weight_kg', c.gross_weight_kg);
      }
      cur_frm.refresh_field('cartons');
    }, cartons);

    await saveDoc(page);
    await submitDoc(page);

    const shpName = await page.evaluate(() => cur_frm.doc.name);
    const autoDn = await page.evaluate(() => cur_frm.doc.delivery_note);
    console.log(`[UI SUCCESS] Baby Romper Export Shipment Submitted: ${shpName} (Auto Delivery Note: ${autoDn})`);

    // 2. Commercial Export Sales Invoice
    await page.evaluate(() => frappe.set_route('Form', 'Sales Invoice', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sales Invoice', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('company', 'BVK Exports private limited');
      await cur_frm.set_value('customer', 'Zara Global Retail');
      cur_frm.clear_table('items');

      const r1 = cur_frm.add_child('items');
      await frappe.model.set_value(r1.doctype, r1.name, 'item_code', 'GMT-BABY-ROMP-SAGE-3M');
      await frappe.model.set_value(r1.doctype, r1.name, 'qty', 48);
      await frappe.model.set_value(r1.doctype, r1.name, 'rate', 480.0);
      await frappe.model.set_value(r1.doctype, r1.name, 'warehouse', 'Finished Goods - BVK');

      cur_frm.refresh_field('items');
    });

    await saveDoc(page);
    await submitDoc(page);

    const expSiName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Baby Romper Commercial Sales Invoice Submitted: ${expSiName}`);

    // 3. Export Foreign Remittance Payment Entry
    await page.locator('button:has-text("Create"):visible').click();
    await page.getByRole('menuitem', { name: 'Payment', exact: true }).click();
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Payment Entry', { timeout: 15000 });
    await page.evaluate(async () => {
      await cur_frm.set_value('reference_no', `SWIFT-BABY-${Date.now().toString().slice(-4)}`);
      await cur_frm.set_value('reference_date', frappe.datetime.nowdate());
    });
    await saveDoc(page);
    await submitDoc(page);

    const expPeName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Baby Romper Export Remittance Payment Entry Submitted: ${expPeName}`);

    // 4. Digital Product Passport (Product DPP Record) with EU QR Code link
    await page.evaluate(() => frappe.set_route('Form', 'Product DPP Record', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Product DPP Record', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('style', 'STYLE-BABY-ROMP-01');
      await cur_frm.set_value('product_name', 'Organic Cotton Baby Sleepsuit Romper');
      await cur_frm.set_value('fiber_composition', '100% GOTS Certified Organic Cotton');
      await cur_frm.set_value('country_of_origin', 'India');
      await cur_frm.set_value('wash_care_instructions', 'Machine wash delicate 30C, tumble dry low, do not bleach');
      await cur_frm.set_value('gtin_barcode', '8901234567899');
    });

    await saveDoc(page);
    await submitDoc(page);

    const dppName = await page.evaluate(() => cur_frm.doc.name);
    const dppStatus = await page.evaluate(() => cur_frm.doc.completeness_status);
    const dppUrl = await page.evaluate(() => cur_frm.doc.public_verification_url);
    console.log(`[UI SUCCESS] Baby Romper Product DPP Record Submitted: ${dppName} (Status: ${dppStatus}, Verification URL: ${dppUrl})`);
    expect(dppStatus).toBe('Verified & Published');
  });
});
