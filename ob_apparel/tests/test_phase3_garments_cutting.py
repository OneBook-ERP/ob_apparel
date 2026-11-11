# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import subprocess
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate, flt

class TestPhase3GarmentsCutting(FrappeTestCase):
	def setUp(self):
		frappe.db.savepoint("test_phase3_start")

	def tearDown(self):
		frappe.db.rollback(save_point="test_phase3_start")

	def test_01_unit_tech_pack_bom_gross_consumption(self):
		"""Unit Test: Tech Pack BOM Line gross consumption formula with wastage %."""
		rnd = frappe.generate_hash(length=4).upper()
		scale = self._get_or_create_size_scale()
		style = self._get_or_create_style(f"STY-UT-{rnd}", scale.name)

		tp = frappe.get_doc({
			"doctype": "Tech Pack",
			"naming_series": "TP-.YYYY.-.#####",
			"style": style.name,
			"revision_no": "Rev 1.0",
			"bom_lines": [
				{
					"item_type": "Fabric",
					"item_code": "FAB-SJ-160-30S",
					"description": "Shell Fabric",
					"consumption": 1.25,
					"uom": "Mtr",
					"wastage_pct": 4.0
				},
				{
					"item_type": "Button",
					"item_code": "BTN-SHELL-18L",
					"description": "Placket Buttons",
					"consumption": 3.0,
					"uom": "Pcs",
					"wastage_pct": 0.0
				}
			]
		})
		tp.validate()
		# 1.25 * (1 + 0.04) = 1.30
		self.assertAlmostEqual(flt(tp.bom_lines[0].gross_consumption), 1.30, places=2)
		self.assertEqual(flt(tp.bom_lines[1].gross_consumption), 3.0)

	def test_02_unit_sample_approval_measurement_deviations_and_g3(self):
		"""Unit Test: Sample Approval measurement audit and Gate G3 evaluation."""
		rnd = frappe.generate_hash(length=4).upper()
		scale = self._get_or_create_size_scale()
		style = self._get_or_create_style(f"STY-UT-{rnd}", scale.name)

		sreq = frappe.get_doc({
			"doctype": "Sample Request",
			"naming_series": "SREQ-.YYYY.-.#####",
			"style": style.name,
			"sample_type": "Pre-Production (PP) Sample",
			"size": "M",
			"target_date": nowdate(),
			"status": "In Development"
		}).insert(ignore_permissions=True)

		# Case A: Out-of-tolerance deviation blocks Gate G3 approval
		bad_appr = frappe.get_doc({
			"doctype": "Sample Approval",
			"naming_series": "SAPR-.YYYY.-.#####",
			"sample_request": sreq.name,
			"style": style.name,
			"sample_type": "Pre-Production (PP) Sample",
			"evaluation_date": nowdate(),
			"evaluator": "Buyer QA Tech",
			"fit_decision": "Approved",
			"measurement_audits": [
				{
					"pom_code": "POM-CHEST",
					"point_of_measure": "Chest Width",
					"target_cm": 52.0,
					"actual_cm": 53.5,  # Deviation 1.5cm > 0.5cm tolerance!
					"tolerance_cm": 0.5
				}
			]
		})
		self.assertRaises(frappe.ValidationError, bad_appr.validate)

		# Case B: In-tolerance passes Gate G3
		good_appr = frappe.get_doc({
			"doctype": "Sample Approval",
			"naming_series": "SAPR-.YYYY.-.#####",
			"sample_request": sreq.name,
			"style": style.name,
			"sample_type": "Pre-Production (PP) Sample",
			"evaluation_date": nowdate(),
			"evaluator": "Buyer QA Tech",
			"fit_decision": "Approved",
			"measurement_audits": [
				{
					"pom_code": "POM-CHEST",
					"point_of_measure": "Chest Width",
					"target_cm": 52.0,
					"actual_cm": 52.2,  # Deviation 0.2cm <= 0.5cm tolerance!
					"tolerance_cm": 0.5
				}
			]
		})
		good_appr.validate()
		self.assertEqual(good_appr.gate_g3_status, "Gate G3 Approved")
		self.assertEqual(good_appr.measurement_audits[0].result, "Pass")

	def test_03_unit_operation_breakdown_smv_and_target(self):
		"""Unit Test: Operation Breakdown CM cost and target per hour calculation."""
		rnd = frappe.generate_hash(length=4).upper()
		scale = self._get_or_create_size_scale()
		style = self._get_or_create_style(f"STY-UT-{rnd}", scale.name)

		obd = frappe.get_doc({
			"doctype": "Operation Breakdown",
			"naming_series": "OBD-.YYYY.-.#####",
			"style": style.name,
			"total_smv": 15.0,
			"cost_per_minute": 0.12
		})
		obd.validate()
		# CM = 15.0 * 0.12 = 1.80, Target = 60 / 15 = 4.0
		self.assertAlmostEqual(flt(obd.total_cm_cost), 1.80, places=2)
		self.assertEqual(flt(obd.target_pieces_per_hour), 4.0)

	def test_04_unit_pre_costing_fob_price_calculation(self):
		"""Unit Test: Pre Costing Sheet fabric/trim rollups and FOB price calculation."""
		rnd = frappe.generate_hash(length=4).upper()
		scale = self._get_or_create_size_scale()
		style = self._get_or_create_style(f"STY-UT-{rnd}", scale.name)

		costing = frappe.get_doc({
			"doctype": "Pre Costing Sheet",
			"naming_series": "COST-.YYYY.-.#####",
			"style": style.name,
			"order_quantity": 5000,
			"total_cm_cost": 1.80,
			"other_costs": 0.20,
			"margin_pct": 20.0,
			"fabrics": [
				{
					"fabric_item": "FAB-SJ-160-30S",
					"consumption_meters": 1.20,
					"rate_per_meter": 2.50,
					"wastage_pct": 5.0  # 1.2 * 2.5 * 1.05 = 3.15
				}
			],
			"trims": [
				{
					"item_type": "Button",
					"trim_name": "Buttons (3 pcs)",
					"consumption": 3.0,
					"rate": 0.05  # 0.15
				},
				{
					"item_type": "Polybag",
					"trim_name": "Self-seal Polybag",
					"consumption": 1.0,
					"rate": 0.10  # 0.10
				}
			]
		})
		costing.validate()
		# Fabric = 3.15, Trims = 0.25, CM = 1.80, Other = 0.20 -> Subtotal = 5.40
		# FOB Price = 5.40 / (1 - 0.20) = 5.40 / 0.8 = 6.75
		self.assertAlmostEqual(flt(costing.total_fabric_cost), 3.15, places=2)
		self.assertAlmostEqual(flt(costing.total_trim_cost), 0.25, places=2)
		self.assertAlmostEqual(flt(costing.fob_price), 6.75, places=2)

	def test_05_unit_fabric_relaxation_log_duration_validation(self):
		"""Unit Test: Fabric Relaxation Log verifies >= 24h conditioning window."""
		# Roll in Available status
		r_code = f"UT-ROL-RLX-{frappe.generate_hash(length=4)}"
		roll = frappe.get_doc({
			"doctype": "Fabric Roll",
			"roll_barcode": r_code,
			"fabric_item": "FAB-SJ-160-30S",
			"net_weight_kg": 25.0,
			"length_meters": 75.0,
			"status": "Available",
			"qc_grade": "Grade A"
		}).insert(ignore_permissions=True)

		# Insufficient relaxation (< 24h)
		log_bad = frappe.get_doc({
			"doctype": "Fabric Relaxation Log",
			"naming_series": "RELAX-.YYYY.-.#####",
			"fabric_roll": roll.name,
			"unroll_date": "2026-11-10",
			"unroll_time": "08:00:00",
			"relax_end_date": "2026-11-10",
			"relax_end_time": "18:00:00",  # Only 10 hours!
			"required_relaxation_hours": 24.0
		})
		log_bad.validate()
		self.assertEqual(log_bad.relaxation_status, "Incomplete - Rejected")
		self.assertEqual(flt(log_bad.total_relaxation_hours), 10.0)

		# Sufficient relaxation (>= 24h)
		log_good = frappe.get_doc({
			"doctype": "Fabric Relaxation Log",
			"naming_series": "RELAX-.YYYY.-.#####",
			"fabric_roll": roll.name,
			"unroll_date": "2026-11-10",
			"unroll_time": "08:00:00",
			"relax_end_date": "2026-11-11",
			"relax_end_time": "09:00:00",  # 25 hours
			"required_relaxation_hours": 24.0
		})
		log_good.validate()
		self.assertEqual(log_good.relaxation_status, "Completed - Sufficient")
		self.assertEqual(flt(log_good.total_relaxation_hours), 25.0)

	def test_06_unit_cutting_room_wastage_mass_balance(self):
		"""Unit Test: Cutting Room Wastage Entry enforces conservation of mass."""
		rnd = frappe.generate_hash(length=4).upper()
		scale = self._get_or_create_size_scale()
		style = self._get_or_create_style(f"STY-UT-{rnd}", scale.name)

		# Input = 100 kg, Cut parts = 85 kg, End loss = 5 kg, Side cutting = 8 kg, Remnants = 2 kg
		# Total accounted = 100 kg (100% mass balanced)
		wst_good = frappe.get_doc({
			"doctype": "Cutting Room Wastage Entry",
			"naming_series": "CWST-.YYYY.-.#####",
			"total_input_fabric_kg": 100.0,
			"cut_parts_weight_kg": 85.0,
			"end_loss_kg": 5.0,
			"side_cutting_kg": 8.0,
			"remnants_kg": 2.0
		})
		wst_good.validate()
		self.assertEqual(wst_good.mass_balance_status, "Balanced")
		self.assertEqual(flt(wst_good.total_wastage_kg), 15.0)
		self.assertEqual(flt(wst_good.wastage_percentage), 15.0)

		# Discrepancy > 1.5% throws ValidationError
		wst_bad = frappe.get_doc({
			"doctype": "Cutting Room Wastage Entry",
			"naming_series": "CWST-.YYYY.-.#####",
			"total_input_fabric_kg": 100.0,
			"cut_parts_weight_kg": 80.0,
			"end_loss_kg": 5.0,
			"side_cutting_kg": 5.0,
			"remnants_kg": 2.0  # Sum = 92 kg != 100 kg (Variance: 8kg > 1.5kg)
		})
		self.assertRaises(frappe.ValidationError, wst_bad.validate)

	def test_07_integration_gate_g3_blocks_cut_order_without_pp_approval(self):
		"""Integration Test: Gate G3 blocks Cut Order if PP sample approval is missing or rejected."""
		rnd = frappe.generate_hash(length=4).upper()
		scale = self._get_or_create_size_scale()
		style = self._get_or_create_style(f"STY-UT-{rnd}", scale.name)

		marker = frappe.get_doc({
			"doctype": "Marker Planning",
			"marker_code": f"MKR-UT-{rnd}",
			"style": style.name,
			"marker_width_cm": 180.0,
			"marker_length_meters": 5.0,
			"total_garments_in_marker": 4,
			"cad_efficiency_pct": 84.5
		}).insert(ignore_permissions=True)

		lay = frappe.get_doc({
			"doctype": "Lay Plan",
			"naming_series": "LAY-.YYYY.-.#####",
			"marker": marker.name,
			"style": style.name,
			"total_plies": 25,
			"rolls": [
				{
					"fabric_roll": "ROL-9551-01",
					"start_weight_kg": 22.4,
					"end_weight_kg": 2.4,
					"plies_spread": 25
				}
			]
		}).insert(ignore_permissions=True)

		# Case A: No PP sample approval provided
		co_bad = frappe.get_doc({
			"doctype": "Cut Order",
			"naming_series": "CO-.YYYY.-.#####",
			"style": style.name,
			"lay_plan": lay.name,
			"order_quantity": 100
		})
		self.assertRaises(frappe.ValidationError, co_bad.validate)

	def test_08_e2e_style_to_costing_to_cut_bundles_lifecycle(self):
		"""E2E Test: Full apparel lifecycle from Style Master to Cut Bundle generation."""
		rnd = frappe.generate_hash(length=4).upper()
		scale = self._get_or_create_size_scale()
		style = self._get_or_create_style(f"STY-FULL-{rnd}", scale.name)

		# 1. Tech Pack
		tp = frappe.get_doc({
			"doctype": "Tech Pack",
			"naming_series": "TP-.YYYY.-.#####",
			"style": style.name,
			"revision_no": "Rev 1.0",
			"bom_lines": [
				{"item_type": "Fabric", "item_code": "FAB-SJ-160-30S", "consumption": 1.25, "uom": "Mtr", "wastage_pct": 3.0}
			]
		})
		tp.insert(ignore_permissions=True)
		tp.submit()
		self.assertEqual(tp.status, "Approved")

		# 2. PP Sample Request & Approval (Gate G3)
		sreq = frappe.get_doc({
			"doctype": "Sample Request",
			"naming_series": "SREQ-.YYYY.-.#####",
			"style": style.name,
			"sample_type": "Pre-Production (PP) Sample",
			"size": "M",
			"target_date": nowdate(),
			"status": "In Development"
		}).insert(ignore_permissions=True)

		sapr = frappe.get_doc({
			"doctype": "Sample Approval",
			"naming_series": "SAPR-.YYYY.-.#####",
			"sample_request": sreq.name,
			"style": style.name,
			"sample_type": "Pre-Production (PP) Sample",
			"evaluation_date": nowdate(),
			"evaluator": "Lead QA Inspector",
			"fit_decision": "Approved",
			"measurement_audits": [
				{"pom_code": "POM-CHEST", "point_of_measure": "Chest", "target_cm": 52.0, "actual_cm": 52.1, "tolerance_cm": 0.5}
			]
		})
		sapr.insert(ignore_permissions=True)
		sapr.submit()
		self.assertEqual(sapr.gate_g3_status, "Gate G3 Approved")

		# 3. Pre-Costing Sheet
		costing = frappe.get_doc({
			"doctype": "Pre Costing Sheet",
			"naming_series": "COST-.YYYY.-.#####",
			"style": style.name,
			"order_quantity": 1000,
			"total_cm_cost": 1.80,
			"margin_pct": 15.0,
			"fabrics": [
				{"fabric_item": "FAB-SJ-160-30S", "consumption_meters": 1.25, "rate_per_meter": 2.50, "wastage_pct": 3.0}
			],
			"trims": [
				{"item_type": "Polybag", "trim_name": "Polybag", "consumption": 1.0, "rate": 0.08}
			]
		})
		costing.insert(ignore_permissions=True)
		costing.submit()
		self.assertEqual(costing.status, "Approved")
		self.assertGreater(flt(costing.fob_price), 5.0)

		# 4. Fabric Roll Relaxation Log (25h pass)
		r_code = f"ROL-CUT-{rnd}"
		roll = frappe.get_doc({
			"doctype": "Fabric Roll",
			"roll_barcode": r_code,
			"fabric_item": "FAB-SJ-160-30S",
			"net_weight_kg": 22.4,
			"length_meters": 65.5,
			"status": "Available",
			"qc_grade": "Grade A"
		}).insert(ignore_permissions=True)

		rlx = frappe.get_doc({
			"doctype": "Fabric Relaxation Log",
			"naming_series": "RELAX-.YYYY.-.#####",
			"fabric_roll": roll.name,
			"unroll_date": "2026-11-10",
			"unroll_time": "08:00:00",
			"relax_end_date": "2026-11-11",
			"relax_end_time": "09:00:00",
			"required_relaxation_hours": 24.0
		})
		rlx.insert(ignore_permissions=True)
		rlx.submit()
		self.assertEqual(rlx.relaxation_status, "Completed - Sufficient")

		# 5. Marker Planning & Lay Plan
		mkr = frappe.get_doc({
			"doctype": "Marker Planning",
			"marker_code": f"MKR-FULL-{rnd}",
			"style": style.name,
			"marker_width_cm": 180.0,
			"marker_length_meters": 4.5,
			"total_garments_in_marker": 4,
			"cad_efficiency_pct": 85.2
		}).insert(ignore_permissions=True)

		lay = frappe.get_doc({
			"doctype": "Lay Plan",
			"naming_series": "LAY-.YYYY.-.#####",
			"marker": mkr.name,
			"style": style.name,
			"total_plies": 25,
			"rolls": [
				{"fabric_roll": roll.name, "start_weight_kg": 22.4, "end_weight_kg": 2.4, "plies_spread": 25}
			]
		})
		lay.insert(ignore_permissions=True)
		lay.submit()

		# 6. Cut Order (Gate G5 pass)
		co = frappe.get_doc({
			"doctype": "Cut Order",
			"naming_series": "CO-.YYYY.-.#####",
			"style": style.name,
			"lay_plan": lay.name,
			"sample_approval_pp": sapr.name,
			"order_quantity": 100
		})
		co.insert(ignore_permissions=True)
		self.assertEqual(co.gate_g3_status, "Gate G3 Cleared")
		self.assertEqual(co.gate_g5_status, "Gate G5 Cleared for Cutting")
		self.assertEqual(co.cut_quantity, 100)  # 25 plies * 4 garments
		co.submit()

		# 7. Generate Cut Bundles
		bundle = frappe.get_doc({
			"doctype": "Cut Bundle",
			"bundle_barcode": f"BDL-{rnd}-01",
			"cut_order": co.name,
			"style": style.name,
			"size": "M",
			"bundle_sequence": 1,
			"ply_start": 1,
			"ply_end": 25,
			"quantity": 25,
			"components": [
				{"component_name": "Front Panel", "part_barcode": f"PRT-F-{rnd}"},
				{"component_name": "Back Panel", "part_barcode": f"PRT-B-{rnd}"},
				{"component_name": "Left Sleeve", "part_barcode": f"PRT-LS-{rnd}"},
				{"component_name": "Right Sleeve", "part_barcode": f"PRT-RS-{rnd}"}
			]
		}).insert(ignore_permissions=True)
		bundle.submit()
		self.assertEqual(bundle.status, "Cut")

	def test_09_gravitas_zero_core_integrity(self):
		"""Gravitas Rule: Ensure zero modifications in apps/frappe and apps/erpnext."""
		for core_app in ["frappe", "erpnext"]:
			res = subprocess.run(
				["git", "status", "--porcelain"],
				cwd=f"/home/pavithran/frappe-bench/apps/{core_app}",
				stdout=subprocess.PIPE,
				stderr=subprocess.PIPE,
				text=True
			)
			self.assertEqual(
				res.stdout.strip(), "",
				f"Zero Core Violation! Dirty repository detected in {core_app}: {res.stdout}"
			)

	def _get_or_create_size_scale(self):
		code = "SCALE-ALPHA-S-XL"
		if not frappe.db.exists("Size Scale", code):
			frappe.get_doc({
				"doctype": "Size Scale",
				"scale_code": code,
				"scale_name": "Standard Adult Alpha",
				"scale_type": "Alpha",
				"sizes": "S\nM\nL\nXL"
			}).insert(ignore_permissions=True)
		return frappe.get_doc("Size Scale", code)

	def _get_or_create_style(self, code, scale_name):
		if not frappe.db.exists("Style Master", code):
			frappe.get_doc({
				"doctype": "Style Master",
				"style_code": code,
				"style_name": f"Classic Crew Tee {code}",
				"buyer": "Global Apparel Brands Inc",
				"season": "Spring/Summer",
				"division": "Menswear",
				"product_category": "T-Shirt",
				"size_scale": scale_name,
				"primary_fabric_type": "FT-KNIT-SJ",
				"target_smv": 15.0
			}).insert(ignore_permissions=True)
		return frappe.get_doc("Style Master", code)

