import subprocess
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, today

from ob_apparel.fibre_spinning_and_yarn.report.blend_yield_and_mass_balance_report.blend_yield_and_mass_balance_report import (
    execute as execute_mass_balance_report,
)
from ob_apparel.fibre_spinning_and_yarn.report.yarn_quality_and_csp_matrix_report.yarn_quality_and_csp_matrix_report import (
    execute as execute_csp_matrix_report,
)


class TestTM02FibreSpinningYarn(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.setup_test_prerequisites()

    def setup_test_prerequisites(self):
        # 1. Ensure test Fibre Types exist
        if not frappe.db.exists("Fibre Type", "COT"):
            frappe.get_doc({
                "doctype": "Fibre Type",
                "fibre_code": "COT",
                "fibre_name": "Cotton",
                "fibre_category": "Natural",
                "standard_moisture_regain_percent": 8.5,
            }).insert(ignore_permissions=True)

        if not frappe.db.exists("Fibre Type", "POLY"):
            frappe.get_doc({
                "doctype": "Fibre Type",
                "fibre_code": "POLY",
                "fibre_name": "Polyester",
                "fibre_category": "Synthetic",
                "standard_moisture_regain_percent": 0.4,
            }).insert(ignore_permissions=True)

        # 2. Ensure test Supplier exists
        if not frappe.db.exists("Supplier", "TEST-GINNER"):
            frappe.get_doc({
                "doctype": "Supplier",
                "supplier_name": "TEST-GINNER",
                "supplier_group": "Raw Material",
            }).insert(ignore_permissions=True)

        # 3. Ensure test Yarn Count Master exists
        if not frappe.db.exists("Yarn Count Master", "30S_NE"):
            frappe.get_doc({
                "doctype": "Yarn Count Master",
                "count_code": "30S_NE",
                "count_name": "30s Ne",
                "count_system": "English Cotton Count (Ne)",
                "nominal_value": 30.0,
            }).insert(ignore_permissions=True)

        # 4. Ensure test Yarn Blend Master exists
        if not frappe.db.exists("Yarn Blend Master", "100_COT"):
            frappe.get_doc({
                "doctype": "Yarn Blend Master",
                "blend_code": "100_COT",
                "blend_name": "100% Cotton",
                "components": [{"fibre_type": "COT", "percentage": 100.0}],
            }).insert(ignore_permissions=True)

        # 5. Ensure test Machine Master exists
        if not frappe.db.exists("Machine Master", "KNIT-01"):
            frappe.get_doc({
                "doctype": "Machine Master",
                "machine_code": "KNIT-01",
                "machine_name": "Mayer & Cie Circular Knitting 30 Inch",
                "machine_type": "Knitting Circular",
                "department": "Knitting",
                "spindle_count": 0,
            }).insert(ignore_permissions=True)

        # 6. Ensure test Yarn Item exists
        if not frappe.db.exists("Yarn Item", "TEST-30S-CH"):
            frappe.get_doc({
                "doctype": "Yarn Item",
                "yarn_item_code": "TEST-30S-CH",
                "yarn_item_name": "Test 30s Combed Hosiery",
                "yarn_count": "30S_NE",
                "yarn_blend": "100_COT",
                "min_csp_required": 2800.0,
                "standard_cone_weight_kg": 2.0,
                "cones_per_carton": 24,
                "standard_carton_weight_kg": 48.0,
            }).insert(ignore_permissions=True)

        # 7. Ensure test Spinning Process Route exists
        if not frappe.db.exists("Spinning Process Route", "TEST-COMBED-ROUTE"):
            frappe.get_doc({
                "doctype": "Spinning Process Route",
                "route_name": "TEST-COMBED-ROUTE",
                "spinning_system": "Ring Spinning",
                "blowroom": 1,
                "carding": 1,
                "drawing_1": 1,
                "combing": 1,
                "drawing_2": 1,
                "simplex_roving": 1,
                "ring_spinning": 1,
                "winding_auto_coner": 1,
                "conditioning_ycp": 1,
                "packing": 1,
            }).insert(ignore_permissions=True)

    # =========================================================================
    # TIER 1: UNIT TESTS (Boundary Validations, Math Formulas, Percentage Totals)
    # =========================================================================

    def test_01_unit_moisture_regain_commercial_weight_math(self):
        """Unit Test: Moisture formula (e.g. 17,000kg at 9.5% probe moisture vs 8.5% standard regain).
        Formula (BIS/ASTM D2495): W_comm = Net * (100 + StdRegain) / (100 + ProbeMoisture)
        """
        # Case 1: 17,000kg net, probe 9.5% vs standard 8.5%
        # Expected: 17000.0 * (108.5 / 109.5) = 16844.75 kg
        inw1 = frappe.new_doc("Fibre Inward")
        inw1.gross_weight_kg = 17500.0
        inw1.tare_weight_kg = 500.0
        inw1.moisture_probe_percent = 9.5
        inw1.standard_moisture_regain_percent = 8.5
        inw1.invoice_weight_kg = 17000.0
        inw1.validate()

        self.assertEqual(flt(inw1.net_weight_kg), 17000.0)
        self.assertEqual(flt(inw1.commercial_dry_weight_kg), 16844.75)
        self.assertEqual(flt(inw1.weight_variance_kg), 0.0)
        self.assertEqual(flt(inw1.weight_variance_percent), 0.0)

        # Case 2: Equal moisture: Probe 8.5% == Standard 8.5% -> Commercial Weight == Net Weight
        inw2 = frappe.new_doc("Fibre Inward")
        inw2.gross_weight_kg = 17500.0
        inw2.tare_weight_kg = 500.0
        inw2.moisture_probe_percent = 8.5
        inw2.standard_moisture_regain_percent = 8.5
        inw2.validate()
        self.assertEqual(flt(inw2.commercial_dry_weight_kg), 17000.0)

        # Case 3: Dryer fibre: Probe 7.0% vs Standard 8.5%
        # Expected: 17000.0 * (108.5 / 107.0) = 17238.32 kg
        inw3 = frappe.new_doc("Fibre Inward")
        inw3.gross_weight_kg = 17500.0
        inw3.tare_weight_kg = 500.0
        inw3.moisture_probe_percent = 7.0
        inw3.standard_moisture_regain_percent = 8.5
        inw3.validate()
        self.assertEqual(flt(inw3.commercial_dry_weight_kg), 17238.32)

        # Case 4: Invoice weight variance: Net 17000kg vs Invoice 16800kg (+200kg, +1.19%)
        inw4 = frappe.new_doc("Fibre Inward")
        inw4.gross_weight_kg = 17500.0
        inw4.tare_weight_kg = 500.0
        inw4.moisture_probe_percent = 8.5
        inw4.standard_moisture_regain_percent = 8.5
        inw4.invoice_weight_kg = 16800.0
        inw4.validate()
        self.assertEqual(flt(inw4.weight_variance_kg), 200.0)
        self.assertEqual(flt(inw4.weight_variance_percent), 1.19)

        # Case 5: Boundary validations: non-positive gross weight, negative tare, tare >= gross
        invalid_inw = frappe.new_doc("Fibre Inward")
        invalid_inw.gross_weight_kg = 0.0
        invalid_inw.tare_weight_kg = 10.0
        self.assertRaises(frappe.ValidationError, invalid_inw.validate)

        invalid_tare = frappe.new_doc("Fibre Inward")
        invalid_tare.gross_weight_kg = 100.0
        invalid_tare.tare_weight_kg = 150.0
        self.assertRaises(frappe.ValidationError, invalid_tare.validate)

    def test_02_unit_blend_recipe_100_percent_enforcement(self):
        """Unit Test: Ensure blend recipe components strictly sum to 100.0%."""
        # Case 1: Deficient recipe (60% + 35% = 95%) must throw ValidationError
        recipe_deficient = frappe.new_doc("Blend Recipe")
        recipe_deficient.recipe_code = "RECIPE-DEFICIENT"
        recipe_deficient.recipe_name = "Deficient 95% Blend"
        recipe_deficient.append("lines", {"fibre_type": "COT", "percentage": 60.0})
        recipe_deficient.append("lines", {"fibre_type": "POLY", "percentage": 35.0})
        self.assertRaises(frappe.ValidationError, recipe_deficient.validate)

        # Case 2: Excess recipe (60% + 45% = 105%) must throw ValidationError
        recipe_excess = frappe.new_doc("Blend Recipe")
        recipe_excess.recipe_code = "RECIPE-EXCESS"
        recipe_excess.recipe_name = "Excess 105% Blend"
        recipe_excess.append("lines", {"fibre_type": "COT", "percentage": 60.0})
        recipe_excess.append("lines", {"fibre_type": "POLY", "percentage": 45.0})
        self.assertRaises(frappe.ValidationError, recipe_excess.validate)

        # Case 3: Empty recipe lines must throw ValidationError
        recipe_empty = frappe.new_doc("Blend Recipe")
        recipe_empty.recipe_code = "RECIPE-EMPTY"
        recipe_empty.recipe_name = "Empty Recipe"
        self.assertRaises(frappe.ValidationError, recipe_empty.validate)

        # Case 4: Non-positive component percentage must throw ValidationError
        recipe_zero = frappe.new_doc("Blend Recipe")
        recipe_zero.recipe_code = "RECIPE-ZERO-PCT"
        recipe_zero.recipe_name = "Zero Percent Component"
        recipe_zero.append("lines", {"fibre_type": "COT", "percentage": 100.0})
        recipe_zero.append("lines", {"fibre_type": "POLY", "percentage": 0.0})
        self.assertRaises(frappe.ValidationError, recipe_zero.validate)

        # Case 5: Duplicate component fibre must throw ValidationError
        recipe_dup = frappe.new_doc("Blend Recipe")
        recipe_dup.recipe_code = "RECIPE-DUP"
        recipe_dup.recipe_name = "Duplicate Fibre Component"
        recipe_dup.append("lines", {"fibre_type": "COT", "percentage": 50.0})
        recipe_dup.append("lines", {"fibre_type": "COT", "percentage": 50.0})
        self.assertRaises(frappe.ValidationError, recipe_dup.validate)

        # Case 6: Valid 60/40 blend sums to exactly 100.0% -> passes
        recipe_valid_6040 = frappe.new_doc("Blend Recipe")
        recipe_valid_6040.recipe_code = "RECIPE-60-40"
        recipe_valid_6040.recipe_name = "Valid 60/40 PC Blend"
        recipe_valid_6040.append("lines", {"fibre_type": "COT", "percentage": 60.0})
        recipe_valid_6040.append("lines", {"fibre_type": "POLY", "percentage": 40.0})
        recipe_valid_6040.validate()
        self.assertEqual(recipe_valid_6040.recipe_code, "RECIPE-60-40")

        # Case 7: Valid 100% single component -> passes
        recipe_valid_100 = frappe.new_doc("Blend Recipe")
        recipe_valid_100.recipe_code = "RECIPE-100-COT"
        recipe_valid_100.recipe_name = "100% Combed Cotton"
        recipe_valid_100.append("lines", {"fibre_type": "COT", "percentage": 100.0})
        recipe_valid_100.validate()

    def test_03_unit_yarn_count_csp_calculation(self):
        """Unit Test: Ensure CSP = count * breaking load lbs and Gate G1 threshold enforcement."""
        # Case 1: Count 30.0 Ne * Breaking Load 100.0 lbs = 3000.0 CSP >= 2800 -> Passed Gate G1
        ytr_pass = frappe.new_doc("Yarn Test Report")
        ytr_pass.actual_count_ne = 30.0
        ytr_pass.lea_breaking_load_lbs = 100.0
        ytr_pass.min_csp_required = 2800.0
        ytr_pass.qc_result = "Passed"
        ytr_pass.thin_places_per_km = 10.0
        ytr_pass.thick_places_per_km = 20.0
        ytr_pass.neps_per_km = 30.0
        ytr_pass.validate()

        self.assertEqual(flt(ytr_pass.csp), 3000.0)
        self.assertEqual(ytr_pass.gate_g1_status, "Passed Gate G1")
        self.assertEqual(flt(ytr_pass.total_imperfections_ipi), 60.0)

        # Case 2: Sub-par strength (30.0 Ne * 80.0 lbs = 2400.0 CSP < 2800.0)
        # Attempting to mark QC Result as 'Passed' must throw Gate G1 ValidationError
        ytr_fail = frappe.new_doc("Yarn Test Report")
        ytr_fail.actual_count_ne = 30.0
        ytr_fail.lea_breaking_load_lbs = 80.0
        ytr_fail.min_csp_required = 2800.0
        ytr_fail.qc_result = "Passed"
        self.assertRaises(frappe.ValidationError, ytr_fail.validate)

        # Case 3: YarnTestParameter formula validation
        param = frappe.new_doc("Yarn Test Parameter")
        param.measured_count_ne = 30.0
        param.breaking_load_lbs = 95.0
        param.validate()
        self.assertEqual(flt(param.calculated_csp), 2850.0)

        # Case 4: Non-positive count or breaking load must throw ValidationError
        invalid_ytr = frappe.new_doc("Yarn Test Report")
        invalid_ytr.actual_count_ne = 0.0
        invalid_ytr.lea_breaking_load_lbs = 90.0
        self.assertRaises(frappe.ValidationError, invalid_ytr.validate)

    def test_04_unit_waste_entry_mass_balance_equation(self):
        """Unit Test: 6 waste categories + good yarn == input material within 1.2%."""
        # Case 1: Balanced within 1.2% invisible loss
        # Input: 1000kg. Waste = 35 + 25 + 40 + 5 + 10 + 5 = 120kg (12%). Good Yarn = 868kg (86.8%).
        # Variance = 1000 - (868 + 120) = 12.0kg (1.2% invisible loss).
        wst1 = frappe.new_doc("Waste Entry")
        wst1.input_fibre_kg = 1000.0
        wst1.good_production_kg = 868.0
        wst1.blowroom_waste_kg = 35.0
        wst1.carding_waste_kg = 25.0
        wst1.comber_noil_kg = 40.0
        wst1.drawing_roving_waste_kg = 5.0
        wst1.ring_frame_pneumafil_kg = 10.0
        wst1.winding_hard_waste_kg = 5.0
        wst1.validate()

        self.assertEqual(flt(wst1.total_waste_kg), 120.0)
        self.assertEqual(flt(wst1.waste_percentage), 12.0)
        self.assertEqual(flt(wst1.mass_balance_variance_kg), 12.0)
        self.assertEqual(flt(wst1.invisible_loss_percentage), 1.2)
        self.assertEqual(wst1.reconciliation_status, "Balanced")

        # Case 2: Unexplained Variance Alert (> 3.0% invisible loss)
        # Input: 1000kg. Waste: 120kg. Good: 800kg. Variance = 80kg (8.0% > 3.0%)
        wst2 = frappe.new_doc("Waste Entry")
        wst2.input_fibre_kg = 1000.0
        wst2.good_production_kg = 800.0
        wst2.blowroom_waste_kg = 35.0
        wst2.carding_waste_kg = 25.0
        wst2.comber_noil_kg = 40.0
        wst2.drawing_roving_waste_kg = 5.0
        wst2.ring_frame_pneumafil_kg = 10.0
        wst2.winding_hard_waste_kg = 5.0
        wst2.validate()
        self.assertEqual(flt(wst2.mass_balance_variance_kg), 80.0)
        self.assertEqual(flt(wst2.invisible_loss_percentage), 8.0)
        self.assertEqual(wst2.reconciliation_status, "Unexplained Variance Alert")

        # Case 3: Excess Waste Alert (> 25.0% total waste)
        # Input: 1000kg. Waste: 260kg (26.0%). Good: 730kg. Variance = 10kg (1.0%)
        wst3 = frappe.new_doc("Waste Entry")
        wst3.input_fibre_kg = 1000.0
        wst3.good_production_kg = 730.0
        wst3.blowroom_waste_kg = 80.0
        wst3.carding_waste_kg = 50.0
        wst3.comber_noil_kg = 80.0
        wst3.drawing_roving_waste_kg = 20.0
        wst3.ring_frame_pneumafil_kg = 20.0
        wst3.winding_hard_waste_kg = 10.0
        wst3.validate()
        self.assertEqual(flt(wst3.total_waste_kg), 260.0)
        self.assertEqual(flt(wst3.waste_percentage), 26.0)
        self.assertEqual(wst3.reconciliation_status, "Excess Waste Alert")

        # Case 4: Non-positive input fibre must throw ValidationError
        invalid_wst = frappe.new_doc("Waste Entry")
        invalid_wst.input_fibre_kg = 0.0
        invalid_wst.good_production_kg = 100.0
        self.assertRaises(frappe.ValidationError, invalid_wst.validate)

    # =========================================================================
    # TIER 2: INTEGRATION TESTS (DocType Interactions, Gate G1 Blocks, Reports)
    # =========================================================================

    def test_05_integration_fibre_inward_lot_creation(self):
        """Integration Test: Create Fibre Inward, submit, verify Fibre Lot status and rollup values."""
        lot_id = "INT-FLOT-01"
        if frappe.db.exists("Fibre Lot", lot_id):
            frappe.delete_doc("Fibre Lot", lot_id, force=1)

        lot = frappe.get_doc({
            "doctype": "Fibre Lot",
            "lot_number": lot_id,
            "fibre_type": "COT",
            "supplier": "TEST-GINNER",
            "status": "Quarantine Hold",
            "total_bales": 0,
            "gross_weight_kg": 0.0,
            "tare_weight_kg": 0.0,
            "net_weight_kg": 0.0,
            "commercial_weight_kg": 0.0,
        })
        lot.insert(ignore_permissions=True)
        self.assertEqual(lot.status, "Quarantine Hold")

        # Create and submit Fibre Inward
        inw = frappe.get_doc({
            "doctype": "Fibre Inward",
            "posting_date": today(),
            "fibre_lot": lot.name,
            "fibre_type": "COT",
            "supplier": "TEST-GINNER",
            "delivery_note_no": "DC-INT-001",
            "warehouse": "Stores - BVK",
            "bales_count": 50,
            "gross_weight_kg": 8600.0,
            "tare_weight_kg": 100.0,
            "moisture_probe_percent": 9.0,
            "standard_moisture_regain_percent": 8.5,
            "invoice_weight_kg": 8500.0,
        })
        inw.insert(ignore_permissions=True)
        inw.submit()

        # Verify lot rollup values
        lot.reload()
        self.assertEqual(lot.total_bales, 50)
        self.assertEqual(flt(lot.gross_weight_kg), 8600.0)
        self.assertEqual(flt(lot.tare_weight_kg), 100.0)
        self.assertEqual(flt(lot.net_weight_kg), 8500.0)
        # Expected commercial weight: 8500 * (108.5 / 109.0) = 8461.01 kg
        self.assertEqual(flt(lot.commercial_weight_kg), 8461.01)
        self.assertEqual(lot.warehouse, "Stores - BVK")
        self.assertEqual(lot.status, "Quarantine Hold")

        # Verify on_cancel roll back
        inw.cancel()
        lot.reload()
        self.assertEqual(lot.total_bales, 0)
        self.assertEqual(flt(lot.net_weight_kg), 0.0)
        self.assertEqual(flt(lot.commercial_weight_kg), 0.0)

    def test_06_integration_gate_g1_unreleased_yarn_block(self):
        """Integration Test: Gate G1 Block: Verify Yarn Issue to Machine raises ValidationError if Yarn Lot is on Quarantine Hold."""
        lot_id = "INT-YLOT-HOLD-01"
        if frappe.db.exists("Yarn Lot", lot_id):
            frappe.delete_doc("Yarn Lot", lot_id, force=1)

        lot = frappe.get_doc({
            "doctype": "Yarn Lot",
            "lot_number": lot_id,
            "yarn_item": "TEST-30S-CH",
            "warehouse": "Stores - BVK",
            "qc_status": "Quarantine Hold",
            "gross_weight_kg": 500.0,
            "tare_weight_kg": 10.0,
            "net_weight_kg": 490.0,
            "total_cartons": 10,
            "total_cones": 240,
        })
        lot.insert(ignore_permissions=True)
        self.assertEqual(lot.qc_status, "Quarantine Hold")

        # Attempt to issue unreleased yarn to machine
        issue = frappe.get_doc({
            "doctype": "Yarn Issue to Machine",
            "posting_date": today(),
            "machine": "KNIT-01",
            "department": "Knitting",
            "source_warehouse": "Stores - BVK",
            "items": [
                {
                    "yarn_lot": lot.name,
                    "yarn_item": "TEST-30S-CH",
                    "cones": 100,
                    "net_weight_kg": 200.0,
                }
            ],
        })

        with self.assertRaises(frappe.ValidationError) as exc:
            issue.validate()
        self.assertIn("Gate G1 Block", str(exc.exception))
        self.assertIn("Quarantine Hold", str(exc.exception))

    def test_07_integration_yarn_approval_release_workflow(self):
        """Integration Test: Yarn Approval workflow releases lot from Quarantine Hold and permits issuance."""
        lot_id = "INT-YLOT-APP-01"
        if frappe.db.exists("Yarn Lot", lot_id):
            frappe.delete_doc("Yarn Lot", lot_id, force=1)

        lot = frappe.get_doc({
            "doctype": "Yarn Lot",
            "lot_number": lot_id,
            "yarn_item": "TEST-30S-CH",
            "warehouse": "Stores - BVK",
            "qc_status": "Quarantine Hold",
            "gross_weight_kg": 1000.0,
            "tare_weight_kg": 20.0,
            "net_weight_kg": 980.0,
            "total_cartons": 20,
            "total_cones": 480,
        })
        lot.insert(ignore_permissions=True)

        # Step 1: Create and submit passing Yarn Test Report
        ytr = frappe.get_doc({
            "doctype": "Yarn Test Report",
            "posting_date": today(),
            "yarn_lot": lot.name,
            "yarn_item": "TEST-30S-CH",
            "actual_count_ne": 30.0,
            "lea_breaking_load_lbs": 100.0,  # CSP = 3000 >= 2800
            "min_csp_required": 2800.0,
            "qc_result": "Passed",
        })
        ytr.insert(ignore_permissions=True)
        ytr.submit()
        self.assertEqual(flt(ytr.csp), 3000.0)
        self.assertEqual(ytr.gate_g1_status, "Passed Gate G1")

        # Step 2: Create and submit Yarn Approval
        yap = frappe.get_doc({
            "doctype": "Yarn Approval",
            "posting_date": today(),
            "yarn_lot": lot.name,
            "yarn_test_report": ytr.name,
            "approval_status": "Released",
        })
        yap.insert(ignore_permissions=True)
        yap.submit()

        # Step 3: Verify lot status transitioned to Released
        lot.reload()
        self.assertEqual(lot.qc_status, "Released")

        # Step 4: Issue released yarn to knitting machine -> now succeeds cleanly
        issue = frappe.get_doc({
            "doctype": "Yarn Issue to Machine",
            "posting_date": today(),
            "machine": "KNIT-01",
            "department": "Knitting",
            "source_warehouse": "Stores - BVK",
            "items": [
                {
                    "yarn_lot": lot.name,
                    "yarn_item": "TEST-30S-CH",
                    "cones": 100,
                    "net_weight_kg": 200.0,
                }
            ],
        })
        issue.insert(ignore_permissions=True)
        issue.submit()
        self.assertEqual(issue.docstatus, 1)
        self.assertEqual(flt(issue.total_weight_kg), 200.0)
        self.assertEqual(issue.total_cones_issued, 100)

    def test_08_integration_mass_balance_report_query(self):
        """Integration Test: Run blend_yield_and_mass_balance_report.execute() and verify columns & data."""
        # Ensure a test Waste Entry exists
        wst = frappe.get_doc({
            "doctype": "Waste Entry",
            "entry_date": today(),
            "warehouse": "Stores - BVK",
            "input_fibre_kg": 1000.0,
            "good_production_kg": 868.0,
            "blowroom_waste_kg": 35.0,
            "carding_waste_kg": 25.0,
            "comber_noil_kg": 40.0,
            "drawing_roving_waste_kg": 5.0,
            "ring_frame_pneumafil_kg": 10.0,
            "winding_hard_waste_kg": 5.0,
        })
        wst.insert(ignore_permissions=True)
        wst.submit()

        # Execute report
        columns, data = execute_mass_balance_report({})
        self.assertTrue(len(columns) >= 7)

        col_fields = [c["fieldname"] for c in columns]
        self.assertIn("name", col_fields)
        self.assertIn("input_kg", col_fields)
        self.assertIn("good_yarn_kg", col_fields)
        self.assertIn("total_waste_kg", col_fields)
        self.assertIn("variance_kg", col_fields)
        self.assertIn("mass_balance_status", col_fields)

        self.assertTrue(len(data) >= 1)
        # Find created entry in data
        matching_rows = [r for r in data if r.get("name") == wst.name]
        self.assertTrue(len(matching_rows) >= 1)
        row = matching_rows[0]
        self.assertEqual(flt(row["input_kg"]), 1000.0)
        self.assertEqual(flt(row["good_yarn_kg"]), 868.0)
        self.assertEqual(flt(row["total_waste_kg"]), 120.0)
        self.assertEqual(flt(row["variance_kg"]), 12.0)
        self.assertIn(row["mass_balance_status"], ["Within Limit", "Balanced"])

    def test_09_integration_csp_matrix_report_query(self):
        """Integration Test: Run yarn_quality_and_csp_matrix_report.execute() and verify columns & data."""
        lot_id = "INT-YLOT-RPT-01"
        if not frappe.db.exists("Yarn Lot", lot_id):
            frappe.get_doc({
                "doctype": "Yarn Lot",
                "lot_number": lot_id,
                "yarn_item": "TEST-30S-CH",
                "warehouse": "Stores - BVK",
                "qc_status": "Released",
                "gross_weight_kg": 500.0,
                "tare_weight_kg": 10.0,
                "net_weight_kg": 490.0,
            }).insert(ignore_permissions=True)

        ytr = frappe.get_doc({
            "doctype": "Yarn Test Report",
            "posting_date": today(),
            "yarn_lot": lot_id,
            "yarn_item": "TEST-30S-CH",
            "actual_count_ne": 30.0,
            "lea_breaking_load_lbs": 98.0,  # CSP = 2940
            "min_csp_required": 2800.0,
            "qc_result": "Passed",
        })
        ytr.insert(ignore_permissions=True)
        ytr.submit()

        # Execute report
        columns, data = execute_csp_matrix_report({})
        self.assertTrue(len(columns) >= 7)

        col_fields = [c["fieldname"] for c in columns]
        self.assertIn("name", col_fields)
        self.assertIn("yarn_lot", col_fields)
        self.assertIn("yarn_item", col_fields)
        self.assertIn("count", col_fields)
        self.assertIn("breaking_load", col_fields)
        self.assertIn("calculated_csp", col_fields)
        self.assertIn("gate_g1_compliance", col_fields)

        self.assertTrue(len(data) >= 1)
        matching_rows = [r for r in data if r.get("name") == ytr.name]
        self.assertTrue(len(matching_rows) >= 1)
        row = matching_rows[0]
        self.assertEqual(row["yarn_lot"], lot_id)
        self.assertEqual(row["yarn_item"], "TEST-30S-CH")
        self.assertEqual(flt(row["count"]), 30.0)
        self.assertEqual(flt(row["breaking_load"]), 98.0)
        self.assertEqual(flt(row["calculated_csp"]), 2940.0)
        self.assertEqual(row["gate_g1_compliance"], "Passed Gate G1")

    # =========================================================================
    # TIER 3: E2E LIFECYCLE AND GRAVITAS ZERO-CORE INTEGRITY
    # =========================================================================

    def test_10_e2e_fibre_bale_to_spun_yarn_lot_lifecycle(self):
        """E2E Test: Full lifecycle from raw fibre intake to finished released yarn issued to machine.
        1. Fibre Inward intake into quarantine
        2. Laboratory moisture/HVI testing and lot release
        3. Blend Order planning
        4. Blend Issue to blowroom
        5. Spinning Production Order scheduling
        6. Waste Entry mass balance reconciliation
        7. Yarn Lot packing into Quarantine Hold
        8. Gate G1 block enforcement
        9. Yarn Test Report and CSP verification
        10. Yarn Approval release
        11. Yarn Issue to circular knitting machine
        """
        # --- Step 1: Create Fibre Lot in Quarantine Hold ---
        flot_id = "E2E-FLOT-99"
        if frappe.db.exists("Fibre Lot", flot_id):
            frappe.delete_doc("Fibre Lot", flot_id, force=1)

        flot = frappe.get_doc({
            "doctype": "Fibre Lot",
            "lot_number": flot_id,
            "fibre_type": "COT",
            "supplier": "TEST-GINNER",
            "status": "Quarantine Hold",
            "total_bales": 0,
        })
        flot.insert(ignore_permissions=True)
        self.assertEqual(flot.status, "Quarantine Hold")

        # --- Step 2: Fibre Inward (100 bales, 17,000kg net, probe moisture 9.5% vs 8.5% standard) ---
        inw = frappe.get_doc({
            "doctype": "Fibre Inward",
            "posting_date": today(),
            "fibre_lot": flot.name,
            "fibre_type": "COT",
            "supplier": "TEST-GINNER",
            "delivery_note_no": "DC-E2E-99",
            "warehouse": "Stores - BVK",
            "bales_count": 100,
            "gross_weight_kg": 17500.0,
            "tare_weight_kg": 500.0,
            "moisture_probe_percent": 9.5,
            "standard_moisture_regain_percent": 8.5,
            "invoice_weight_kg": 17000.0,
        })
        inw.insert(ignore_permissions=True)
        inw.submit()

        flot.reload()
        self.assertEqual(flot.total_bales, 100)
        self.assertEqual(flt(flot.net_weight_kg), 17000.0)
        self.assertEqual(flt(flot.commercial_weight_kg), 16844.75)
        self.assertEqual(flot.status, "Quarantine Hold")

        # --- Step 3: Fibre Testing and Quality Release ---
        ftr = frappe.get_doc({
            "doctype": "Fibre Test Report",
            "posting_date": today(),
            "fibre_lot": flot.name,
            "fibre_type": "COT",
            "micronaire": 4.2,
            "upper_half_mean_length_mm": 29.5,
            "strength_g_tex": 30.5,
            "trash_content_percent": 2.2,
            "moisture_percent": 8.5,
            "qc_status": "Passed",
        })
        ftr.insert(ignore_permissions=True)
        ftr.submit()

        flot.reload()
        self.assertEqual(flot.status, "Released")
        self.assertEqual(flt(flot.average_micronaire), 4.2)
        self.assertEqual(flt(flot.average_strength_g_tex), 30.5)

        # --- Step 4: Blend Order Planning ---
        # Ensure Blend Recipe exists
        recipe_code = "RECIPE-100-COT-E2E"
        if not frappe.db.exists("Blend Recipe", recipe_code):
            frappe.get_doc({
                "doctype": "Blend Recipe",
                "recipe_code": recipe_code,
                "recipe_name": "100% Cotton Combed E2E",
                "target_micronaire": 4.2,
                "lines": [{"fibre_type": "COT", "percentage": 100.0}],
            }).insert(ignore_permissions=True)

        blend_order = frappe.get_doc({
            "doctype": "Blend Order",
            "order_date": today(),
            "blend_recipe": recipe_code,
            "laydown_mixing_bay": "Bay-01",
            "planned_quantity_kg": 16500.0,
            "total_bales_planned": 95,
        })
        blend_order.insert(ignore_permissions=True)
        blend_order.submit()
        self.assertEqual(blend_order.status, "Planned")

        # --- Step 5: Blowroom Blend Issue from Released Lot ---
        blend_issue = frappe.get_doc({
            "doctype": "Blend Issue",
            "posting_date": today(),
            "blend_order": blend_order.name,
            "fibre_lot": flot.name,
            "source_warehouse": "Stores - BVK",
            "target_warehouse": "Work In Progress - BVK",
            "bales_issued": 95,
            "net_weight_issued_kg": 16500.0,
        })
        blend_issue.insert(ignore_permissions=True)
        blend_issue.submit()

        blend_order.reload()
        self.assertEqual(blend_order.status, "Issued to Blowroom")

        # --- Step 6: Spinning Production Order Scheduling ---
        spin_order = frappe.get_doc({
            "doctype": "Spinning Production Order",
            "order_date": today(),
            "yarn_count": "30S_NE",
            "blend_recipe": recipe_code,
            "process_route": "TEST-COMBED-ROUTE",
            "allocated_spindles": 1200,
            "planned_quantity_kg": 14500.0,
            "planned_start_date": today(),
            "planned_end_date": today(),
        })
        spin_order.insert(ignore_permissions=True)
        spin_order.submit()
        self.assertEqual(spin_order.status, "Scheduled")

        # --- Step 7: Waste Entry Mass Balance Reconciliation ---
        # Input 16500kg. Waste = 1800kg (10.91%). Good yarn = 14500kg (87.88%).
        # Variance = 16500 - (14500 + 1800) = 200kg (1.21% invisible loss, Balanced)
        waste = frappe.get_doc({
            "doctype": "Waste Entry",
            "entry_date": today(),
            "production_order": spin_order.name,
            "warehouse": "Stores - BVK",
            "input_fibre_kg": 16500.0,
            "good_production_kg": 14500.0,
            "blowroom_waste_kg": 500.0,
            "carding_waste_kg": 300.0,
            "comber_noil_kg": 600.0,
            "drawing_roving_waste_kg": 100.0,
            "ring_frame_pneumafil_kg": 200.0,
            "winding_hard_waste_kg": 100.0,
        })
        waste.insert(ignore_permissions=True)
        waste.submit()
        self.assertEqual(flt(waste.total_waste_kg), 1800.0)
        self.assertEqual(flt(waste.mass_balance_variance_kg), 200.0)
        self.assertEqual(flt(waste.invisible_loss_percentage), 1.21)
        self.assertEqual(waste.reconciliation_status, "Balanced")

        # --- Step 8: Yarn Lot Receipt into Quarantine Hold ---
        ylot_id = "E2E-YLOT-99"
        if frappe.db.exists("Yarn Lot", ylot_id):
            frappe.delete_doc("Yarn Lot", ylot_id, force=1)

        ylot = frappe.get_doc({
            "doctype": "Yarn Lot",
            "lot_number": ylot_id,
            "yarn_item": "TEST-30S-CH",
            "production_order": spin_order.name,
            "warehouse": "Stores - BVK",
            "qc_status": "Quarantine Hold",
            "gross_weight_kg": 14600.0,
            "tare_weight_kg": 100.0,
            "net_weight_kg": 14500.0,
            "total_cartons": 300,
            "total_cones": 7200,
        })
        ylot.insert(ignore_permissions=True)
        self.assertEqual(ylot.qc_status, "Quarantine Hold")

        # --- Step 9: Gate G1 Enforcement: Verify Unreleased Lot Cannot Be Issued ---
        premature_issue = frappe.get_doc({
            "doctype": "Yarn Issue to Machine",
            "posting_date": today(),
            "machine": "KNIT-01",
            "department": "Knitting",
            "source_warehouse": "Stores - BVK",
            "items": [
                {
                    "yarn_lot": ylot.name,
                    "yarn_item": "TEST-30S-CH",
                    "cones": 500,
                    "net_weight_kg": 1000.0,
                }
            ],
        })
        with self.assertRaises(frappe.ValidationError):
            premature_issue.validate()

        # --- Step 10: Yarn Lab Testing & Approval Release ---
        ytr = frappe.get_doc({
            "doctype": "Yarn Test Report",
            "posting_date": today(),
            "yarn_lot": ylot.name,
            "yarn_item": "TEST-30S-CH",
            "actual_count_ne": 30.2,
            "lea_breaking_load_lbs": 98.0,  # CSP = 30.2 * 98.0 = 2959.6 >= 2800.0
            "min_csp_required": 2800.0,
            "qc_result": "Passed",
            "thin_places_per_km": 15.0,
            "thick_places_per_km": 25.0,
            "neps_per_km": 40.0,
        })
        ytr.insert(ignore_permissions=True)
        ytr.submit()
        self.assertEqual(flt(ytr.csp), 2959.6)
        self.assertEqual(ytr.gate_g1_status, "Passed Gate G1")

        yap = frappe.get_doc({
            "doctype": "Yarn Approval",
            "posting_date": today(),
            "yarn_lot": ylot.name,
            "yarn_test_report": ytr.name,
            "approval_status": "Released",
        })
        yap.insert(ignore_permissions=True)
        yap.submit()

        ylot.reload()
        self.assertEqual(ylot.qc_status, "Released")

        # --- Step 11: Gate G1 Cleared Yarn Issue to Machine ---
        cleared_issue = frappe.get_doc({
            "doctype": "Yarn Issue to Machine",
            "posting_date": today(),
            "machine": "KNIT-01",
            "department": "Knitting",
            "source_warehouse": "Stores - BVK",
            "items": [
                {
                    "yarn_lot": ylot.name,
                    "yarn_item": "TEST-30S-CH",
                    "cones": 500,
                    "net_weight_kg": 1000.0,
                }
            ],
        })
        cleared_issue.insert(ignore_permissions=True)
        cleared_issue.submit()
        self.assertEqual(cleared_issue.docstatus, 1)
        self.assertEqual(flt(cleared_issue.total_weight_kg), 1000.0)
        self.assertEqual(cleared_issue.total_cones_issued, 500)

    # =========================================================================
    # ARCHITECTURAL DISCIPLINE: ZERO-CORE TOUCH INTEGRITY
    # =========================================================================

    def test_11_gravitas_zero_core_integrity(self):
        """Discipline Test: Verify zero core files in apps/frappe or apps/erpnext were modified."""
        for core_app in ["frappe", "erpnext"]:
            app_dir = f"/home/pavithran/frappe-bench/apps/{core_app}"
            res = subprocess.run(["git", "status", "--porcelain"], cwd=app_dir, capture_output=True, text=True)
            self.assertEqual(res.stdout.strip(), "", f"Core app {core_app} has modified files! Zero-core discipline violated.")
