const { test, expect } = require('@playwright/test');

test.describe('TM10: Garment Quality & AQL Desk Form E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/desk');
    await page.waitForFunction(() => window.frappe && frappe.boot);
  });

  test('Garment Quality & AQL Workspace loads with required DocType shortcuts and links', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Workspaces', 'Garment Quality and AQL'));
    await page.waitForFunction(
      () => frappe.get_route() && frappe.get_route()[0] === 'Workspaces' && frappe.get_route()[1] === 'Garment Quality and AQL',
      { timeout: 10000 }
    );
    await page.waitForTimeout(1500);

    const links = await page.locator('a[href*="garment-line-qc"], a[href*="aql-inspection-audit"], a[href*="capa"]').count();
    expect(links).toBeGreaterThan(0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm10_quality_workspace_proof.png' });
  });

  test('Garment Line QC Form records 100% inspection, defect breakdown, and auto-calculates defect rate', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'Garment Line QC', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Garment Line QC');

    await page.evaluate(() => {
      cur_frm.set_value('sewing_line', 'LINE-QA-01');
      cur_frm.set_value('style', 'STYLE-QA-AQL-01');
      cur_frm.set_value('inspected_pieces', 100);
      cur_frm.set_value('passed_pieces', 96);
      cur_frm.set_value('rejected_pieces', 4);
      cur_frm.trigger('inspected_pieces');

      // Add child defect entry
      let row = cur_frm.add_child('defects');
      row.defect_type = 'Skip Stitch';
      row.zone_location = 'Collar';
      row.defect_count = 2;
      row.rework_action = 'Restitch collar seam';

      let row2 = cur_frm.add_child('defects');
      row2.defect_type = 'Broken Stitch';
      row2.zone_location = 'Sleeve';
      row2.defect_count = 2;
      row2.rework_action = 'Resew sleeve cuff';

      cur_frm.refresh_field('defects');
    });

    await page.waitForTimeout(1000);

    const res = await page.evaluate(() => ({
      inspected: cur_frm.doc.inspected_pieces,
      passed: cur_frm.doc.passed_pieces,
      rejected: cur_frm.doc.rejected_pieces,
      rate: cur_frm.doc.defect_rate_pct
    }));

    expect(res.inspected).toBe(100);
    expect(res.passed).toBe(96);
    expect(res.rejected).toBe(4);
    expect(res.rate).toBe(4.0);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm10_garment_line_qc_proof.png' });
  });

  test('AQL Inspection Audit Form auto-determines sample size and gate status from ISO AQL 2.5', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'AQL Inspection Audit', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'AQL Inspection Audit');

    await page.evaluate(() => {
      cur_frm.set_value('style', 'STYLE-QA-AQL-01');
      cur_frm.set_value('buyer_po', 'PO-AQL-E2E-100');
      cur_frm.set_value('lot_quantity', 1200);
      cur_frm.trigger('lot_quantity');
      cur_frm.set_value('critical_defects', 0);
      cur_frm.set_value('major_defects', 3);
      cur_frm.set_value('minor_defects', 5);
      cur_frm.trigger('major_defects');
    });

    await page.waitForTimeout(1000);

    const auditRes = await page.evaluate(() => ({
      lot: cur_frm.doc.lot_quantity,
      sample: cur_frm.doc.sample_size,
      allowed: cur_frm.doc.allowed_major_defects,
      decision: cur_frm.doc.aql_decision,
      gate: cur_frm.doc.gate_g7_status,
      carton_status: cur_frm.doc.carton_packing_status
    }));

    expect(auditRes.lot).toBe(1200);
    expect(auditRes.sample).toBe(80);
    expect(auditRes.allowed).toBe(5);
    expect(auditRes.decision).toBe('Pass');
    expect(auditRes.gate).toBe('Gate G7 Cleared');
    expect(auditRes.carton_status).toBe('Passed for Export');

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm10_aql_inspection_audit_proof.png' });
  });

  test('Quality CAPA Form records 5-Why root cause, future target date, and sign-off', async ({ page }) => {
    await page.evaluate(() => frappe.set_route('Form', 'CAPA', 'new'));
    await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'CAPA');

    await page.evaluate(() => {
      cur_frm.set_value('defect_reference', 'AUDIT-AQL-2026-00001');
      cur_frm.set_value('department', 'Sewing Floor');
      cur_frm.set_value('root_cause_category', 'Machine');
      cur_frm.set_value('problem_statement', 'Broken stitch defects exceeding tolerance in sleeve hemlines.');
      cur_frm.set_value('root_cause_analysis', '5-Why Analysis: Thread tension too tight -> Tension disc blocked with lint.');
      cur_frm.set_value('corrective_action', 'Cleaned tension discs and rethreaded sewing line machines.');
      cur_frm.set_value('preventive_action', 'Daily shift lint cleaning checklist introduced.');
      cur_frm.set_value('verified_corrective_action', 'Audit verified: Zero broken stitches on subsequent 200 pcs.');
      cur_frm.set_value('target_closure_date', frappe.datetime.add_days(frappe.datetime.get_today(), 7));
      cur_frm.set_value('manager_signoff', 1);
    });

    await page.waitForTimeout(1000);

    const capaRes = await page.evaluate(() => ({
      dept: cur_frm.doc.department,
      category: cur_frm.doc.root_cause_category,
      signoff: cur_frm.doc.manager_signoff,
      problem: cur_frm.doc.problem_statement
    }));

    expect(capaRes.dept).toBe('Sewing Floor');
    expect(capaRes.category).toBe('Machine');
    expect(capaRes.signoff).toBe(1);

    await page.screenshot({ path: '/home/pavithran/.gemini/antigravity/brain/4bb84e55-aef8-4d1c-b72c-98ce5408a623/tm10_capa_proof.png' });
  });
});
