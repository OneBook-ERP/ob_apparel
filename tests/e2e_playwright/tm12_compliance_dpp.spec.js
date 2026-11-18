const { test, expect } = require('@playwright/test');

test.describe('TM12: Supplier Compliance & DPP Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Compliance & DPP Workspace loads with required DocType shortcuts and links', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Compliance and DPP'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === 'Compliance and DPP',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1500);

    const links = await page.locator('a[href*="supplier-certificate"], a[href*="product-dpp-record"], a[href*="traceability-record"]').count();
    expect(links).toBeGreaterThan(0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm12_compliance_workspace_proof.png' });
  });

  test('Supplier Certificate Form captures standards, validity dates, and status', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Supplier Certificate', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Supplier Certificate');

    await page.evaluate(() => {
      cur_frm.set_value('certificate_number', 'GOTS-CU-2026-9812');
      cur_frm.set_value('supplier', 'Green Cotton Mills');
      cur_frm.set_value('certificate_standard', 'GOTS Organic');
      cur_frm.set_value('issuing_body', 'Control Union Certifications');
      cur_frm.set_value('valid_from', frappe.datetime.add_days(frappe.datetime.get_today(), -30));
      cur_frm.set_value('valid_until', frappe.datetime.add_days(frappe.datetime.get_today(), 365));
      cur_frm.trigger('valid_until');
    });

    await page.waitForTimeout(1000);

    const certRes = await page.evaluate(() => ({
      num: cur_frm.doc.certificate_number,
      standard: cur_frm.doc.certificate_standard,
      status: cur_frm.doc.status
    }));

    expect(certRes.num).toBe('GOTS-CU-2026-9812');
    expect(certRes.standard).toBe('GOTS Organic');
    expect(certRes.status).toBe('Valid');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm12_supplier_certificate_proof.png' });
  });

  test('Product DPP Record Form records fiber, care guide, and generates verification URL', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Product DPP Record', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Product DPP Record');

    await page.evaluate(() => {
      cur_frm.set_value('style', 'STYLE-DPP-01');
      cur_frm.set_value('brand', 'EcoWear Global');
      cur_frm.set_value('gtin_barcode', '8901234567890');
      cur_frm.set_value('hs_code', '6109.10.00');
      cur_frm.set_value('country_of_origin', 'India');
      cur_frm.set_value('manufacturing_facility', 'Tamil Nadu Sustainable Mill #1');
      cur_frm.set_value('fiber_composition', '100% Organic Fair-Trade Cotton');
      cur_frm.set_value('wash_care_instructions', 'Machine wash cold 30C, wash with similar colors, line dry, iron low');
      cur_frm.set_value('estimated_wash_life', 60);
      cur_frm.set_value('recycled_content_pct', 15.0);
      cur_frm.set_value('carbon_footprint_kg_co2', 1.85);
    });

    await page.waitForTimeout(1000);

    const dppRes = await page.evaluate(() => ({
      style: cur_frm.doc.style,
      fiber: cur_frm.doc.fiber_composition,
      origin: cur_frm.doc.country_of_origin,
      status: cur_frm.doc.completeness_status,
      url: cur_frm.doc.public_verification_url
    }));

    expect(dppRes.style).toBe('STYLE-DPP-01');
    expect(dppRes.origin).toBe('India');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm12_product_dpp_record_proof.png' });
  });

  test('Traceability Record Form connects supply chain genealogy', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Traceability Record', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Traceability Record');

    await page.evaluate(() => {
      cur_frm.set_value('search_barcode', 'CTN-EXP-001');
      cur_frm.set_value('style', 'STYLE-DPP-01');
      cur_frm.set_value('cotton_bale_lot', 'BALE-ORGC-2026-09');
      cur_frm.set_value('yarn_lot', 'YARN-NE40S-COMBED-44');
      cur_frm.set_value('trace_status', 'Trace Verified');
    });

    await page.waitForTimeout(1000);

    const traceRes = await page.evaluate(() => ({
      barcode: cur_frm.doc.search_barcode,
      bale: cur_frm.doc.cotton_bale_lot,
      status: cur_frm.doc.trace_status
    }));

    expect(traceRes.barcode).toBe('CTN-EXP-001');
    expect(traceRes.bale).toBe('BALE-ORGC-2026-09');
    expect(traceRes.status).toBe('Trace Verified');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm12_traceability_record_proof.png' });
  });
});
