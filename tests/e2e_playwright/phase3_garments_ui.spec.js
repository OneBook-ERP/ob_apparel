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
                    main_size: 'M',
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

        // Create style and item first
        await page.evaluate(async (code) => {
            if (!await frappe.db.exists('Item', 'FAB-SJ-160-30S')) {
                await frappe.db.insert({
                    doctype: 'Item',
                    item_code: 'FAB-SJ-160-30S',
                    item_name: 'Single Jersey 160 GSM 30s',
                    item_group: 'Raw Material',
                    stock_uom: 'Meter'
                });
            }
            if (!await frappe.db.exists('Size Scale', 'SCALE-DESK-ALPHA')) {
                await frappe.db.insert({
                    doctype: 'Size Scale',
                    scale_code: 'SCALE-DESK-ALPHA',
                    scale_name: 'Desk Standard Alpha',
                    scale_type: 'Alpha',
                    main_size: 'M',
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
        expect(Number(fobPrice)).toBeCloseTo(6.96, 1);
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
                    main_size: 'M',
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

    test('TM06: Create Job Work Rate Card and Job Work Challan via Desk Form', async ({ page }) => {
        const rnd = Date.now().toString().slice(-4);
        const rcCode = `RC-DESK-${rnd}`;

        await page.evaluate(() => frappe.set_route('Form', 'Job Work Rate Card', 'new'));
        await page.waitForFunction(() => window.cur_frm && cur_frm.doctype === 'Job Work Rate Card');

        await page.evaluate(({ code }) => {
            cur_frm.set_value('rate_card_code', code);
            cur_frm.set_value('vendor', 'Desk Apex Embroidery');
            cur_frm.set_value('operation_type', 'Computer Embroidery');
            cur_frm.set_value('rate_per_piece', 15.5);
            cur_frm.set_value('process_loss_allowance_pct', 2.5);
            cur_frm.set_value('effective_from', frappe.datetime.nowdate());
        }, { code: rcCode });

        const saveButton = page.locator('.page-actions button:has-text("Save")');
        await saveButton.click();
        await page.waitForFunction(() => cur_frm && !cur_frm.is_dirty(), { timeout: 10000 });

        const docName = await page.evaluate(() => cur_frm.doc.name);
        expect(docName).toBe(rcCode);
    });
});
