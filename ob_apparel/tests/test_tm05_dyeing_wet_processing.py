# Copyright (c) 2026, OneBook and Contributors
# See license.txt

import subprocess
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, today, now_datetime, add_to_date
from ob_apparel.dyeing_and_wet_processing.report.dyeing_batch_cost_and_shade_variance.dyeing_batch_cost_and_shade_variance import execute as execute_dyeing_report

class TestTM05DyeingWetProcessing(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.setup_test_prerequisites()

	def setup_test_prerequisites(self):
		# Ensure a test Shade Master exists
		if not frappe.db.exists("Shade Master", "SHD-TEST-NAVY"):
			frappe.get_doc({
				"doctype": "Shade Master",
				"shade_code": "SHD-TEST-NAVY",
				"shade_name": "Test Classic Navy",
				"color_family": "Navy",
				"pantone_reference": "19-4010 TCX"
			}).insert(ignore_permissions=True)

		# Ensure test chemical items exist
		for item_code, item_name in [("CHEM-REACTIVE-BLUE", "Reactive Blue 19"), ("CHEM-SALT", "Glauber Salt Na2SO4")]:
			if not frappe.db.exists("Item", item_code):
				frappe.get_doc({
					"doctype": "Item",
					"item_code": item_code,
					"item_name": item_name,
					"item_group": "Raw Material",
					"stock_uom": "Kg"
				}).insert(ignore_permissions=True)

		# Ensure test Dyeing Recipe exists
		if not frappe.db.exists("Dyeing Recipe", "REC-NAVY-SJ-01"):
			rec = frappe.get_doc({
				"doctype": "Dyeing Recipe",
				"recipe_code": "REC-NAVY-SJ-01",
				"recipe_name": "Reactive Dyeing Navy 100% Cotton Single Jersey",
				"target_shade": "SHD-TEST-NAVY",
				"process_type": "Exhaust Dyeing",
				"liquor_ratio": "1:8",
				"target_ph": 5.5,
				"items": [
					{"item_code": "CHEM-REACTIVE-BLUE", "ingredient_category": "Dyestuff", "concentration_type": "% owf", "concentration_value": 1.5, "dosing_step": 1},
					{"item_code": "CHEM-SALT", "ingredient_category": "Salt", "concentration_type": "g/l", "concentration_value": 20.0, "dosing_step": 2}
				]
			})
			rec.insert(ignore_permissions=True)

		# Ensure an approved Lab Dip exists
		existing_dip = frappe.db.get_value("Lab Dip", {"approval_status": "Approved", "docstatus": 1}, "name")
		if not existing_dip:
			ldip = frappe.get_doc({
				"doctype": "Lab Dip",
				"shade_name": "SHD-TEST-NAVY",
				"fabric_type": "SJ",
				"recipe": "REC-NAVY-SJ-01",
				"target_l": 20.0,
				"target_a": 2.0,
				"target_b": -15.0,
				"measured_l": 20.2,
				"measured_a": 2.1,
				"measured_b": -14.8,
				"approval_status": "Approved"
			})
			ldip.insert(ignore_permissions=True)
			ldip.submit()
			self.lab_dip_name = ldip.name
		else:
			self.lab_dip_name = existing_dip

	# =========================================================================
	# TIER 1: UNIT TESTS (Formulas, Boundaries, Delta E Math, Recipe Calculations)
	# =========================================================================

	def test_01_unit_delta_e_color_difference_math(self):
		"""Unit Test: Verify Euclidean Delta E calculation from spectrophotometer readings."""
		dip = frappe.get_doc({
			"doctype": "Lab Dip",
			"shade_name": "SHD-TEST-NAVY",
			"fabric_type": "SJ",
			"target_l": 50.0,
			"target_a": 10.0,
			"target_b": -5.0,
			"measured_l": 50.4, # dL = 0.4
			"measured_a": 10.3, # da = 0.3
			"measured_b": -5.2, # db = -0.2
			"approval_status": "Draft"
		})
		dip.validate()
		# dE = sqrt(0.16 + 0.09 + 0.04) = sqrt(0.29) = 0.5385
		self.assertAlmostEqual(dip.delta_e, 0.539, places=2)
		self.assertEqual(dip.gate_g2_status, "Approved for Bulk (dE <= 0.8)")

	def test_02_unit_liquor_volume_and_chemical_dispense_calculation(self):
		"""Unit Test: Verify liquor volume (kg * LR) and chemical mass calculations for % owf and g/l."""
		lot = frappe.get_doc({
			"doctype": "Dye Lot",
			"recipe": "REC-NAVY-SJ-01",
			"lab_dip": self.lab_dip_name,
			"total_fabric_weight_kg": 500.0,
			"liquor_ratio_numeric": 8.0
		})
		lot.validate()
		# Liquor = 500 * 8 = 4000 Litres
		self.assertEqual(lot.total_liquor_litres, 4000.0)
		# Dyestuff 1.5% owf = (1.5 / 100) * 500 = 7.5000 kg
		self.assertEqual(lot.total_dyestuff_kg, 7.5000)
		# Salt 20.0 g/l = (20 * 4000) / 1000 = 80.0000 kg
		self.assertEqual(lot.total_auxiliaries_kg, 80.0000)

	def test_03_unit_dyeing_recipe_liquor_ratio_boundaries(self):
		"""Unit Test: Parse liquor ratio string '1:10' into numeric 10.0 and reject zero items."""
		rec = frappe.get_doc({
			"doctype": "Dyeing Recipe",
			"recipe_code": "REC-LR-PARSE-TEST",
			"recipe_name": "LR Parse Test",
			"target_shade": "SHD-TEST-NAVY",
			"liquor_ratio": "1:10",
			"items": [
				{"item_code": "CHEM-SALT", "ingredient_category": "Salt", "concentration_type": "g/l", "concentration_value": 15.0}
			]
		})
		rec.validate()
		self.assertEqual(rec.liquor_ratio_numeric, 10.0)

		# Reject empty items
		rec_empty = frappe.get_doc({
			"doctype": "Dyeing Recipe",
			"recipe_code": "REC-EMPTY-TEST",
			"recipe_name": "Empty Test",
			"target_shade": "SHD-TEST-NAVY",
			"liquor_ratio": "1:8",
			"items": []
		})
		with self.assertRaises(frappe.ValidationError):
			rec_empty.validate()

	def test_04_unit_gate_g2_lab_dip_delta_e_block(self):
		"""Unit Test: Gate G2 blocks approval if delta_e > 0.8."""
		dip_fail = frappe.get_doc({
			"doctype": "Lab Dip",
			"shade_name": "SHD-TEST-NAVY",
			"fabric_type": "SJ",
			"target_l": 50.0,
			"target_a": 0.0,
			"target_b": 0.0,
			"measured_l": 51.5, # dL = 1.5 -> dE >= 1.5
			"measured_a": 0.0,
			"measured_b": 0.0,
			"approval_status": "Approved"
		})
		with self.assertRaises(frappe.ValidationError):
			dip_fail.validate()

	def test_05_unit_re_dyeing_cost_variance_computation(self):
		"""Unit Test: Submitting Re-Dyeing Approval updates linked Dye Lot to Off-Shade."""
		# Create a dye lot
		lot = frappe.get_doc({
			"doctype": "Dye Lot",
			"recipe": "REC-NAVY-SJ-01",
			"lab_dip": self.lab_dip_name,
			"total_fabric_weight_kg": 200.0,
			"status": "In Process"
		})
		lot.insert(ignore_permissions=True)
		lot.submit()

		rdye = frappe.get_doc({
			"doctype": "Re-Dyeing Approval",
			"dye_lot": lot.name,
			"reason_for_re_dye": "Shade Too Light (Topping Required)",
			"correction_strategy": "Topping",
			"new_recipe": "REC-NAVY-SJ-01",
			"additional_chemical_cost": 4500.0,
			"additional_cycle_time_min": 90,
			"approval_status": "Approved"
		})
		rdye.insert(ignore_permissions=True)
		rdye.submit()

		lot.reload()
		self.assertEqual(lot.status, "Off-Shade")

	# =========================================================================
	# TIER 2: INTEGRATION TESTS (Gate G2 Block on Dye Lot, Process Run, Shade Band)
	# =========================================================================

	def test_06_integration_dye_lot_roll_linkage_and_state(self):
		"""Integration Test: Gate G2 prevents Dye Lot creation if linked Lab Dip is unapproved or dE > 0.8."""
		# Create an unapproved lab dip
		ldip_unapp = frappe.get_doc({
			"doctype": "Lab Dip",
			"shade_name": "SHD-TEST-NAVY",
			"fabric_type": "SJ",
			"target_l": 40.0,
			"target_a": 0.0,
			"target_b": 0.0,
			"measured_l": 40.2,
			"measured_a": 0.0,
			"measured_b": 0.0,
			"approval_status": "Draft"
		})
		ldip_unapp.insert(ignore_permissions=True)

		lot_blocked = frappe.get_doc({
			"doctype": "Dye Lot",
			"recipe": "REC-NAVY-SJ-01",
			"lab_dip": ldip_unapp.name,
			"total_fabric_weight_kg": 300.0
		})
		with self.assertRaises(frappe.ValidationError):
			lot_blocked.validate()

	def test_07_integration_dyeing_process_run_execution(self):
		"""Integration Test: Submitting Dyeing Process Run updates Dye Lot status to Completed."""
		lot = frappe.get_doc({
			"doctype": "Dye Lot",
			"recipe": "REC-NAVY-SJ-01",
			"lab_dip": self.lab_dip_name,
			"total_fabric_weight_kg": 400.0,
			"status": "In Process"
		})
		lot.insert(ignore_permissions=True)
		lot.submit()

		t_start = now_datetime()
		t_end = add_to_date(t_start, minutes=180)

		run = frappe.get_doc({
			"doctype": "Dyeing Process Run",
			"dye_lot": lot.name,
			"start_time": t_start,
			"end_time": t_end,
			"max_temperature_c": 98.0,
			"neutralization_ph": 6.0,
			"steam_consumed_kg": 400.0,
			"water_consumed_litres": 3200.0,
			"run_status": "Completed"
		})
		run.insert(ignore_permissions=True)
		run.submit()

		lot.reload()
		self.assertEqual(lot.status, "Completed")
		self.assertEqual(run.actual_cycle_time_min, 180)

	def test_08_integration_shade_band_approval_workflow(self):
		"""Integration Test: Shade band center-to-selvedge dE evaluates status correctly."""
		lot = frappe.get_doc({
			"doctype": "Dye Lot",
			"recipe": "REC-NAVY-SJ-01",
			"lab_dip": self.lab_dip_name,
			"total_fabric_weight_kg": 350.0,
			"status": "In Process"
		})
		lot.insert(ignore_permissions=True)
		lot.submit()

		# Case 1: Excellent match (Approved)
		sb_pass = frappe.get_doc({
			"doctype": "Shade Band Approval",
			"dye_lot": lot.name,
			"evaluation_date": today(),
			"light_source": "D65 (Daylight)",
			"center_selvedge_delta_e": 0.45,
			"roll_to_roll_delta_e": 0.55,
			"visual_assessment": "Exact Match"
		})
		sb_pass.validate()
		self.assertEqual(sb_pass.status, "Approved")

		# Case 2: Extreme C-S variation (Rejected)
		sb_fail = frappe.get_doc({
			"doctype": "Shade Band Approval",
			"dye_lot": lot.name,
			"evaluation_date": today(),
			"light_source": "D65 (Daylight)",
			"center_selvedge_delta_e": 1.45,
			"roll_to_roll_delta_e": 1.50,
			"visual_assessment": "Unacceptable Off-Shade"
		})
		sb_fail.validate()
		self.assertEqual(sb_fail.status, "Rejected")

	def test_09_integration_dyeing_batch_cost_report(self):
		"""Integration Test: Verify Dyeing Batch Cost & Shade Variance report runs correctly."""
		columns, data, _, chart, summary = execute_dyeing_report({"status": "Completed"})
		self.assertTrue(any(col["fieldname"] == "total_dyestuff_kg" for col in columns))
		self.assertIsInstance(data, list)
		self.assertIsInstance(summary, list)

	# =========================================================================
	# TIER 3: END-TO-END (E2E) & ZERO-CORE ARCHITECTURAL INTEGRITY
	# =========================================================================

	def test_10_e2e_lab_dip_to_recipe_to_dye_lot_to_finishing(self):
		"""E2E Test: Lab Dip (Gate G2 Pass) -> Recipe -> Dye Lot -> Process Run -> Finishing Parameter."""
		# Step 1: Develop and approve Lab Dip
		ldip = frappe.get_doc({
			"doctype": "Lab Dip",
			"shade_name": "SHD-TEST-NAVY",
			"fabric_type": "SJ",
			"target_l": 22.0,
			"target_a": 1.5,
			"target_b": -12.0,
			"measured_l": 22.3,
			"measured_a": 1.7,
			"measured_b": -11.8,
			"approval_status": "Approved"
		})
		ldip.insert(ignore_permissions=True)
		ldip.submit()
		self.assertEqual(ldip.gate_g2_status, "Approved for Bulk (dE <= 0.8)")

		# Step 2: Schedule bulk Dye Lot
		lot = frappe.get_doc({
			"doctype": "Dye Lot",
			"recipe": "REC-NAVY-SJ-01",
			"lab_dip": ldip.name,
			"total_fabric_weight_kg": 600.0,
			"status": "Scheduled"
		})
		lot.insert(ignore_permissions=True)
		lot.submit()

		# Step 3: Execute Dyeing Process Run
		t_start = now_datetime()
		t_end = add_to_date(t_start, minutes=210)
		run = frappe.get_doc({
			"doctype": "Dyeing Process Run",
			"dye_lot": lot.name,
			"start_time": t_start,
			"end_time": t_end,
			"max_temperature_c": 98.0,
			"neutralization_ph": 5.8,
			"steam_consumed_kg": 550.0,
			"water_consumed_litres": 4800.0,
			"run_status": "Completed"
		})
		run.insert(ignore_permissions=True)
		run.submit()

		lot.reload()
		self.assertEqual(lot.status, "Completed")

		# Step 4: Finishing on Stenter
		fpar = frappe.get_doc({
			"doctype": "Finishing Process Parameter",
			"dye_lot": lot.name,
			"machine_type": "Stenter",
			"process_date": today(),
			"machine_speed_mpm": 28.0,
			"padder_pressure_bar": 3.8,
			"overfeed_pct": 18.0,
			"chamber_1_temp_c": 140.0,
			"chamber_2_temp_c": 160.0,
			"chamber_3_temp_c": 170.0,
			"chamber_4_temp_c": 165.0,
			"target_finished_gsm": 180.0,
			"target_finished_width_inches": 62.0
		})
		fpar.insert(ignore_permissions=True)
		fpar.submit()

		self.assertEqual(fpar.docstatus, 1)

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
