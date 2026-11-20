const { test, expect } = require('@playwright/test');
const path = require('path');

test.describe.configure({ mode: 'serial' });

test.describe('3-Company Multi-Tier Textile Ecosystem E2E Flow', () => {
  let page;

  async function saveDoc(p) {
    const saveBtn = p.locator('button.primary-action:visible:has-text("Save")');
    await saveBtn.click();
    await p.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 15000 });
  }

  async function submitDoc(p) {
    const submitBtn = p.locator('button.primary-action:visible:has-text("Submit")');
    if (await submitBtn.isVisible()) {
      await submitBtn.click();
      const confirmYes = p.locator('.modal.show button:has-text("Yes"):visible');
      try {
        await confirmYes.waitFor({ state: 'visible', timeout: 3000 });
        await confirmYes.click();
      } catch (e) {}
      await p.waitForFunction(() => cur_frm && cur_frm.doc.docstatus === 1, { timeout: 15000 });
    }
  }

  test.beforeAll(async ({ browser }) => {
    const context = await browser.newContext({
      viewport: { width: 1440, height: 900 }
    });
    page = await context.newPage();
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot, { timeout: 20000 });
  });

  test('STAGE 1 - Company 1 (BVK Spinning Mills): Fibre Intake & Inward via Desk UI', async () => {
    // Navigate to Fibre Inward Form
    await page.evaluate(() => frappe.set_route('Form', 'Fibre Inward', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fibre Inward', { timeout: 15000 });

    // Set values into UI form fields
    await page.evaluate(() => {
      cur_frm.set_value('fibre_lot', 'LOT-COT-2026-001');
      cur_frm.set_value('warehouse', 'Stores - BSM');
      cur_frm.set_value('bales_count', 50);
      cur_frm.set_value('gross_weight_kg', 8500.0);
      cur_frm.set_value('tare_weight_kg', 0.0);
      cur_frm.set_value('delivery_note_no', 'DN-GIN-GUJ-001');
    });

    await saveDoc(page);
    await submitDoc(page);

    const docName = await page.evaluate(() => cur_frm.doc.name);
    const docStatus = await page.evaluate(() => cur_frm.doc.docstatus);
    console.log(`[UI SUCCESS] Fibre Inward Submitted: ${docName} (Status: ${docStatus})`);
    expect(docStatus).toBe(1);

    // Take screenshot of submitted form
    await page.screenshot({ path: 'test-results/c1_fibre_inward_submitted.png', fullPage: true });
  });

  test('STAGE 1 - Company 1 (BVK Spinning Mills): Blend Order & Blend Issue via Desk UI', async () => {
    // 1. Create Blend Order
    await page.evaluate(() => frappe.set_route('Form', 'Blend Order', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Blend Order', { timeout: 15000 });

    await page.evaluate(() => {
      cur_frm.set_value('blend_recipe', 'REC-30S-COMBED-100COT');
      cur_frm.set_value('warehouse', 'Stores - BSM');
      cur_frm.set_value('planned_quantity_kg', 8500.0);
      cur_frm.set_value('total_bales_planned', 50);
    });

    await saveDoc(page);
    await submitDoc(page);

    const blendOrderName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Blend Order Submitted: ${blendOrderName}`);

    // 2. Create Blend Issue
    await page.evaluate(() => frappe.set_route('Form', 'Blend Issue', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Blend Issue', { timeout: 15000 });

    await page.evaluate((bo) => {
      cur_frm.set_value('blend_order', bo);
      cur_frm.set_value('fibre_lot', 'LOT-COT-2026-001');
      cur_frm.set_value('source_warehouse', 'Stores - BSM');
      cur_frm.set_value('target_warehouse', 'Work In Progress - BSM');
      cur_frm.set_value('bales_issued', 50);
      cur_frm.set_value('net_weight_issued_kg', 8500.0);
    }, blendOrderName);

    await saveDoc(page);
    await submitDoc(page);

    const blendIssueName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Blend Issue Submitted: ${blendIssueName}`);
    await page.screenshot({ path: 'test-results/c1_blend_issue_submitted.png', fullPage: true });
  });

  test('STAGE 1 - Company 1 (BVK Spinning Mills): Work Order & Spinning Yarn Manufacture via Desk UI', async () => {
    // 0. Ensure Batch for Yarn in Desk UI if not exists
    const batchExists = await page.evaluate(async () => {
      return await frappe.db.exists('Batch', 'LOT-YRN-2026-001');
    });
    if (!batchExists) {
      await page.evaluate(() => frappe.set_route('Form', 'Batch', 'new'));
      await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Batch', { timeout: 15000 });
      await page.evaluate(() => {
        cur_frm.set_value('batch_id', 'LOT-YRN-2026-001');
        cur_frm.set_value('item', 'YARN-30S-COMB-100COT');
      });
      await saveDoc(page);
      console.log('[UI SUCCESS] Batch LOT-YRN-2026-001 Created via Desk UI');
    }

    // 1. Create Work Order for Spinning
    await page.evaluate(() => frappe.set_route('Form', 'Work Order', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Work Order', { timeout: 15000 });

    await page.evaluate(() => {
      cur_frm.set_value('company', 'BVK Spinning Mills Private Limited');
      cur_frm.set_value('production_item', 'YARN-30S-COMB-100COT');
      cur_frm.set_value('bom_no', 'BOM-YARN-30S-COMB-100COT-002');
      cur_frm.set_value('qty', 7400.0);
      cur_frm.set_value('source_warehouse', 'Work In Progress - BSM');
      cur_frm.set_value('wip_warehouse', 'Work In Progress - BSM');
      cur_frm.set_value('fg_warehouse', 'Finished Goods - BSM');
      cur_frm.set_value('skip_transfer', 1);
    });

    await saveDoc(page);
    await submitDoc(page);

    const woName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Spinning Work Order Submitted: ${woName}`);

    // 2. Click "Finish" button on Work Order to create Manufacture Stock Entry
    await page.evaluate(() => {
      erpnext.work_order.make_se(cur_frm, 'Manufacture');
    });

    // Handle "Select Quantity" dialog
    const createBtn = page.locator('.modal.show button:has-text("Create"):visible');
    await createBtn.waitFor({ state: 'visible', timeout: 5000 });
    await createBtn.click();

    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Stock Entry', { timeout: 15000 });
    await page.evaluate(() => {
      // Set batch for output yarn
      const fgRow = cur_frm.doc.items.find(i => i.is_finished_item);
      if (fgRow) {
        frappe.model.set_value(fgRow.doctype, fgRow.name, 'batch_no', 'LOT-YRN-2026-001');
      }
    });

    await saveDoc(page);
    await submitDoc(page);

    const seName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Spinning Manufacture Stock Entry Submitted: ${seName}`);
    await page.screenshot({ path: 'test-results/c1_spinning_manufacture_submitted.png', fullPage: true });
  });

  test('STAGE 1 - Company 1 (BVK Spinning Mills): Inter-Company Yarn Sale via Desk UI', async () => {
    // 1. Create Delivery Note for Yarn to Company 2
    await page.evaluate(() => frappe.set_route('Form', 'Delivery Note', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Delivery Note', { timeout: 15000 });

    await page.evaluate(async () => {
      cur_frm.set_value('company', 'BVK Spinning Mills Private Limited');
      cur_frm.set_value('customer', 'BVK Textiles & Processing Private Limited');
      cur_frm.clear_table('items');
      const row = cur_frm.add_child('items');
      await frappe.model.set_value(row.doctype, row.name, 'item_code', 'YARN-30S-COMB-100COT');
      await frappe.model.set_value(row.doctype, row.name, 'qty', 500.0);
      await frappe.model.set_value(row.doctype, row.name, 'rate', 260.0);
      await frappe.model.set_value(row.doctype, row.name, 'warehouse', 'Finished Goods - BSM');
      await frappe.model.set_value(row.doctype, row.name, 'batch_no', 'LOT-YRN-2026-001');
      cur_frm.refresh_field('items');
    });

    await saveDoc(page);
    await submitDoc(page);

    const dnName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Yarn Delivery Note Submitted: ${dnName}`);
    await page.screenshot({ path: 'test-results/c1_yarn_delivery_note_submitted.png', fullPage: true });

    // 2. Create Sales Invoice from Delivery Note
    await page.evaluate(() => {
      frappe.model.open_mapped_doc({
        method: 'erpnext.stock.doctype.delivery_note.delivery_note.make_sales_invoice',
        frm: cur_frm
      });
    });

    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sales Invoice', { timeout: 15000 });
    await saveDoc(page);
    await submitDoc(page);

    const siName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Yarn Sales Invoice Submitted: ${siName}`);

    // 3. Create Payment Entry for Yarn via Desk UI Action
    await page.locator('button:has-text("Create"):visible').click();
    await page.getByRole('menuitem', { name: 'Payment', exact: true }).click();

    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Payment Entry', { timeout: 15000 });
    await saveDoc(page);
    await submitDoc(page);

    const peName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Yarn Payment Entry Submitted: ${peName}`);
    await page.screenshot({ path: 'test-results/c1_yarn_payment_entry_submitted.png', fullPage: true });
  });

  test('STAGE 2 - Company 2 (BVK Textiles & Processing): Dyeing Chemical Procurement via Desk UI', async () => {
    // 1. Inward Dyeing Chemicals from Atul Specialty Chemicals
    await page.evaluate(() => frappe.set_route('Form', 'Purchase Receipt', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Purchase Receipt', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('company', 'BVK Textiles & Processing Private Limited');
      await cur_frm.set_value('supplier', 'Atul Specialty Chemicals Limited');
      cur_frm.clear_table('items');

      const chems = [
        { code: 'CHEM-DYE-REACT-BLU-19', qty: 10.0, rate: 450.0 },
        { code: 'CHEM-SALT-GLAUBER', qty: 50.0, rate: 25.0 },
        { code: 'CHEM-SODA-ASH-DENSE', qty: 20.0, rate: 35.0 }
      ];

      for (const c of chems) {
        const row = cur_frm.add_child('items');
        await frappe.model.set_value(row.doctype, row.name, 'item_code', c.code);
        await frappe.model.set_value(row.doctype, row.name, 'qty', c.qty);
        await frappe.model.set_value(row.doctype, row.name, 'rate', c.rate);
        await frappe.model.set_value(row.doctype, row.name, 'warehouse', 'Stores - BTP');
      }
      cur_frm.refresh_field('items');
    });

    await saveDoc(page);
    await submitDoc(page);

    const prChemName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Dyeing Chemicals Purchase Receipt Submitted: ${prChemName}`);

    // 2. Create Purchase Invoice
    await page.locator('button:has-text("Create"):visible').click();
    await page.getByRole('menuitem', { name: 'Purchase Invoice', exact: true }).click();
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Purchase Invoice', { timeout: 15000 });
    await saveDoc(page);
    await submitDoc(page);

    const piChemName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Dyeing Chemicals Purchase Invoice Submitted: ${piChemName}`);

    // 3. Make Payment to Chemical Supplier
    await page.locator('button:has-text("Create"):visible').click();
    await page.getByRole('menuitem', { name: 'Payment', exact: true }).click();
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Payment Entry', { timeout: 15000 });
    await saveDoc(page);
    await submitDoc(page);

    const peChemName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Dyeing Chemicals Payment Entry Submitted: ${peChemName}`);
  });

  test('STAGE 2 - Company 2 (BVK Textiles & Processing): Inter-Company Yarn Inward via Desk UI', async () => {
    // 1. Inward Yarn from Company 1 (BVK Spinning Mills)
    await page.evaluate(() => frappe.set_route('Form', 'Purchase Receipt', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Purchase Receipt', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('company', 'BVK Textiles & Processing Private Limited');
      await cur_frm.set_value('supplier', 'BVK Spinning Mills Private Limited');
      cur_frm.clear_table('items');

      const row = cur_frm.add_child('items');
      await frappe.model.set_value(row.doctype, row.name, 'item_code', 'YARN-30S-COMB-100COT');
      await frappe.model.set_value(row.doctype, row.name, 'qty', 500.0);
      await frappe.model.set_value(row.doctype, row.name, 'rate', 260.0);
      await frappe.model.set_value(row.doctype, row.name, 'warehouse', 'Stores - BTP');
      cur_frm.refresh_field('items');
    });

    await saveDoc(page);
    await submitDoc(page);

    const prYarnName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Yarn Purchase Receipt Submitted: ${prYarnName}`);

    // 2. Create Purchase Invoice
    await page.locator('button:has-text("Create"):visible').click();
    await page.getByRole('menuitem', { name: 'Purchase Invoice', exact: true }).click();
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Purchase Invoice', { timeout: 15000 });
    await saveDoc(page);
    await submitDoc(page);

    const piYarnName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Yarn Purchase Invoice Submitted: ${piYarnName}`);

    // 3. Make Payment to Company 1
    await page.locator('button:has-text("Create"):visible').click();
    await page.getByRole('menuitem', { name: 'Payment', exact: true }).click();
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Payment Entry', { timeout: 15000 });
    await saveDoc(page);
    await submitDoc(page);

    const peYarnName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Yarn Inter-Company Payment Entry Submitted: ${peYarnName}`);
  });

  test('STAGE 2 - Company 2 (BVK Textiles & Processing): Greige Fabric Knitting & Wet Processing Dyeing Batch via Desk UI', async () => {
    // 1. Create Fabric Roll in Stores - BTP
    const rollId = `ROLL-SJ-${Date.now().toString().slice(-6)}`;
    await page.evaluate(() => frappe.set_route('Form', 'Fabric Roll', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Fabric Roll', { timeout: 15000 });

    await page.evaluate((rId) => {
      cur_frm.set_value('roll_barcode', rId);
      cur_frm.set_value('fabric_item', 'FAB-SJ-180GSM');
      cur_frm.set_value('status', 'Available');
      cur_frm.set_value('gross_weight_kg', 25.0);
      cur_frm.set_value('tare_weight_kg', 0.5);
      cur_frm.set_value('net_weight_kg', 24.5);
      cur_frm.set_value('length_meters', 75.0);
      cur_frm.set_value('measured_gsm', 180.0);
      cur_frm.set_value('cuttable_width_cm', 152.0);
      cur_frm.set_value('current_warehouse', 'Stores - BTP');
    }, rollId);

    await saveDoc(page);
    console.log(`[UI SUCCESS] Fabric Roll Created: ${rollId}`);

    // 2. Create Dyeing Batch Card
    await page.evaluate(() => frappe.set_route('Form', 'Dyeing Batch Card', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Dyeing Batch Card', { timeout: 15000 });

    await page.evaluate(async (rId) => {
      await cur_frm.set_value('dyeing_machine', 'DYE-SF-01');
      await cur_frm.set_value('recipe', 'REC-DYE-NAVY-01');
      await cur_frm.set_value('liquor_ratio', '1:8');
      
      cur_frm.clear_table('rolls');
      const r = cur_frm.add_child('rolls');
      await frappe.model.set_value(r.doctype, r.name, 'fabric_roll', rId);
      await frappe.model.set_value(r.doctype, r.name, 'net_weight_kg', 24.5);
      cur_frm.refresh_field('rolls');
    }, rollId);

    await page.waitForTimeout(1000);
    await saveDoc(page);
    await submitDoc(page);

    const dbcName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Dyeing Batch Card Submitted: ${dbcName}`);

    // 3. Stock Entry (Material Receipt) for Finished Dyed Fabric in Stores - BTP
    await page.evaluate(() => frappe.set_route('Form', 'Stock Entry', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Stock Entry', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('company', 'BVK Textiles & Processing Private Limited');
      await cur_frm.set_value('stock_entry_type', 'Material Receipt');
      cur_frm.clear_table('items');
      const row = cur_frm.add_child('items');
      await frappe.model.set_value(row.doctype, row.name, 'item_code', 'FAB-SJ-180GSM');
      await frappe.model.set_value(row.doctype, row.name, 'qty', 24.5);
      await frappe.model.set_value(row.doctype, row.name, 'basic_rate', 320.0);
      await frappe.model.set_value(row.doctype, row.name, 't_warehouse', 'Stores - BTP');
      cur_frm.refresh_field('items');
    });

    await saveDoc(page);
    await submitDoc(page);
    console.log('[UI SUCCESS] Dyed Fabric Material Receipt in Stores - BTP Submitted');

    // 4. Inter-Company Sale of Dyed Fabric to Company 3 (BVK Exports private limited)
    await page.evaluate(() => frappe.set_route('Form', 'Delivery Note', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Delivery Note', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('company', 'BVK Textiles & Processing Private Limited');
      await cur_frm.set_value('customer', 'BVK Exports private limited');
      cur_frm.clear_table('items');
      const row = cur_frm.add_child('items');
      await frappe.model.set_value(row.doctype, row.name, 'item_code', 'FAB-SJ-180GSM');
      await frappe.model.set_value(row.doctype, row.name, 'qty', 24.5);
      await frappe.model.set_value(row.doctype, row.name, 'rate', 420.0);
      await frappe.model.set_value(row.doctype, row.name, 'warehouse', 'Stores - BTP');
      cur_frm.refresh_field('items');
    });

    await saveDoc(page);
    await submitDoc(page);

    const dnFabName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Fabric Delivery Note Submitted: ${dnFabName}`);

    // 5. Create Sales Invoice & Payment for Fabric
    await page.evaluate(() => {
      frappe.model.open_mapped_doc({
        method: 'erpnext.stock.doctype.delivery_note.delivery_note.make_sales_invoice',
        frm: cur_frm
      });
    });

    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sales Invoice', { timeout: 15000 });
    await saveDoc(page);
    await submitDoc(page);

    const siFabName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Fabric Sales Invoice Submitted: ${siFabName}`);

    await page.locator('button:has-text("Create"):visible').click();
    await page.getByRole('menuitem', { name: 'Payment', exact: true }).click();
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Payment Entry', { timeout: 15000 });
    await saveDoc(page);
    await submitDoc(page);

    const peFabName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Fabric Payment Entry Submitted: ${peFabName}`);
  });

  test('STAGE 3 - Company 3 (BVK Exports): Inter-Company Fabric Inward & Settlement via Desk UI', async () => {
    // 1. Inward Fabric from Company 2 into BVK Exports Stores
    await page.evaluate(() => frappe.set_route('Form', 'Purchase Receipt', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Purchase Receipt', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('company', 'BVK Exports private limited');
      await cur_frm.set_value('supplier', 'BVK Textiles & Processing Private Limited');
      cur_frm.clear_table('items');
      const row = cur_frm.add_child('items');
      await frappe.model.set_value(row.doctype, row.name, 'item_code', 'FAB-SJ-180GSM');
      await frappe.model.set_value(row.doctype, row.name, 'qty', 24.5);
      await frappe.model.set_value(row.doctype, row.name, 'rate', 480.0);
      await frappe.model.set_value(row.doctype, row.name, 'warehouse', 'Stores - BVK');
      cur_frm.refresh_field('items');
    });

    await saveDoc(page);
    await submitDoc(page);

    const prFabName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Fabric Purchase Receipt Submitted in BVK Exports: ${prFabName}`);

    // 2. Create Purchase Invoice for Fabric
    await page.evaluate(() => {
      frappe.model.open_mapped_doc({
        method: 'erpnext.stock.doctype.purchase_receipt.purchase_receipt.make_purchase_invoice',
        frm: cur_frm
      });
    });

    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Purchase Invoice', { timeout: 15000 });
    await saveDoc(page);
    await submitDoc(page);

    const piFabName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Fabric Purchase Invoice Submitted in BVK Exports: ${piFabName}`);

    // 3. Create Payment Entry for Fabric
    await page.locator('button:has-text("Create"):visible').click();
    await page.getByRole('menuitem', { name: 'Payment', exact: true }).click();
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Payment Entry', { timeout: 15000 });
    await page.evaluate(async () => {
      await cur_frm.set_value('reference_no', `NEFT-FAB-${Date.now().toString().slice(-4)}`);
      await cur_frm.set_value('reference_date', frappe.datetime.nowdate());
    });
    await saveDoc(page);
    await submitDoc(page);

    const peBvkFabName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Fabric Inter-Company Payment Entry Submitted: ${peBvkFabName}`);
  });

  test('STAGE 3 - Company 3 (BVK Exports): Multi-Style Operations Breakdown & Job Work Rates via Desk UI', async () => {
    // 1. Operation Breakdown for Style 1: Crew T-Shirt (STYLE-CREW-TEE-01)
    await page.evaluate(() => frappe.set_route('Form', 'Operation Breakdown', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Operation Breakdown', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('style', 'STYLE-CREW-TEE-01');
      await cur_frm.set_value('cost_per_minute', 0.15);
      await cur_frm.set_value('total_smv', 10.0);
      cur_frm.clear_table('operations');

      const op1 = cur_frm.add_child('operations');
      await frappe.model.set_value(op1.doctype, op1.name, 'operation_name', 'Rib Collar Attachment');
      await frappe.model.set_value(op1.doctype, op1.name, 'machine_type', 'Juki Lockstitch WS-01');
      await frappe.model.set_value(op1.doctype, op1.name, 'smv_minutes', 2.5);
      await frappe.model.set_value(op1.doctype, op1.name, 'operator_piece_rate', 4.5);

      const op2 = cur_frm.add_child('operations');
      await frappe.model.set_value(op2.doctype, op2.name, 'operation_name', 'Sleeve Hemming & Join');
      await frappe.model.set_value(op2.doctype, op2.name, 'machine_type', 'Siruba Overlock WS-02');
      await frappe.model.set_value(op2.doctype, op2.name, 'smv_minutes', 3.0);
      await frappe.model.set_value(op2.doctype, op2.name, 'operator_piece_rate', 5.0);

      const op3 = cur_frm.add_child('operations');
      await frappe.model.set_value(op3.doctype, op3.name, 'operation_name', 'Side Seam & Bottom Hem');
      await frappe.model.set_value(op3.doctype, op3.name, 'machine_type', 'Flatlock Station WS-03');
      await frappe.model.set_value(op3.doctype, op3.name, 'smv_minutes', 4.5);
      await frappe.model.set_value(op3.doctype, op3.name, 'operator_piece_rate', 6.5);

      cur_frm.refresh_field('operations');
    });

    await saveDoc(page);
    await submitDoc(page);

    const obd1Name = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Crew T-Shirt Operation Breakdown Submitted: ${obd1Name}`);

    // 2. Operation Breakdown for Style 2: Cotton Chino Pant (STYLE-CHINO-PNT-01)
    await page.evaluate(() => frappe.set_route('Form', 'Operation Breakdown', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Operation Breakdown', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('style', 'STYLE-CHINO-PNT-01');
      await cur_frm.set_value('cost_per_minute', 0.15);
      await cur_frm.set_value('total_smv', 18.0);
      cur_frm.clear_table('operations');

      const op1 = cur_frm.add_child('operations');
      await frappe.model.set_value(op1.doctype, op1.name, 'operation_name', 'Front Slant Pocket Assembly');
      await frappe.model.set_value(op1.doctype, op1.name, 'machine_type', 'Juki Lockstitch WS-01');
      await frappe.model.set_value(op1.doctype, op1.name, 'smv_minutes', 5.0);
      await frappe.model.set_value(op1.doctype, op1.name, 'operator_piece_rate', 8.0);

      const op2 = cur_frm.add_child('operations');
      await frappe.model.set_value(op2.doctype, op2.name, 'operation_name', 'Fly Zipper & Inseam Stitching');
      await frappe.model.set_value(op2.doctype, op2.name, 'machine_type', 'Kansai Special WS-04');
      await frappe.model.set_value(op2.doctype, op2.name, 'smv_minutes', 6.5);
      await frappe.model.set_value(op2.doctype, op2.name, 'operator_piece_rate', 10.5);

      const op3 = cur_frm.add_child('operations');
      await frappe.model.set_value(op3.doctype, op3.name, 'operation_name', 'Waistband Attaching & Loop Stitching');
      await frappe.model.set_value(op3.doctype, op3.name, 'machine_type', 'Juki Lockstitch WS-01');
      await frappe.model.set_value(op3.doctype, op3.name, 'smv_minutes', 6.5);
      await frappe.model.set_value(op3.doctype, op3.name, 'operator_piece_rate', 11.5);

      cur_frm.refresh_field('operations');
    });

    await saveDoc(page);
    await submitDoc(page);

    const obd2Name = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Cotton Chino Pant Operation Breakdown Submitted: ${obd2Name}`);
  });

  test('STAGE 3 - Company 3 (BVK Exports): Sewing Floor Execution, Operator Piece-Rate Wages & QA Inspection via Desk UI', async () => {
    // 1. Sewing Production Entry - T-Shirt Assembly (Line 1, Ramesh Kumar)
    await page.evaluate(() => frappe.set_route('Form', 'Sewing Production Entry', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sewing Production Entry', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('sewing_line', 'SEW-LINE-01');
      await cur_frm.set_value('style', 'STYLE-CREW-TEE-01');
      await cur_frm.set_value('operation', 'Rib Collar Attachment');
      await cur_frm.set_value('operator', 'Ramesh Kumar (EMP-001)');
      await cur_frm.set_value('shift', 'Shift 1 (Morning)');
      await cur_frm.set_value('input_quantity', 24);
      await cur_frm.set_value('good_quantity', 24);
      await cur_frm.set_value('rework_quantity', 0);
      await cur_frm.set_value('rejected_quantity', 0);
    });

    await saveDoc(page);
    await submitDoc(page);

    const spe1Name = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] T-Shirt Sewing Production Entry Submitted: ${spe1Name}`);

    // 2. Sewing Production Entry - Chino Pant Assembly (Line 2, Priya S)
    await page.evaluate(() => frappe.set_route('Form', 'Sewing Production Entry', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sewing Production Entry', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('sewing_line', 'SEW-LINE-02');
      await cur_frm.set_value('style', 'STYLE-CHINO-PNT-01');
      await cur_frm.set_value('operation', 'Waistband Attaching & Loop Stitching');
      await cur_frm.set_value('operator', 'Priya S (EMP-002)');
      await cur_frm.set_value('shift', 'Shift 1 (Morning)');
      await cur_frm.set_value('input_quantity', 25);
      await cur_frm.set_value('good_quantity', 25);
      await cur_frm.set_value('rework_quantity', 0);
      await cur_frm.set_value('rejected_quantity', 0);
    });

    await saveDoc(page);
    await submitDoc(page);

    const spe2Name = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Chino Pant Sewing Production Entry Submitted: ${spe2Name}`);

    // 3. Sewing Quality Inspection - T-Shirt End-of-line Pass
    await page.evaluate(() => frappe.set_route('Form', 'Sewing Quality Inspection', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sewing Quality Inspection', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('sewing_line', 'SEW-LINE-01');
      await cur_frm.set_value('style', 'STYLE-CREW-TEE-01');
      await cur_frm.set_value('color', 'Navy');
      await cur_frm.set_value('size', 'M');
      await cur_frm.set_value('inspected_quantity', 24);
      await cur_frm.set_value('defect_quantity', 0);
      await cur_frm.set_value('inspection_result', 'Pass');
      await cur_frm.set_value('remarks', 'AQL 1.5 standards verified - Zero critical defects.');
    });

    await saveDoc(page);
    await submitDoc(page);

    const sqi1Name = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] T-Shirt Sewing Quality Inspection Submitted: ${sqi1Name}`);

    // 4. Sewing Quality Inspection - Chino Pant End-of-line Pass
    await page.evaluate(() => frappe.set_route('Form', 'Sewing Quality Inspection', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sewing Quality Inspection', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('sewing_line', 'SEW-LINE-02');
      await cur_frm.set_value('style', 'STYLE-CHINO-PNT-01');
      await cur_frm.set_value('color', 'Khaki');
      await cur_frm.set_value('size', '32');
      await cur_frm.set_value('inspected_quantity', 25);
      await cur_frm.set_value('defect_quantity', 0);
      await cur_frm.set_value('inspection_result', 'Pass');
      await cur_frm.set_value('remarks', 'Chino seam tension and zipper alignment verified.');
    });

    await saveDoc(page);
    await submitDoc(page);

    const sqi2Name = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Chino Pant Sewing Quality Inspection Submitted: ${sqi2Name}`);
  });

  test('STAGE 3 - Company 3 (BVK Exports): Garment Finishing & Multi-Style Export Packing via Desk UI', async () => {
    // 1. Finishing Process Card - T-Shirt (Trimming & Ironing into Finished Goods - BVK)
    await page.evaluate(() => frappe.set_route('Form', 'Finishing Process Card', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Finishing Process Card', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('style', 'STYLE-CREW-TEE-01');
      await cur_frm.set_value('operation', 'Pressing');
      await cur_frm.set_value('passed_pieces', 24);
      await cur_frm.set_value('operator_name', 'Murugan K');
    });

    await saveDoc(page);
    await submitDoc(page);

    const fpc1Name = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] T-Shirt Finishing Process Card Submitted: ${fpc1Name}`);

    // 2. Finishing Process Card - Chino Pant (Pressing into Finished Goods - BVK)
    await page.evaluate(() => frappe.set_route('Form', 'Finishing Process Card', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Finishing Process Card', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('style', 'STYLE-CHINO-PNT-01');
      await cur_frm.set_value('operation', 'Pressing');
      await cur_frm.set_value('passed_pieces', 25);
      await cur_frm.set_value('operator_name', 'Suresh M');
    });

    await saveDoc(page);
    await submitDoc(page);

    const fpc2Name = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Chino Pant Finishing Process Card Submitted: ${fpc2Name}`);

    // 3. Packing Carton 1 - T-Shirts (CTN-2026-001)
    await page.evaluate(() => frappe.set_route('Form', 'Packing Carton', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Packing Carton', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('carton_number', `CTN-TEE-${Date.now().toString().slice(-4)}`);
      await cur_frm.set_value('style', 'STYLE-CREW-TEE-01');
      await cur_frm.set_value('color', 'Navy');
      await cur_frm.set_value('size', 'M');
      await cur_frm.set_value('pieces_per_carton', 24);
      await cur_frm.set_value('available_passed_qty', 24);
      await cur_frm.set_value('gross_weight_kg', 4.8);
      await cur_frm.set_value('net_weight_kg', 4.3);
      await cur_frm.set_value('qc_status', 'QC Passed');
    });

    await saveDoc(page);
    await submitDoc(page);

    const ctn1Name = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] T-Shirt Export Packing Carton Submitted: ${ctn1Name}`);

    // 4. Packing Carton 2 - Chino Pants (CTN-2026-002)
    await page.evaluate(() => frappe.set_route('Form', 'Packing Carton', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Packing Carton', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('carton_number', `CTN-PNT-${Date.now().toString().slice(-4)}`);
      await cur_frm.set_value('style', 'STYLE-CHINO-PNT-01');
      await cur_frm.set_value('color', 'Khaki');
      await cur_frm.set_value('size', '32');
      await cur_frm.set_value('pieces_per_carton', 25);
      await cur_frm.set_value('available_passed_qty', 25);
      await cur_frm.set_value('gross_weight_kg', 12.5);
      await cur_frm.set_value('net_weight_kg', 11.8);
      await cur_frm.set_value('qc_status', 'QC Passed');
    });

    await saveDoc(page);
    await submitDoc(page);

    const ctn2Name = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Chino Pant Export Packing Carton Submitted: ${ctn2Name}`);
  });

  test('STAGE 3 - Company 3 (BVK Exports): Global Export Shipment, Invoicing, Payment & DPP via Desk UI', async () => {
    // 1. Export Shipment Creation & Gate Clearance
    await page.evaluate(() => frappe.set_route('Form', 'Export Shipment', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Export Shipment', { timeout: 15000 });

    // Find the latest packing cartons
    const cartons = await page.evaluate(async () => {
      const res = await frappe.db.get_list('Packing Carton', {
        fields: ['name', 'carton_number', 'style', 'color', 'size', 'pieces_per_carton', 'gross_weight_kg'],
        order_by: 'creation desc',
        limit: 2
      });
      return res;
    });

    await page.evaluate(async (ctns) => {
      await cur_frm.set_value('shipment_number', `EXP-SHP-${Date.now().toString().slice(-4)}`);
      await cur_frm.set_value('container_number', 'MSKU-908124-7');
      await cur_frm.set_value('seal_number', 'ML-IN-88992');
      await cur_frm.set_value('customer', 'Zara Global Retail');
      await cur_frm.set_value('destination_country', 'Spain');
      await cur_frm.set_value('port_of_loading', 'Tuticorin Port (IN)');
      await cur_frm.set_value('port_of_discharge', 'Valencia Port (ES)');

      // Set mandatory compliance checklist
      await cur_frm.set_value('commercial_invoice_ready', 1);
      await cur_frm.set_value('commercial_invoice_number', 'CI-2026-ES-001');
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
    console.log(`[UI SUCCESS] Export Shipment Submitted: ${shpName} (Auto Delivery Note: ${autoDn})`);

    // 2. Commercial Sales Invoice for Global Export
    await page.evaluate(() => frappe.set_route('Form', 'Sales Invoice', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sales Invoice', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('company', 'BVK Exports private limited');
      await cur_frm.set_value('customer', 'Zara Global Retail');
      cur_frm.clear_table('items');

      const r1 = cur_frm.add_child('items');
      await frappe.model.set_value(r1.doctype, r1.name, 'item_code', 'GMT-CREW-TEE-NAVY-M');
      await frappe.model.set_value(r1.doctype, r1.name, 'qty', 24);
      await frappe.model.set_value(r1.doctype, r1.name, 'rate', 650.0);
      await frappe.model.set_value(r1.doctype, r1.name, 'warehouse', 'Finished Goods - BVK');

      const r2 = cur_frm.add_child('items');
      await frappe.model.set_value(r2.doctype, r2.name, 'item_code', 'GMT-CHINO-PNT-KHAKI-32');
      await frappe.model.set_value(r2.doctype, r2.name, 'qty', 25);
      await frappe.model.set_value(r2.doctype, r2.name, 'rate', 1250.0);
      await frappe.model.set_value(r2.doctype, r2.name, 'warehouse', 'Finished Goods - BVK');

      cur_frm.refresh_field('items');
    });

    await saveDoc(page);
    await submitDoc(page);

    const expSiName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Commercial Export Sales Invoice Submitted: ${expSiName}`);

    // 3. Export Remittance Payment Entry
    await page.locator('button:has-text("Create"):visible').click();
    await page.getByRole('menuitem', { name: 'Payment', exact: true }).click();
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Payment Entry', { timeout: 15000 });
    await page.evaluate(async () => {
      await cur_frm.set_value('reference_no', `SWIFT-EUR-${Date.now().toString().slice(-4)}`);
      await cur_frm.set_value('reference_date', frappe.datetime.nowdate());
    });
    await saveDoc(page);
    await submitDoc(page);

    const expPeName = await page.evaluate(() => cur_frm.doc.name);
    console.log(`[UI SUCCESS] Export Remittance Payment Entry Submitted: ${expPeName}`);

    // 4. Digital Product Passport (Product DPP Record) with EU QR Code link
    await page.evaluate(() => frappe.set_route('Form', 'Product DPP Record', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Product DPP Record', { timeout: 15000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('style', 'STYLE-CREW-TEE-01');
      await cur_frm.set_value('product_name', 'Organic Cotton Crew Neck T-Shirt');
      await cur_frm.set_value('fiber_composition', '100% Organic Shankar-6 Cotton');
      await cur_frm.set_value('country_of_origin', 'India');
      await cur_frm.set_value('wash_care_instructions', 'Machine wash cold 30C, tumble dry low, warm iron');
      await cur_frm.set_value('gtin_barcode', '8901234567890');
    });

    await saveDoc(page);
    await submitDoc(page);

    const dppName = await page.evaluate(() => cur_frm.doc.name);
    const dppStatus = await page.evaluate(() => cur_frm.doc.completeness_status);
    const dppUrl = await page.evaluate(() => cur_frm.doc.public_verification_url);
    console.log(`[UI SUCCESS] Product DPP Record Submitted: ${dppName} (Status: ${dppStatus}, Verification URL: ${dppUrl})`);
    expect(dppStatus).toBe('Verified & Published');
  });
});
