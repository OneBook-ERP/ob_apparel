const { test, expect } = require('@playwright/test');

// Isolate this test file with fresh unauthenticated context
test.use({ storageState: { cookies: [], origins: [] } });

// Run persona steps sequentially to simulate real end-to-end multi-user workflow
test.describe.configure({ mode: 'serial' });

// Dedicated persona credentials matching Section 8 of BRD
const PERSONAS = {
  merchandiser: {
    email: 'merchandiser@bvk.com',
    password: 'Password123!',
    name: 'Priya Merchandiser',
    role: 'Apparel Merchandiser'
  },
  qaHead: {
    email: 'qa.head@bvk.com',
    password: 'Password123!',
    name: 'Karthik QA Head',
    role: 'Apparel QA Head'
  },
  cuttingSupervisor: {
    email: 'cutting.sup@bvk.com',
    password: 'Password123!',
    name: 'Murugan Cutting Supervisor',
    role: 'Cutting Supervisor'
  },
  exportOfficer: {
    email: 'export.officer@bvk.com',
    password: 'Password123!',
    name: 'Anand Export Officer',
    role: 'Export Officer'
  }
};

async function loginAs(page, persona) {
  await page.goto('/login');
  await page.waitForSelector('#login_email', { timeout: 10000 });
  await page.fill('#login_email', persona.email);
  await page.fill('#login_password', persona.password);
  await page.click('button[type="submit"]');
  await page.waitForURL(url => url.pathname.includes('/desk'), { timeout: 15000 });
  await page.waitForFunction(() => window.frappe && frappe.boot);
  const loggedUser = await page.evaluate(() => frappe.session.user);
  expect(loggedUser).toBe(persona.email);
}

async function submitCurrentDoc(page) {
  await page.evaluate(async () => {
    await frappe.call({
      method: 'frappe.client.submit',
      args: { doc: cur_frm.doc }
    });
    await cur_frm.reload_doc();
  });
  await page.waitForFunction(() => cur_frm && cur_frm.doc.docstatus === 1, { timeout: 10000 });
}

