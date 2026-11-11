const { test, expect } = require('@playwright/test');

test.describe('Phase 3 Garments & Cutting Execution Desk UI Tests', () => {
    test.use({ storageState: 'tests/e2e_playwright/.auth/admin.json' });

    test.beforeEach(async ({ page }) => {
        await page.goto('/desk');
        await page.waitForFunction(() => window.frappe && frappe.boot);
    });

    test('TM07: Create Size Scale and Style Master via Desk Form', async ({ page }) => {
        const rnd = Date.now().toString().slice(-4);
        const styleCode = `STY-DESK-${rnd}`;

        // Ensure Size Scale exists
        await page.evaluate(async () => {
            if (!await frappe.db.exists('Size Scale', 'SCALE-DESK-ALPHA')) {
                await frappe.db.insert({
                    doctype: 'Size Scale',
                    scale_code: 'SCALE-DESK-ALPHA',
                    scale_name: 'Desk Standard Alpha',
                    scale_type: 'Alpha',
                    sizes: 'S\nM\nL\nXL'
                });
            }
        });

        // Navigate to new Style Master
        await page.evaluate(() => frappe.set_route('Form', 'Style Master', 'new'));
        await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Style Master');

        await page.evaluate(({ code }) => {
            cur_frm.set_value('style_code', code);
            cur_frm.set_value('style_name', `Desk Test Crew Tee ${code}`);
            cur_frm.set_value('buyer', 'Global Apparel Brands Inc');
            cur_frm.set_value('season', 'Spring/Summer');
            cur_frm.set_value('division', 'Menswear');
            cur_frm.set_value('product_category', 'T-Shirt');
            cur_frm.set_value('size_scale', 'SCALE-DESK-ALPHA');
            cur_frm.set_value('target_smv', 14.5);
        }, { code: styleCode });

        const saveButton = page.locator('.page-actions button:has-text("Save")');
        await saveButton.click();
        await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

        const docName = await page.evaluate(() => cur_frm.doc.name);
        expect(docName).toBe(styleCode);
    });

    test('TM08: Pre Costing Sheet calculates FOB Price reactively in Desk', async ({ page }) => {
        const rnd = Date.now().toString().slice(-4);
        const styleCode = `STY-COST-${rnd}`;

        // Create style first
        await page.evaluate(async (code) => {
            if (!await frappe.db.exists('Size Scale', 'SCALE-DESK-ALPHA')) {
                await frappe.db.insert({
                    doctype: 'Size Scale',
                    scale_code: 'SCALE-DESK-ALPHA',
                    scale_name: 'Desk Standard Alpha',
                    scale_type: 'Alpha',
                    sizes: 'S\nM\nL\nXL'
                });
            }
            await frappe.db.insert({
                doctype: 'Style Master',
                style_code: code,
                style_name: `Costing Style ${code}`,
                buyer: 'Global Brands',
                size_scale: 'SCALE-DESK-ALPHA'
            });
        }, styleCode);

        await page.evaluate(() => frappe.set_route('Form', 'Pre Costing Sheet', 'new'));
        await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Pre Costing Sheet');

        await page.evaluate((code) => {
            cur_frm.set_value('naming_series', 'COST-.YYYY.-.#####');
            cur_frm.set_value('style', code);
            cur_frm.set_value('order_quantity', 2500);
            cur_frm.set_value('total_cm_cost', 1.80);
            cur_frm.set_value('other_costs', 0.20);
            cur_frm.set_value('margin_pct', 20.0);

            cur_frm.clear_table('fabrics');
            const fRow = cur_frm.add_child('fabrics');
            fRow.fabric_item = 'FAB-SJ-160-30S';
            fRow.consumption_meters = 1.20;
            fRow.rate_per_meter = 2.50;
            fRow.wastage_pct = 5.0;

            cur_frm.clear_table('trims');
            const tRow = cur_frm.add_child('trims');
            tRow.item_type = 'Button';
            tRow.trim_name = 'Placket Buttons';
            tRow.consumption = 3.0;
            tRow.rate = 0.05;

            cur_frm.refresh_fields();
        }, styleCode);

        const saveButton = page.locator('.page-actions button:has-text("Save")');
        await saveButton.click();
        await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

        const fabCost = await page.evaluate(() => cur_frm.doc.total_fabric_cost);
        const fobPrice = await page.evaluate(() => cur_frm.doc.fob_price);

        expect(Number(fabCost)).toBeCloseTo(3.15, 2);
        expect(Number(fobPrice)).toBeCloseTo(6.62, 1);
    });

    test('TM09: Marker Planning Form validates and saves in Desk', async ({ page }) => {
        const rnd = Date.now().toString().slice(-4);
        const markerCode = `MKR-DESK-${rnd}`;
        const styleCode = `STY-MKR-${rnd}`;

        await page.evaluate(async (code) => {
            if (!await frappe.db.exists('Size Scale', 'SCALE-DESK-ALPHA')) {
                await frappe.db.insert({
                    doctype: 'Size Scale',
                    scale_code: 'SCALE-DESK-ALPHA',
                    scale_name: 'Desk Standard Alpha',
                    scale_type: 'Alpha',
                    sizes: 'S\nM\nL\nXL'
                });
            }
            if (!await frappe.db.exists('Style Master', code)) {
                await frappe.db.insert({
                    doctype: 'Style Master',
                    style_code: code,
                    style_name: `Marker Style ${code}`,
                    buyer: 'Global Brands',
                    size_scale: 'SCALE-DESK-ALPHA'
                });
            }
        }, styleCode);

        await page.evaluate(() => frappe.set_route('Form', 'Marker Planning', 'new'));
        await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Marker Planning');

        await page.evaluate(({ code, sCode }) => {
            cur_frm.set_value('marker_code', code);
            cur_frm.set_value('style', sCode);
            cur_frm.set_value('marker_width_cm', 180.0);
            cur_frm.set_value('marker_length_meters', 4.8);
            cur_frm.set_value('total_garments_in_marker', 4);
            cur_frm.set_value('cad_efficiency_pct', 86.4);
            cur_frm.set_value('planned_plies', 50);
        }, { code: markerCode, sCode: styleCode });

        const saveButton = page.locator('.page-actions button:has-text("Save")');
        await saveButton.click();
        await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

        const docName = await page.evaluate(() => cur_frm.doc.name);
        expect(docName).toBe(markerCode);
    });

    test('TM10: Create Sewing Line via Desk Form', async ({ page }) => {
        const rnd = Date.now().toString().slice(-4);
        const lineCode = `LINE-DESK-${rnd}`;

        await page.evaluate(() => frappe.set_route('Form', 'Sewing Line', 'new'));
        await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Sewing Line');

        await page.evaluate(({ code }) => {
            cur_frm.set_value('line_code', code);
            cur_frm.set_value('line_name', `Desk Modular Line ${code}`);
            cur_frm.set_value('workstation_count', 32);
            cur_frm.set_value('supervisor', 'Gopal Krishnan');
            cur_frm.set_value('standard_daily_capacity', 1200);
        }, { code: lineCode });

        const saveButton = page.locator('.page-actions button:has-text("Save")');
        await saveButton.click();
        await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

        const docName = await page.evaluate(() => cur_frm.doc.name);
        expect(docName).toBe(lineCode);
    });

    test('TM11: AQL Inspection Audit Desk Form evaluates Gate G7', async ({ page }) => {
        const rnd = Date.now().toString().slice(-4);
        const styleCode = `STY-AQL-${rnd}`;

        // Ensure style exists
        await page.evaluate(async (code) => {
            if (!await frappe.db.exists('Size Scale', 'SCALE-DESK-ALPHA')) {
                await frappe.db.insert({
                    doctype: 'Size Scale',
                    scale_code: 'SCALE-DESK-ALPHA',
                    scale_name: 'Desk Standard Alpha',
                    scale_type: 'Alpha',
                    sizes: 'S\nM\nL\nXL'
                });
            }
            if (!await frappe.db.exists('Style Master', code)) {
                await frappe.db.insert({
                    doctype: 'Style Master',
                    style_code: code,
                    style_name: `AQL Style ${code}`,
                    buyer: 'Target Brands',
                    size_scale: 'SCALE-DESK-ALPHA'
                });
            }
        }, styleCode);

        await page.evaluate(() => frappe.set_route('Form', 'AQL Inspection Audit', 'new'));
        await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'AQL Inspection Audit');

        await page.evaluate((code) => {
            cur_frm.set_value('naming_series', 'AQL-.YYYY.-.#####');
            cur_frm.set_value('audit_date', frappe.datetime.nowdate());
            cur_frm.set_value('style', code);
            cur_frm.set_value('buyer_po', 'PO-DESK-AQL');
            cur_frm.set_value('lot_quantity', 1200);
            cur_frm.set_value('sample_size', 80);
            cur_frm.set_value('critical_defects', 0);
            cur_frm.set_value('major_defects', 2);
            cur_frm.set_value('allowed_major_defects', 3);
        }, styleCode);

        const saveButton = page.locator('.page-actions button:has-text("Save")');
        await saveButton.click();
        await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

        const decision = await page.evaluate(() => cur_frm.doc.aql_decision);
        const gateG7 = await page.evaluate(() => cur_frm.doc.gate_g7_status);

        expect(decision).toBe('Pass');
        expect(gateG7).toBe('Gate G7 Cleared');
    });

    test('TM13: Carton Master Desk Form calculates CBM reactively', async ({ page }) => {
        const rnd = Date.now().toString().slice(-4);
        const ctnCode = `CTN-DESK-${rnd}`;

        await page.evaluate(() => frappe.set_route('Form', 'Carton Master', 'new'));
        await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Carton Master');

        await page.evaluate(({ code }) => {
            cur_frm.set_value('carton_code', code);
            cur_frm.set_value('length_cm', 50.0);
            cur_frm.set_value('width_cm', 40.0);
            cur_frm.set_value('height_cm', 30.0);
            cur_frm.set_value('tare_weight_kg', 1.10);
        }, { code: ctnCode });

        const saveButton = page.locator('.page-actions button:has-text("Save")');
        await saveButton.click();
        await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

        const cbm = await page.evaluate(() => cur_frm.doc.cbm);
        // (50 * 40 * 30) / 1,000,000 = 60,000 / 1,000,000 = 0.0600
        expect(Number(cbm)).toBeCloseTo(0.0600, 3);
    });
});
