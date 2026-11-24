import subprocess
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, today
from ob_apparel.utils.conversions import (
    calculate_fabric_weight_from_linear_length,
    calculate_linear_meters_from_weight,
    calculate_delivery_weight_variance
)

class TestTM03FabricRollControl(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.setup_test_prerequisites()

    def setup_test_prerequisites(self):
        # Ensure standard ERPNext Fabric Items exist (Zero-Core Touch: standard Item)
        if not frappe.db.exists("Item", "TEST_FAB_SJ_NAVY"):
            fi = frappe.get_doc({
                "doctype": "Item",
                "item_code": "TEST_FAB_SJ_NAVY",
                "item_name": "Test Single Jersey 160 GSM Navy",
                "item_group": "Raw Material",
                "stock_uom": "Kg",
                "is_stock_item": 1,
                "gst_hsn_code": "600622",
                "valuation_rate": 280.0
            })
            fi.insert(ignore_permissions=True)

        if not frappe.db.exists("Item", "TEST_FAB_TWILL_OPEN"):
            fi2 = frappe.get_doc({
                "doctype": "Item",
                "item_code": "TEST_FAB_TWILL_OPEN",
                "item_name": "Test Twill Open Width 150cm",
                "item_group": "Raw Material",
                "stock_uom": "Kg",
                "is_stock_item": 1,
                "gst_hsn_code": "600622",
                "valuation_rate": 320.0
            })
            fi2.insert(ignore_permissions=True)

        # Ensure warehouses exist for test site
        company = frappe.db.get_single_value("Global Defaults", "default_company") or frappe.db.get_value("Company", {}, "name")
        self.company = company
        for wh_name in ["Stores - BVK", "Work In Progress - BVK"]:
            if not frappe.db.exists("Warehouse", wh_name):
                try:
                    wh = frappe.get_doc({
                        "doctype": "Warehouse",
                        "warehouse_name": wh_name.split(" - ")[0],
                        "company": company
                    })
                    wh.insert(ignore_permissions=True)
                except Exception:
                    pass

    # =========================================================================
    # TIER 1: UNIT TESTS (Formulas, Boundaries, Conversions & Validations)
    # =========================================================================

    def test_01_unit_fabric_roll_net_weight_math(self):
        """Unit Test: Verify net weight calculation (Gross - Tare) and rejection of zero/negative values."""
        roll = frappe.get_doc({
            "doctype": "Fabric Roll",
            "roll_barcode": "UT_ROLL_WT_01",
            "fabric_item": "TEST_FAB_SJ_NAVY",
            "gross_weight_kg": 25.500,
            "tare_weight_kg": 0.500,
            "length_meters": 110.0,
            "measured_gsm": 162.0
        })
        roll.insert(ignore_permissions=True)
        self.assertAlmostEqual(flt(roll.net_weight_kg), 25.000, places=3)

        # Zero or negative net weight must fail validation
        invalid_roll = frappe.get_doc({
            "doctype": "Fabric Roll",
            "roll_barcode": "UT_ROLL_FAIL_01",
            "fabric_item": "TEST_FAB_SJ_NAVY",
            "gross_weight_kg": 0.500,
            "tare_weight_kg": 0.500,
            "length_meters": 100.0
        })
        self.assertRaises(frappe.ValidationError, invalid_roll.insert)

    def test_02_unit_inward_delivery_weight_variance_math(self):
        """Unit Test: CMP-02 Hard Gate: Detect and alert weight variance exceeding +-3.0%."""
        # 1. Excess shortage test: invoiced 100kg, scale 95kg (-5% variance -> shortage alert)
        calc_excess = calculate_delivery_weight_variance(95.0, 100.0, 3.0)
        self.assertEqual(calc_excess["variance_kg"], -5.0)
        self.assertEqual(calc_excess["variance_percent"], -5.0)
        self.assertEqual(calc_excess["status"], "Excess Deviation Alert")
        self.assertTrue(calc_excess["is_shortage"])

        # 2. Within tolerance test: invoiced 100kg, scale 99kg (-1% variance -> within tolerance)
        calc_ok = calculate_delivery_weight_variance(99.0, 100.0, 3.0)
        self.assertEqual(calc_ok["variance_kg"], -1.0)
        self.assertEqual(calc_ok["variance_percent"], -1.0)
        self.assertEqual(calc_ok["status"], "Within Tolerance")

        # 3. Fabric Inward document validation
        inw = frappe.get_doc({
            "doctype": "Fabric Inward",
            "posting_date": today(),
            "mill_delivery_note": "CHALLAN-UT-01",
            "mill_invoiced_weight_kg": 100.0,
            "physical_scale_weight_kg": 105.0,
            "rolls": [
                {
                    "roll_barcode": "UT_INW_ROLL_01",
                    "fabric_item": "TEST_FAB_SJ_NAVY",
                    "net_weight_kg": 105.0,
                    "length_meters": 450.0,
                    "measured_gsm": 160.0
                }
            ]
        })
        inw.validate()
        self.assertEqual(inw.variance_status, "Excess Deviation Alert")
        self.assertEqual(flt(inw.weight_variance_percent), 5.0)

    def test_03_unit_fabric_weight_and_linear_length_math(self):
        """Unit Test: Pure math fabric weight from linear meters, width, and GSM."""
        # Single jersey: length=100m, cuttable width=80cm, GSM=160 -> weight = (100 * 80 * 160) / 100,000 = 12.8 kg
        wt = calculate_fabric_weight_from_linear_length(length_m=100.0, width_cm=80.0, gsm=160.0)
        self.assertAlmostEqual(wt, 12.800, places=3)

        # Reversible calculation: length = (12.8 * 100,000) / (80 * 160) = 100m
        len_m = calculate_linear_meters_from_weight(weight_kg=12.800, width_cm=80.0, gsm=160.0)
        self.assertAlmostEqual(len_m, 100.0, places=2)

        # Boundary checks
        self.assertRaises(frappe.ValidationError, calculate_fabric_weight_from_linear_length, 0, 80, 160)
        self.assertRaises(frappe.ValidationError, calculate_fabric_weight_from_linear_length, 100, -1, 160)

    def test_04_unit_fabric_roll_autonaming_and_barcode(self):
        """Unit Test: Roll barcode auto-generation and uppercase enforcement."""
        # 1. Lowercase barcode uppercase conversion
        roll1 = frappe.get_doc({
            "doctype": "Fabric Roll",
            "roll_barcode": "roll_case_test_01",
            "fabric_item": "TEST_FAB_SJ_NAVY",
            "gross_weight_kg": 20.5,
            "tare_weight_kg": 0.5,
            "length_meters": 90.0,
            "measured_gsm": 160.0
        })
        roll1.insert(ignore_permissions=True)
        self.assertEqual(roll1.name, "ROLL_CASE_TEST_01")
        self.assertEqual(roll1.roll_barcode, "ROLL_CASE_TEST_01")

        # 2. Empty barcode auto-generation
        roll2 = frappe.get_doc({
            "doctype": "Fabric Roll",
            "fabric_item": "TEST_FAB_SJ_NAVY",
            "gross_weight_kg": 22.5,
            "tare_weight_kg": 0.5,
            "length_meters": 100.0,
            "measured_gsm": 160.0
        })
        roll2.insert(ignore_permissions=True)
        self.assertTrue(roll2.name.startswith("ROL-"))
        self.assertTrue(roll2.roll_barcode.startswith("ROL-"))

    def test_05_unit_roll_remnant_validation(self):
        """Unit Test: Roll Remnant recording and parent roll tagging."""
        roll = frappe.get_doc({
            "doctype": "Fabric Roll",
            "roll_barcode": "UT_ROLL_REMNANT_SRC",
            "fabric_item": "TEST_FAB_SJ_NAVY",
            "gross_weight_kg": 30.5,
            "tare_weight_kg": 0.5,
            "length_meters": 130.0,
            "measured_gsm": 160.0
        })
        roll.insert(ignore_permissions=True)

        rem = frappe.get_doc({
            "doctype": "Roll Remnant",
            "original_roll": roll.name,
            "fabric_item": "TEST_FAB_SJ_NAVY",
            "remnant_length_meters": 3.5,
            "remnant_weight_kg": 0.85,
            "rack_location": "RACK-REM-01"
        })
        rem.insert(ignore_permissions=True)
        rem.submit()

        # Parent roll status is tagged as Remnant
        roll.reload()
        self.assertEqual(roll.status, "Remnant")

    # =========================================================================
    # TIER 2: INTEGRATION TESTS (DocType Interlocking, Stock Entries & Reports)
    # =========================================================================

    def test_06_integration_fabric_inward_creates_rolls_and_stock_receipt(self):
        """Integration Test: Fabric Inward auto-creates rolls in Quarantine and posts Stock Entry."""
        target_wh = "Stores - BVK" if frappe.db.exists("Warehouse", "Stores - BVK") else None
        inw = frappe.get_doc({
            "doctype": "Fabric Inward",
            "posting_date": today(),
            "mill_delivery_note": "MDN-INT-001",
            "mill_invoiced_weight_kg": 50.0,
            "physical_scale_weight_kg": 50.1,
            "default_warehouse": target_wh,
            "rolls": [
                {
                    "roll_barcode": "INT_INW_ROL_01",
                    "fabric_item": "TEST_FAB_SJ_NAVY",
                    "gross_weight_kg": 50.6,
                    "tare_weight_kg": 0.5,
                    "net_weight_kg": 50.1,
                    "length_meters": 220.0,
                    "measured_gsm": 160.0,
                    "cuttable_width_cm": 80.0,
                    "rack_location": "RACK-A1"
                }
            ]
        })
        inw.insert(ignore_permissions=True)
        inw.submit()

        # Verify Fabric Roll was auto-created in Quarantine
        self.assertTrue(frappe.db.exists("Fabric Roll", "INT_INW_ROL_01"))
        roll = frappe.get_doc("Fabric Roll", "INT_INW_ROL_01")
        self.assertEqual(roll.status, "Quarantine")
        self.assertEqual(roll.qc_grade, "Quarantine")
        self.assertEqual(roll.rack_location, "RACK-A1")

        # Verify Stock Entry link if warehouse was specified
        if target_wh:
            self.assertTrue(inw.stock_entry)
            se = frappe.get_doc("Stock Entry", inw.stock_entry)
            self.assertEqual(se.docstatus, 1)
            self.assertEqual(se.stock_entry_type, "Material Receipt")

    def test_07_integration_fabric_transfer_locks_rolls_and_stock_movement(self):
        """Integration Test: Fabric Transfer acquires locks, updates roll status to In Spreading, and posts Stock Entry."""
        # Create available roll
        src_wh = "Stores - BVK" if frappe.db.exists("Warehouse", "Stores - BVK") else None
        tgt_wh = "Work In Progress - BVK" if frappe.db.exists("Warehouse", "Work In Progress - BVK") else None

        roll = frappe.get_doc({
            "doctype": "Fabric Roll",
            "roll_barcode": "INT_TRSF_ROL_01",
            "fabric_item": "TEST_FAB_SJ_NAVY",
            "gross_weight_kg": 25.5,
            "tare_weight_kg": 0.5,
            "length_meters": 110.0,
            "measured_gsm": 160.0,
            "current_warehouse": src_wh,
            "status": "Available"
        })
        roll.insert(ignore_permissions=True)

        if src_wh and tgt_wh:
            trsf = frappe.get_doc({
                "doctype": "Fabric Transfer",
                "posting_date": today(),
                "from_warehouse": src_wh,
                "to_warehouse": tgt_wh,
                "purpose": "Issue to Cutting Table",
                "rolls": [
                    {
                        "roll_barcode": "INT_TRSF_ROL_01",
                        "fabric_item": "TEST_FAB_SJ_NAVY",
                        "net_weight_kg": 25.0,
                        "length_meters": 110.0
                    }
                ]
            })
            trsf.insert(ignore_permissions=True)
            trsf.submit()

            # Verify status and warehouse update
            roll.reload()
            self.assertEqual(roll.status, "In Spreading")
            self.assertEqual(roll.current_warehouse, tgt_wh)
            self.assertTrue(trsf.stock_entry)

            # Test cancellation reverts roll
            trsf.cancel()
            roll.reload()
            self.assertEqual(roll.current_warehouse, src_wh)
            self.assertEqual(roll.status, "Available")

    def test_08_integration_fabric_lot_aggregation(self):
        """Integration Test: Fabric Lot aggregates total weight, total length, and average GSM."""
        lot = frappe.get_doc({
            "doctype": "Fabric Lot",
            "lot_number": "INT_LOT_AGG_01",
            "fabric_item": "TEST_FAB_SJ_NAVY"
        })
        lot.insert(ignore_permissions=True)

        # Link 2 rolls to this lot
        for i, (wt, length, gsm) in enumerate([(24.0, 100.0, 160.0), (26.0, 110.0, 164.0)], start=1):
            frappe.get_doc({
                "doctype": "Fabric Roll",
                "roll_barcode": f"INT_LOT_ROL_{i}",
                "fabric_item": "TEST_FAB_SJ_NAVY",
                "fabric_lot": lot.name,
                "gross_weight_kg": wt + 0.5,
                "tare_weight_kg": 0.5,
                "length_meters": length,
                "measured_gsm": gsm
            }).insert(ignore_permissions=True)

        lot.update_totals()
        lot.reload()
        self.assertEqual(lot.total_rolls, 2)
        self.assertAlmostEqual(flt(lot.total_weight_kg), 50.0, places=2)
        self.assertAlmostEqual(flt(lot.total_length_meters), 210.0, places=2)
        self.assertAlmostEqual(flt(lot.average_gsm), 162.0, places=2)

    def test_09_integration_fabric_roll_stock_ledger_report(self):
        """Integration Test: Execute Fabric Roll Stock Ledger Report."""
        from ob_apparel.fabric_and_roll_control.report.fabric_roll_stock_ledger.fabric_roll_stock_ledger import execute
        columns, data = execute()
        self.assertTrue(len(columns) >= 9)
        self.assertTrue(len(data) >= 1)

    def test_10_integration_mill_variance_report(self):
        """Integration Test: Execute Mill Weight vs Delivery Variance Report."""
        from ob_apparel.fabric_and_roll_control.report.roll_weight_vs_delivery_variance.roll_weight_vs_delivery_variance import execute
        columns, data, chart, msg, summary = execute()
        self.assertTrue(len(columns) >= 8)
        self.assertIsNotNone(summary)

    # =========================================================================
    # ARCHITECTURAL DISCIPLINE: ZERO-CORE TOUCH INTEGRITY
    # =========================================================================

    def test_11_gravitas_zero_core_integrity(self):
        """Discipline Test: Verify zero core files in apps/frappe or apps/erpnext were modified."""
        for core_app in ["frappe", "erpnext"]:
            app_dir = f"/home/pavithran/frappe-bench/apps/{core_app}"
            res = subprocess.run(["git", "status", "--porcelain"], cwd=app_dir, capture_output=True, text=True)
            self.assertEqual(res.stdout.strip(), "", f"Core app {core_app} has modified files! Zero-core discipline violated.")