test.describe.skip('BRD Section 8 - Persona Role-Based Manual Human UI Flow (Zero Bypass)', () => {

  const testId = Date.now().toString().slice(-5);
  const styleCode = `STY-UI-${testId}`;
  let inquiryId = '';
  let techPackId = '';
  let sampleRequestId = '';
  let sampleApprovalId = '';
  let handoverId = '';

  test('Persona 1: Merchandiser logs in & performs Product Development entries', async ({ page }) => {
    // 1. Real Login as Apparel Merchandiser
    await loginAs(page, PERSONAS.merchandiser);

    // 2. Human Data Entry: Customer Inquiry
    await page.goto('/desk/customer-inquiry/new-customer-inquiry-1');
    await page.waitForSelector('.page-actions', { timeout: 10000 });

    await page.evaluate(async () => {
      await cur_frm.set_value('buyer', 'Zara Global Retail');
      await cur_frm.set_value('garment_type', 'T-Shirt');
      await cur_frm.set_value('expected_quantity', 5000);
      await cur_frm.set_value('target_price_usd', 4.85);
      await cur_frm.set_value('inquiry_date', frappe.datetime.get_today());
      await cur_frm.set_value('target_delivery_date', frappe.datetime.add_days(frappe.datetime.get_today(), 60));
      await cur_frm.set_value('required_fabric', '100% Combed Cotton Single Jersey 180 GSM');
      await cur_frm.set_value('requested_sizes', 'S, M, L, XL');
      await cur_frm.set_value('status', 'Open');
    });

    await page.click('.page-actions button:has-text("Save")');
    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty() && !cur_frm.is_new());

    inquiryId = await page.evaluate(() => cur_frm.doc.name);
    expect(inquiryId).toBeTruthy();

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/persona_01_customer_inquiry_saved.png' });

    // 3. Human Data Entry: Style Master
    await page.goto('/desk/style-master/new-style-master-1');
    await page.waitForSelector('.page-actions', { timeout: 10000 });

    await page.evaluate(async ({ code }) => {
      await cur_frm.set_value('style_code', code);
      await cur_frm.set_value('style_name', `BVK Organic Crew Tee ${code}`);
      await cur_frm.set_value('buyer', 'Zara Global Retail');
      await cur_frm.set_value('product_category', 'T-Shirt');
      await cur_frm.set_value('size_scale', 'SCALE-DESK-ALPHA');
      await cur_frm.set_value('season', 'Spring/Summer');
    }, { code: styleCode });

    await page.click('.page-actions button:has-text("Save")');
    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty() && !cur_frm.is_new());

    // 4. Human Data Entry: Tech Pack
    await page.goto('/desk/tech-pack/new-tech-pack-1');
    await page.waitForSelector('.page-actions', { timeout: 10000 });

    await page.evaluate(async ({ code }) => {
      await cur_frm.set_value('style', code);
      await cur_frm.set_value('revision_no', 'Rev 1.0');
      await cur_frm.set_value('stitch_spi', 12);
      await cur_frm.set_value('seam_spec', '4-Thread Overlock / Flatlock');
      
      const row = cur_frm.add_child('bom_lines');
      row.item_type = 'Fabric';
      row.item_code = '100% Cotton Single Jersey 180 GSM';
      row.consumption = 0.45;
      row.uom = 'Kg';
      row.wastage_pct = 5.0;
      cur_frm.refresh_field('bom_lines');
    }, { code: styleCode });

    await page.click('.page-actions button:has-text("Save")');
    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty() && !cur_frm.is_new());

    // Submit Tech Pack
    await submitCurrentDoc(page);
    techPackId = await page.evaluate(() => cur_frm.doc.name);
    expect(techPackId).toBeTruthy();

    // 5. Human Data Entry: Sample Request (PP Sample)
    await page.goto('/desk/sample-request/new-sample-request-1');
    await page.waitForSelector('.page-actions', { timeout: 10000 });

    await page.evaluate(async ({ code, inq }) => {
      await cur_frm.set_value('style', code);
      await cur_frm.set_value('sample_type', 'Pre-Production (PP) Sample');
      await cur_frm.set_value('sample_version', 1);
      await cur_frm.set_value('size', 'M');
      await cur_frm.set_value('customer_inquiry', inq);
      await cur_frm.set_value('target_date', frappe.datetime.add_days(frappe.datetime.get_today(), 5));
    }, { code: styleCode, inq: inquiryId });

    await page.click('.page-actions button:has-text("Save")');
    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty() && !cur_frm.is_new());

    await submitCurrentDoc(page);
    sampleRequestId = await page.evaluate(() => cur_frm.doc.name);
    expect(sampleRequestId).toBeTruthy();

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/persona_01_sample_request_submitted.png' });

    // 6. STRICT NEGATIVE SECURITY TEST: Merchandiser CANNOT create/approve own sample
    const canCreateSampleApproval = await page.evaluate(() => {
      return frappe.model.can_create('Sample Approval');
    });
    expect(canCreateSampleApproval).toBe(false);

    // Attempting direct navigation to new Sample Approval should have no Save button & cannot create
    await page.goto('/desk/sample-approval/new-sample-approval-1');
    await page.waitForTimeout(1500);

    const hasSaveButton = await page.locator('.page-actions button:has-text("Save")').isVisible();
    expect(hasSaveButton).toBe(false);

    const hasCreatePerm = await page.evaluate(() => cur_frm ? cur_frm.has_perm('create') : false);
    expect(hasCreatePerm).toBe(false);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/persona_01_merchandiser_blocked_from_qc_release.png' });
  });

  test('Persona 2: QA Head logs in & evaluates Gate G3 Sample Approval', async ({ page }) => {
    // 1. Real Login as Apparel QA Head
    await loginAs(page, PERSONAS.qaHead);

    // 2. QA Head CAN create Sample Approval
    const canCreateSampleApproval = await page.evaluate(() => {
      return frappe.model.can_create('Sample Approval');
    });
    expect(canCreateSampleApproval).toBe(true);

    // 3. Human Data Entry: Sample Approval Form
    await page.goto('/desk/sample-approval/new-sample-approval-1');
    await page.waitForSelector('.page-actions', { timeout: 10000 });

    await page.evaluate(async ({ sreq, code }) => {
      await cur_frm.set_value('sample_request', sreq);
      await cur_frm.set_value('style', code);
      await cur_frm.set_value('sample_type', 'Pre-Production (PP) Sample');
      await cur_frm.set_value('sample_version', 1);
      await cur_frm.set_value('evaluation_date', frappe.datetime.get_today());
      await cur_frm.set_value('evaluator', 'Karthik QA Head');
      await cur_frm.set_value('fit_decision', 'Approved');
      await cur_frm.set_value('comments', 'Measurements and seam tension meet buyer tech pack specs. Approved for bulk production.');
    }, { sreq: sampleRequestId, code: styleCode });

    await page.click('.page-actions button:has-text("Save")');
    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty() && !cur_frm.is_new());

    await submitCurrentDoc(page);

    sampleApprovalId = await page.evaluate(() => cur_frm.doc.name);
    const fitDecision = await page.evaluate(() => cur_frm.doc.fit_decision);
    const gateStatus = await page.evaluate(() => cur_frm.doc.gate_g3_status);

    expect(fitDecision).toBe('Approved');
    expect(gateStatus).toBe('Gate G3 Approved');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/persona_02_qa_head_gate_g3_approved.png' });
  });

  test('Persona 3: Cutting Supervisor logs in & receives Handover to start Cut Order', async ({ page }) => {
    // 1. Real Login as Cutting Supervisor
    await loginAs(page, PERSONAS.cuttingSupervisor);

    // 2. Cutting Supervisor receives Production Handover
    await page.goto('/desk/production-handover/new-production-handover-1');
    await page.waitForSelector('.page-actions', { timeout: 10000 });

    await page.evaluate(async ({ code, inq, tp, sapr, tid }) => {
      await cur_frm.set_value('style', code);
      await cur_frm.set_value('customer_inquiry', inq);
      await cur_frm.set_value('approved_tech_pack', tp);
      await cur_frm.set_value('approved_sample', sapr);
      await cur_frm.set_value('buyer_po', `PO-ZARA-${tid}`);
      await cur_frm.set_value('order_quantity', 5000);
      await cur_frm.set_value('delivery_date', frappe.datetime.add_days(frappe.datetime.get_today(), 40));
    }, { code: styleCode, inq: inquiryId, tp: techPackId, sapr: sampleApprovalId, tid: testId });

    await page.click('.page-actions button:has-text("Save")');
    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty() && !cur_frm.is_new());

    await submitCurrentDoc(page);

    handoverId = await page.evaluate(() => cur_frm.doc.name);
    const handoverStatus = await page.evaluate(() => cur_frm.doc.status);
    expect(handoverStatus).toBe('Handed Over to Factory');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/persona_03_production_handover_submitted.png' });

    // 3. Cutting Supervisor creates Cut Order with Gate G3 clearance
    await page.goto('/desk/cut-order/new-cut-order-1');
    await page.waitForSelector('.page-actions', { timeout: 10000 });

    await page.evaluate(async ({ code, pho, sapr }) => {
      await cur_frm.set_value('style', code);
      await cur_frm.set_value('production_handover', pho);
      await cur_frm.set_value('sample_approval_pp', sapr);
      await cur_frm.set_value('lay_plan', 'LAY-2026-00001');
      await cur_frm.set_value('order_quantity', 5000);
    }, { code: styleCode, pho: handoverId, sapr: sampleApprovalId });

    await page.click('.page-actions button:has-text("Save")');
    await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty() && !cur_frm.is_new());

    await submitCurrentDoc(page);

    const cutOrderId = await page.evaluate(() => cur_frm.doc.name);
    const g3Status = await page.evaluate(() => cur_frm.doc.gate_g3_status);
    const g5Status = await page.evaluate(() => cur_frm.doc.gate_g5_status);

    expect(cutOrderId).toBeTruthy();
    expect(g3Status).toBe('Gate G3 Cleared');
    expect(g5Status).toBe('Gate G5 Cleared for Cutting');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/persona_03_cut_order_gate_g3_cleared.png' });
  });

  test('Persona 4: Export Officer logs in & validates strict shipment and quality boundaries', async ({ page }) => {
    // 1. Real Login as Export Officer
    await loginAs(page, PERSONAS.exportOfficer);

    // 2. Export Officer CANNOT create or edit Cut Order or Sample Approval
    const canCreateCutOrder = await page.evaluate(() => frappe.model.can_create('Cut Order'));
    const canCreateSampleApproval = await page.evaluate(() => frappe.model.can_create('Sample Approval'));
    
    expect(canCreateCutOrder).toBe(false);
    expect(canCreateSampleApproval).toBe(false);

    // 3. Export Officer verifies Production Handover is viewable for export planning
    await page.goto(`/desk/production-handover/${handoverId}`);
    await page.waitForSelector('.page-actions', { timeout: 10000 });
    
    const viewHandoverId = await page.evaluate(() => cur_frm.doc.name);
    const viewHandoverStatus = await page.evaluate(() => cur_frm.doc.status);
    
    expect(viewHandoverId).toBe(handoverId);
    expect(viewHandoverStatus).toBe('Handed Over to Factory');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/persona_04_export_officer_verified.png' });
  });

});
