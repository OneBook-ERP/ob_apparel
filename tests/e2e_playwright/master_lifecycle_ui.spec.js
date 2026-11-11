const { test, expect } = require('@playwright/test');

test.describe('Human Manual Data Entry & Reactive Desk Calculations (TM01 - TM05)', () => {
    test.use({ storageState: 'tests/e2e_playwright/.auth/admin.json' });

    test('TM01: Yarn Count Master creates record and Desk reactive conversions execute', async ({ page }) => {
        const rnd = Math.floor(Math.random() * 10000);
        const countCode = `40s-Ne-${rnd}`;

        await page.goto('/desk/yarn-count-master/new', { waitUntil: 'domcontentloaded' });
        await page.waitForFunction(() => window.cur_frm && window.cur_frm.doctype === 'Yarn Count Master');

        // Fill mandatory fields
        await page.evaluate(({ code }) => {
            cur_frm.set_value('count_code', code);
            cur_frm.set_value('count_name', `40s Ne Combed ${code}`);
            cur_frm.set_value('count_system', 'English Cotton Count (Ne)');
            cur_frm.set_value('nominal_value', 40.0);
        }, { code: countCode });

        // Save form
        const saveButton = page.locator('.page-actions button:has-text("Save")');
        await saveButton.click();
        await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

        // Verify conversions calculated
        const denier = await page.evaluate(() => cur_frm.doc.denier);
        const tex = await page.evaluate(() => cur_frm.doc.tex);
        const docName = await page.evaluate(() => cur_frm.doc.name);

        expect(docName).toBe(countCode);
        expect(Number(denier)).toBeCloseTo(132.88, 1); // 5315 / 40 = 132.875
        expect(Number(tex)).toBeCloseTo(14.76, 1);    // 590.5 / 40 = 14.7625
    });

    test('TM04: Fabric Inspection calculates ASTM 4-Point score and assigns Grade A', async ({ page }) => {
        await page.goto('/desk/fabric-inspection/new', { waitUntil: 'domcontentloaded' });
        await page.waitForFunction(() => window.cur_frm && window.cur_frm.doctype === 'Fabric Inspection');

        // Fill form via client controller
        await page.evaluate(() => {
            cur_frm.set_value('naming_series', 'FINSP-.YYYY.-.#####');
            cur_frm.set_value('fabric_roll', 'ROL-9551-01');
            cur_frm.set_value('inspection_rule', 'ASTM-4POINT-STANDARD');
            cur_frm.set_value('inspection_date', frappe.datetime.nowdate());
            cur_frm.set_value('inspected_length_m', 50.0);
            cur_frm.set_value('fabric_width_inches', 70.0);
            cur_frm.clear_table('defect_lines');
            const row = cur_frm.add_child('defect_lines');
            row.defect = 'DEF-SLUB';
            row.position_meters = 15.0;
            row.defect_size = 'Up to 3 inches';
            row.penalty_points = 1;
            cur_frm.refresh_field('defect_lines');
        });

        // Save doc
        const saveButton = page.locator('.page-actions button:has-text("Save")');
        await saveButton.click();
        await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

        const pts = await page.evaluate(() => cur_frm.doc.total_defect_points);
        const grade = await page.evaluate(() => cur_frm.doc.calculated_grade);
        const status = await page.evaluate(() => cur_frm.doc.overall_status);

        expect(pts).toBe(1);
        expect(grade).toBe('Grade A');
        expect(status).toBe('Passed');
    });

    test('TM05: Lab Dip calculates spectrophotometer Delta E and Gate G2 approval in Desk', async ({ page }) => {
        await page.goto('/desk/lab-dip/new', { waitUntil: 'domcontentloaded' });
        await page.waitForFunction(() => window.cur_frm && window.cur_frm.doctype === 'Lab Dip');

        await page.evaluate(() => {
            cur_frm.set_value('naming_series', 'LDIP-.YYYY.-.#####');
            cur_frm.set_value('shade_name', 'SHD-NAVY-BVK');
            cur_frm.set_value('fabric_type', 'FT-KNIT-SJ');
            cur_frm.set_value('target_l', 20.0);
            cur_frm.set_value('target_a', 0.5);
            cur_frm.set_value('target_b', -10.0);
            cur_frm.set_value('measured_l', 20.2);
            cur_frm.set_value('measured_a', 0.4);
            cur_frm.set_value('measured_b', -9.9);
            cur_frm.set_value('approval_status', 'Approved');
        });

        // Save doc
        const saveButton = page.locator('.page-actions button:has-text("Save")');
        await saveButton.click();
        await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

        const dE = await page.evaluate(() => cur_frm.doc.delta_e);
        const g2Status = await page.evaluate(() => cur_frm.doc.gate_g2_status);

        expect(Number(dE)).toBeLessThanOrEqual(0.8);
        expect(g2Status).toContain('Approved for Bulk');
    });
});

