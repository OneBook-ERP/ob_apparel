# Copyright (c) 2026, OneBook and Contributors
# See license.txt

import subprocess
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, today
from ob_apparel.fabric_inspection.gate_g4 import check_gate_g4_cutting_release
from ob_apparel.fabric_inspection.report.fabric_inspection_4_point_summary.fabric_inspection_4_point_summary import execute as execute_summary_report

class TestTM04FabricInspection(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.setup_test_prerequisites()

	def setup_test_prerequisites(self):
		# Ensure default rule exists
		if not frappe.db.exists("Fabric Inspection Rule", "ASTM-4POINT-STANDARD"):
			r = frappe.get_doc({
				"doctype": "Fabric Inspection Rule",
				"rule_name": "ASTM-4POINT-STANDARD",
				"grade_a_max_points": 28.0,
				"grade_b_max_points": 40.0,
				"is_default": 1
			})
			r.insert(ignore_permissions=True)

		# Ensure standard defects exist
		if not frappe.db.exists("Fabric Defect Master", "HOLE"):
			frappe.get_doc({
				"doctype": "Fabric Defect Master",
				"defect_code": "HOLE",
				"defect_name": "Hole / Tear",
				"defect_category": "Weaving / Knitting Defect",
				"default_penalty_points": 4
			}).insert(ignore_permissions=True)

		if not frappe.db.exists("Fabric Defect Master", "SLUB"):
			frappe.get_doc({
				"doctype": "Fabric Defect Master",
				"defect_code": "SLUB",
				"defect_name": "Slub / Thick Yarn",
				"defect_category": "Yarn Defect",
				"default_penalty_points": 2
			}).insert(ignore_permissions=True)

		# Ensure test fabric item and roll exist
		if not frappe.db.exists("Fabric Item", "TEST_FAB_INSP_01"):
			frappe.get_doc({
				"doctype": "Fabric Item",
				"item_code": "TEST_FAB_INSP_01",
				"fabric_name": "Test Fabric for Inspection",
				"fabric_type": "SJ",
				"fabric_construction": "SJ-160-COT",
				"shade": "SHD-001",
				"nominal_gsm": 180.0,
				"cuttable_width_cm": 150.0
			}).insert(ignore_permissions=True)

		if not frappe.db.exists("Fabric Roll", "TEST_ROLL_INSP_01"):
			frappe.get_doc({
				"doctype": "Fabric Roll",
				"roll_barcode": "TEST_ROLL_INSP_01",
				"fabric_item": "TEST_FAB_INSP_01",
				"gross_weight_kg": 30.0,
				"tare_weight_kg": 0.5,
				"net_weight_kg": 29.5,
				"length_meters": 100.0,
				"status": "Quarantine",
				"qc_grade": "Quarantine"
			}).insert(ignore_permissions=True)

	# =========================================================================
	# TIER 1: UNIT TESTS (Formulas, Boundaries, ASTM 4-Point Math)
	# =========================================================================

	def test_01_unit_astm_4point_math_calculation(self):
		"""Unit Test: Verify ASTM D5430 formula (Points * 3600 / (Length yds * Width in))."""
		insp = frappe.get_doc({
			"doctype": "Fabric Inspection",
			"fabric_roll": "TEST_ROLL_INSP_01",
			"inspection_rule": "ASTM-4POINT-STANDARD",
			"inspected_length_m": 100.0,
			"fabric_width_inches": 60.0,
			"defect_lines": [
				{"defect": "SLUB", "position_meters": 15.0, "defect_size": "3 to 6 inches", "penalty_points": 2},
				{"defect": "SLUB", "position_meters": 35.0, "defect_size": "3 to 6 inches", "penalty_points": 2},
				{"defect": "HOLE", "position_meters": 75.0, "defect_size": "Hole over 1 inch", "penalty_points": 4}
			]
		})
		insp.validate()
		# Total points = 2 + 2 + 4 = 8
		self.assertEqual(insp.total_defect_points, 8)
		# Length yds = 100 * 1.09361 = 109.361
		# Points / 100 sq yds = (8 * 3600) / (109.361 * 60) = 28800 / 6561.66 = 4.39
		self.assertAlmostEqual(flt(insp.points_per_100_sq_yds), 4.39, places=1)
		self.assertEqual(insp.calculated_grade, "Grade A")
		self.assertEqual(insp.overall_status, "Passed")

	def test_02_unit_penalty_points_discrete_range(self):
		"""Unit Test: Enforce penalty points strictly in [1, 2, 3, 4]."""
		insp = frappe.get_doc({
			"doctype": "Fabric Inspection",
			"fabric_roll": "TEST_ROLL_INSP_01",
			"inspection_rule": "ASTM-4POINT-STANDARD",
			"inspected_length_m": 100.0,
			"fabric_width_inches": 60.0,
			"defect_lines": [
				{"defect": "HOLE", "position_meters": 10.0, "defect_size": "Over 9 inches", "penalty_points": 5}
			]
		})
		with self.assertRaises(frappe.ValidationError):
			insp.validate()

	def test_03_unit_inspection_rule_threshold_validation(self):
		"""Unit Test: Inverted threshold logic (Grade A >= Grade B) must be rejected."""
		rule = frappe.get_doc({
			"doctype": "Fabric Inspection Rule",
			"rule_name": "TEST_INVALID_RULE",
			"grade_a_max_points": 45.0,
			"grade_b_max_points": 30.0
		})
		with self.assertRaises(frappe.ValidationError):
			rule.validate()

	def test_04_unit_continuous_defect_alert_trigger(self):
		"""Unit Test: Defect persisting >= 3.0m triggers Continuous Defect Alert."""
		# Clean prior alerts
		frappe.db.delete("Continuous Defect Alert", {"fabric_roll": "TEST_ROLL_INSP_01"})

		insp = frappe.get_doc({
			"doctype": "Fabric Inspection",
			"fabric_roll": "TEST_ROLL_INSP_01",
			"inspection_rule": "ASTM-4POINT-STANDARD",
			"inspected_length_m": 100.0,
			"fabric_width_inches": 60.0,
			"defect_lines": [
				{"defect": "SLUB", "position_meters": 20.0, "defect_size": "3 to 6 inches", "penalty_points": 2},
				{"defect": "SLUB", "position_meters": 24.5, "defect_size": "3 to 6 inches", "penalty_points": 2} # span 4.5m
			]
		})
		insp.insert(ignore_permissions=True)
		alerts = frappe.get_all("Continuous Defect Alert", filters={"fabric_roll": "TEST_ROLL_INSP_01"})
		self.assertGreaterEqual(len(alerts), 1)

	def test_05_unit_lab_test_shrinkage_spirality_evaluation(self):
		"""Unit Test: Excessive shrinkage (>6%) marks overall result as Failed."""
		lab_fail = frappe.get_doc({
			"doctype": "Fabric Lab Test Report",
			"fabric_roll": "TEST_ROLL_INSP_01",
			"test_date": today(),
			"length_shrinkage_pct": -8.5, # Exceeds 6%
			"width_shrinkage_pct": -2.0,
			"spirality_pct": 3.0,
			"mrsl_compliant": 1
		})
		lab_fail.validate()
		self.assertEqual(lab_fail.overall_result, "Failed")
		self.assertEqual(lab_fail.gate_g4_released, 0)

		lab_pass = frappe.get_doc({
			"doctype": "Fabric Lab Test Report",
			"fabric_roll": "TEST_ROLL_INSP_01",
			"test_date": today(),
			"length_shrinkage_pct": -3.5,
			"width_shrinkage_pct": -2.5,
			"spirality_pct": 2.0,
			"mrsl_compliant": 1
		})
		lab_pass.validate()
		self.assertEqual(lab_pass.overall_result, "Passed")
		self.assertEqual(lab_pass.gate_g4_released, 1)

	# =========================================================================
	# TIER 2: INTEGRATION TESTS (DocStatus, Roll State, Gate G4 Block)
	# =========================================================================

	def test_06_integration_fabric_inspection_updates_fabric_roll(self):
		"""Integration Test: Submitting Fabric Inspection updates Fabric Roll grade & status."""
		# Reset roll
		roll = frappe.get_doc("Fabric Roll", "TEST_ROLL_INSP_01")
		roll.qc_grade = "Quarantine"
		roll.status = "Quarantine"
		roll.save(ignore_permissions=True)

		insp = frappe.get_doc({
			"doctype": "Fabric Inspection",
			"fabric_roll": "TEST_ROLL_INSP_01",
			"inspection_rule": "ASTM-4POINT-STANDARD",
			"inspected_length_m": 100.0,
			"fabric_width_inches": 60.0,
			"defect_lines": [
				{"defect": "SLUB", "position_meters": 10.0, "defect_size": "Up to 3 inches", "penalty_points": 1}
			]
		})
		insp.insert(ignore_permissions=True)
		insp.submit()

		roll.reload()
		self.assertEqual(roll.qc_grade, "Grade A")
		self.assertEqual(roll.status, "Available")

	def test_07_integration_gate_g4_blocks_cutting_for_grade_c(self):
		"""Integration Test: Gate G4 prevents Grade C or Rejected roll from cutting release."""
		# Create a Grade C roll
		if not frappe.db.exists("Fabric Roll", "TEST_ROLL_GRADE_C"):
			frappe.get_doc({
				"doctype": "Fabric Roll",
				"roll_barcode": "TEST_ROLL_GRADE_C",
				"fabric_item": "TEST_FAB_INSP_01",
				"net_weight_kg": 25.0,
				"length_meters": 100.0,
				"status": "Quarantine",
				"qc_grade": "Grade C / Seconds"
			}).insert(ignore_permissions=True)

		with self.assertRaises(frappe.ValidationError):
			check_gate_g4_cutting_release("TEST_ROLL_GRADE_C")

	def test_08_integration_gate_g4_blocks_cutting_for_failed_lab_test(self):
		"""Integration Test: Gate G4 blocks cutting release if lab test failed."""
		# Create a roll with Available status but failed lab test
		roll_id = "TEST_ROLL_FAILED_LAB"
		if not frappe.db.exists("Fabric Roll", roll_id):
			frappe.get_doc({
				"doctype": "Fabric Roll",
				"roll_barcode": roll_id,
				"fabric_item": "TEST_FAB_INSP_01",
				"net_weight_kg": 25.0,
				"length_meters": 100.0,
				"status": "Available",
				"qc_grade": "Grade A"
			}).insert(ignore_permissions=True)

		lab = frappe.get_doc({
			"doctype": "Fabric Lab Test Report",
			"fabric_roll": roll_id,
			"test_date": today(),
			"length_shrinkage_pct": -9.0, # Failed
			"mrsl_compliant": 0 # Chemical fail
		})
		lab.insert(ignore_permissions=True)
		lab.submit()

		with self.assertRaises(frappe.ValidationError):
			check_gate_g4_cutting_release(roll_id)

	def test_09_integration_inspection_summary_report(self):
		"""Integration Test: Verify 4-Point Summary script report runs and returns data."""
		columns, data, _, chart, summary = execute_summary_report({"calculated_grade": "Grade A"})
		self.assertTrue(any(col["fieldname"] == "points_per_100_sq_yds" for col in columns))
		self.assertIsInstance(data, list)
		self.assertIsInstance(summary, list)

	# =========================================================================
	# TIER 3: END-TO-END (E2E) & ZERO-CORE ARCHITECTURAL INTEGRITY
	# =========================================================================

	def test_10_e2e_fabric_roll_inward_to_inspection_to_release(self):
		"""E2E Test: Greige inward -> 4-point inspection -> Lab test pass -> Gate G4 release."""
		e2e_roll = "TEST_ROLL_E2E_PASS_01"
		if frappe.db.exists("Fabric Roll", e2e_roll):
			frappe.db.delete("Fabric Roll", e2e_roll)

		# Step 1: Greige Roll inward in Quarantine
		roll = frappe.get_doc({
			"doctype": "Fabric Roll",
			"roll_barcode": e2e_roll,
			"fabric_item": "TEST_FAB_INSP_01",
			"gross_weight_kg": 35.0,
			"tare_weight_kg": 0.5,
			"net_weight_kg": 34.5,
			"length_meters": 120.0,
			"status": "Quarantine",
			"qc_grade": "Quarantine"
		})
		roll.insert(ignore_permissions=True)

		# Step 2: 4-Point Inspection Pass (Grade A)
		insp = frappe.get_doc({
			"doctype": "Fabric Inspection",
			"fabric_roll": e2e_roll,
			"inspection_rule": "ASTM-4POINT-STANDARD",
			"inspected_length_m": 120.0,
			"fabric_width_inches": 60.0,
			"defect_lines": [
				{"defect": "SLUB", "position_meters": 15.0, "defect_size": "Up to 3 inches", "penalty_points": 1},
				{"defect": "SLUB", "position_meters": 60.0, "defect_size": "Up to 3 inches", "penalty_points": 1}
			]
		})
		insp.insert(ignore_permissions=True)
		insp.submit()

		# Step 3: Physical & Chemical Lab Test Pass
		lab = frappe.get_doc({
			"doctype": "Fabric Lab Test Report",
			"fabric_roll": e2e_roll,
			"test_date": today(),
			"length_shrinkage_pct": -3.0,
			"width_shrinkage_pct": -2.0,
			"spirality_pct": 1.5,
			"mrsl_compliant": 1
		})
		lab.insert(ignore_permissions=True)
		lab.submit()

		# Step 4: Verify Gate G4 Cutting Clearance
		clearance = check_gate_g4_cutting_release(e2e_roll)
		self.assertTrue(clearance)

	def test_11_gravitas_zero_core_integrity(self):
		"""Zero-Core Integrity: Core Frappe and ERPNext repos must have ZERO modifications."""
		for core_app in ["frappe", "erpnext"]:
			repo_dir = f"/home/pavithran/frappe-bench/apps/{core_app}"
			res = subprocess.run(
				["git", "status", "--porcelain"],
				cwd=repo_dir,
				stdout=subprocess.PIPE,
				stderr=subprocess.PIPE,
				text=True
			)
			self.assertEqual(res.returncode, 0)
			self.assertEqual(res.stdout.strip(), "", f"Core app {core_app} has modified files!")
