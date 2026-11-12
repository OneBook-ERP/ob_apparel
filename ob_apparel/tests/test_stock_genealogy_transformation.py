# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import subprocess
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, nowdate
from ob_apparel.stock_utils import create_stock_entry, cancel_stock_entry, resolve_erpnext_item

class TestStockGenealogyTransformation(FrappeTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Find a valid non-group warehouse and its exact company
        cls.source_wh = frappe.db.get_value("Warehouse", {"is_group": 0}, "name")
        cls.company = frappe.db.get_value("Warehouse", cls.source_wh, "company")
        cls.target_wh = frappe.db.get_value("Warehouse", {"company": cls.company, "is_group": 0, "name": ["!=", cls.source_wh]}, "name")

        # Create or fetch an ERPNext Stock Item for testing
        cls.test_item_code = "_Test Stock Item"
        if not frappe.db.exists("Item", cls.test_item_code):
            item = frappe.new_doc("Item")
            item.item_code = cls.test_item_code
            item.item_name = "Test Stock Item"
            item.item_group = "Raw Material"
            item.stock_uom = "Kg"
            item.is_stock_item = 1
            item.valuation_rate = 100.0
            item.insert(ignore_permissions=True)

        # Inward opening stock into source warehouse for testing
        create_stock_entry(
            stock_entry_type="Material Receipt",
            items=[{
                "item_code": cls.test_item_code,
                "qty": 10000.0,
                "t_warehouse": cls.source_wh,
                "basic_rate": 100.0
            }],
            company=cls.company,
            remarks="Opening stock for transformation tests"
        )

    def test_01_stock_utils_create_and_cancel_stock_entry(self):
        """Verify standard ERPNext Stock Entry creation, SLE generation, and cancel rollback."""
        items = [{
            "item_code": self.test_item_code,
            "qty": 25.0,
            "t_warehouse": self.source_wh,
            "basic_rate": 120.0
        }]
        se = create_stock_entry(
            stock_entry_type="Material Receipt",
            items=items,
            company=self.company,
            remarks="Unit Test 01 Material Receipt"
        )
        self.assertIsNotNone(se)
        self.assertEqual(se.docstatus, 1)
        self.assertEqual(se.stock_entry_type, "Material Receipt")

        # Verify Stock Ledger Entry (SLE) created by core ERPNext
        sle = frappe.get_all("Stock Ledger Entry", filters={"voucher_no": se.name}, fields=["item_code", "actual_qty", "warehouse"])
        self.assertTrue(len(sle) > 0)
        self.assertEqual(sle[0].actual_qty, 25.0)

        # Cancel Stock Entry and verify rollback
        cancel_stock_entry(se.name)
        se.reload()
        self.assertEqual(se.docstatus, 2)

    def test_02_blend_issue_generates_stock_entry_and_deducts_lot(self):
        """Verify submitting Blend Issue deducts Fibre Lot balance and creates Stock Entry."""
        # 1. Setup Fibre Type with linked Item
        ft_code = "TEST-COTTON-STK"
        if not frappe.db.exists("Fibre Type", ft_code):
            ft = frappe.get_doc({
                "doctype": "Fibre Type",
                "fibre_code": ft_code,
                "fibre_name": "Test Cotton Stock",
                "standard_moisture_regain_percent": 8.5,
                "erpnext_item": self.test_item_code
            }).insert(ignore_permissions=True)

        # 2. Setup Fibre Lot in Released status
        flot_name = "FLOT-STK-001"
        if not frappe.db.exists("Fibre Lot", flot_name):
            flot = frappe.get_doc({
                "doctype": "Fibre Lot",
                "lot_number": flot_name,
                "fibre_type": ft_code,
                "supplier": frappe.db.get_value("Supplier", {}, "name") or "Test Supplier",
                "status": "Released",
                "total_bales": 50,
                "gross_weight_kg": 8500.0,
                "tare_weight_kg": 500.0,
                "net_weight_kg": 8000.0,
                "commercial_weight_kg": 8000.0,
                "warehouse": self.source_wh
            }).insert(ignore_permissions=True)
        else:
            flot = frappe.get_doc("Fibre Lot", flot_name)
            flot.status = "Released"
            flot.total_bales = 50
            flot.net_weight_kg = 8000.0
            flot.save(ignore_permissions=True)

        # 3. Create or fetch Blend Order
        blend_order = frappe.db.get_value("Blend Order", {}, "name")
        if not blend_order:
            recipe = frappe.db.get_value("Blend Recipe", {}, "name")
            if not recipe:
                recipe = frappe.get_doc({
                    "doctype": "Blend Recipe",
                    "recipe_name": "Test Cotton 100",
                    "target_count_ne": 30.0,
                    "lines": [{"fibre_type": ft_code, "percentage": 100.0}]
                }).insert(ignore_permissions=True).name
            bo = frappe.get_doc({
                "doctype": "Blend Order",
                "order_date": nowdate(),
                "blend_recipe": recipe,
                "laydown_mixing_bay": "Bay-01",
                "planned_quantity_kg": 5000.0,
                "total_bales_planned": 30
            }).insert(ignore_permissions=True)
            blend_order = bo.name

        # 4. Create and submit Blend Issue for 10 bales (1600 kg)
        bi = frappe.get_doc({
            "doctype": "Blend Issue",
            "posting_date": nowdate(),
            "blend_order": blend_order,
            "fibre_lot": flot_name,
            "source_warehouse": self.source_wh,
            "target_warehouse": self.target_wh if frappe.db.exists("Warehouse", self.target_wh) else None,
            "bales_issued": 10,
            "net_weight_issued_kg": 1600.0
        })
        bi.insert(ignore_permissions=True)
        bi.submit()

        # 4. Verify Fibre Lot balance decreased
        flot.reload()
        self.assertEqual(flot.total_bales, 40)
        self.assertEqual(flot.net_weight_kg, 6400.0)

        # 5. Verify linked standard Stock Entry created
        self.assertIsNotNone(bi.stock_entry)
        se = frappe.get_doc("Stock Entry", bi.stock_entry)
        self.assertEqual(se.docstatus, 1)

        # 6. Verify cancel rollbacks
        bi.cancel()
        flot.reload()
        self.assertEqual(flot.total_bales, 50)
        self.assertEqual(flot.net_weight_kg, 8000.0)
        se.reload()
        self.assertEqual(se.docstatus, 2)

    def test_03_lay_plan_generates_stock_entry_and_consumes_fabric_rolls(self):
        """Verify Lay Plan submission consumes Fabric Roll and creates Material Issue Stock Entry."""
        # 1. Setup Fabric Item
        fi_code = "FAB-STK-ITEM"
        if not frappe.db.exists("Fabric Item", fi_code):
            fi = frappe.get_doc({
                "doctype": "Fabric Item",
                "item_code": fi_code,
                "fabric_name": "Test Fabric Stock",
                "fabric_type": frappe.db.get_value("Fabric Type", {}, "name") or "Single Jersey",
                "fabric_construction": frappe.db.get_value("Fabric Construction", {}, "name") or "Single Jersey 24s",
                "shade": frappe.db.get_value("Shade Master", {}, "name") or "White",
                "nominal_gsm": 180.0,
                "cuttable_width_cm": 150.0,
                "erpnext_item": self.test_item_code
            }).insert(ignore_permissions=True)

        # 2. Setup Fabric Roll
        roll_barcode = "ROLL-STK-001"
        if not frappe.db.exists("Fabric Roll", roll_barcode):
            roll = frappe.get_doc({
                "doctype": "Fabric Roll",
                "roll_barcode": roll_barcode,
                "fabric_item": fi_code,
                "net_weight_kg": 25.0,
                "length_meters": 75.0,
                "measured_gsm": 180.0,
                "cuttable_width_cm": 150.0,
                "current_warehouse": self.source_wh,
                "status": "Available",
                "qc_grade": "Grade A"
            }).insert(ignore_permissions=True)
        else:
            roll = frappe.get_doc("Fabric Roll", roll_barcode)
            roll.status = "Available"
            roll.net_weight_kg = 25.0
            roll.save(ignore_permissions=True)

        # 3. Create Lay Plan consuming 20 kg with 5 kg remnant
        lp = frappe.get_doc({
            "doctype": "Lay Plan",
            "naming_series": "LAY-.YYYY.-.#####",
            "style": frappe.db.get_value("Style Master", {}, "name") or "TEST-STYLE",
            "marker": frappe.db.get_value("Marker Planning", {}, "name") or "TEST-MARKER",
            "total_plies": 40,
            "rolls": [{
                "fabric_roll": roll_barcode,
                "start_weight_kg": 25.0,
                "end_weight_kg": 5.0,
                "plies_spread": 40
            }]
        })
        lp.insert(ignore_permissions=True)
        lp.submit()

        # 4. Verify roll remaining weight updated
        roll.reload()
        self.assertEqual(roll.net_weight_kg, 5.0)

        # 5. Verify linked Stock Entry created
        self.assertIsNotNone(lp.stock_entry)
        se = frappe.get_doc("Stock Entry", lp.stock_entry)
        self.assertEqual(se.docstatus, 1)
        self.assertEqual(se.stock_entry_type, "Material Issue")

        # 6. Verify cancellation restores roll and cancels stock entry
        lp.cancel()
        roll.reload()
        self.assertEqual(roll.net_weight_kg, 25.0)
        self.assertEqual(roll.status, "Available")
        se.reload()
        self.assertEqual(se.docstatus, 2)

    def test_04_gravitas_zero_core_integrity(self):
        """Assert zero modifications to apps/frappe and apps/erpnext."""
        res_frappe = subprocess.run(["git", "status", "--porcelain"], cwd="/home/pavithran/frappe-bench/apps/frappe", capture_output=True, text=True)
        self.assertEqual(res_frappe.stdout.strip(), "", "Apps/frappe modified! Zero-core touch violated.")

        res_erpnext = subprocess.run(["git", "status", "--porcelain"], cwd="/home/pavithran/frappe-bench/apps/erpnext", capture_output=True, text=True)
        self.assertEqual(res_erpnext.stdout.strip(), "", "Apps/erpnext modified! Zero-core touch violated.")
