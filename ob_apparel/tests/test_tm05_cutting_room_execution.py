# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import unittest
import subprocess
from datetime import datetime
import frappe
from frappe.utils import today, add_days, flt
from ob_apparel.utils.conversions import (
	calculate_fabric_relaxation_hours,
	evaluate_relaxation_readiness,
	calculate_lay_plan_remnants,
	calculate_cut_order_pieces,
	calculate_cut_bundle_quantity,
	calculate_cutting_wastage
)


class TestTM05CuttingRoomExecution(unittest.TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.rnd = frappe.generate_hash(length=6).upper()

		# Setup Customer
		cust = frappe.get_doc({
			"doctype": "Customer",
			"customer_name": f"Cut Customer {self.rnd}",
			"customer_group": "Commercial",
			"territory": "All Territories"
		}).insert(ignore_permissions=True)
		self.customer = cust.name

		# Setup Fabric Type
		self.fabric_type_code = f"FT-CUT-{self.rnd}"
		if not frappe.db.exists("Fabric Type", self.fabric_type_code):
			ft = frappe.get_doc({
				"doctype": "Fabric Type",
				"fabric_type_code": self.fabric_type_code,
				"fabric_type_name": self.fabric_type_code,
				"fabric_category": "Knitted",
				"default_gsm": 180.0
			}).insert()
			self.fabric_type = ft.name
		else:
			self.fabric_type = self.fabric_type_code

		# Setup Fabric Item
		self.fabric_item_code = f"FAB-CUT-{self.rnd}"
		if not frappe.db.exists("Item", self.fabric_item_code):
			item = frappe.get_doc({
				"doctype": "Item",
				"item_code": self.fabric_item_code,
				"item_name": "Single Jersey 100% Cotton",
				"item_group": "Raw Material",
				"gst_hsn_code": "600622",
				"stock_uom": "Kg"
			}).insert(ignore_permissions=True)
			self.fabric_item = item.name
		else:
			self.fabric_item = self.fabric_item_code

		# Setup Size Scale & Style Master
		scale = frappe.get_doc({
			"doctype": "Size Scale",
			"scale_code": f"SCALE-CUT-{self.rnd}",
			"scale_name": "Standard Scale",
			"scale_type": "Alpha",
			"main_size": "M",
			"size_scale_items": [
				{"size_name": "S", "is_main_size": 0},
				{"size_name": "M", "is_main_size": 1},
				{"size_name": "L", "is_main_size": 0}
			]
		}).insert()

		self.style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": f"STY-CUT-{self.rnd}",
			"style_name": "Cutting Crew Neck",
			"customer": self.customer,
			"size_scale": scale.name
		}).insert()

		# Setup Approved PP Sample for Gate G3
		self.sample = frappe.get_doc({
			"doctype": "Sample Approval",
			"sample_code": f"SMP-CUT-{self.rnd}",
			"sample_name": "PP Sample Clearance",
			"style": self.style.name,
			"sample_type": "Pre-Production (PP) Sample",
			"evaluation_date": today(),
			"evaluator": "Lead QC",
			"buyer_decision": "Passed"
		}).insert()

	def _create_fabric_roll(self, suffix, net_wt=100.0, length_m=300.0, relax_status="Ready"):
		barcode = f"ROLL-CR-{self.rnd}-{suffix}"
		if frappe.db.exists("Fabric Roll", barcode):
			frappe.delete_doc("Fabric Roll", barcode, force=1)

		roll = frappe.get_doc({
			"doctype": "Fabric Roll",
			"roll_barcode": barcode,
			"fabric_item": self.fabric_item,
			"fabric_type": self.fabric_type,
			"length_meters": length_m,
			"net_weight_kg": net_wt,
			"gross_weight_kg": net_wt + 2.0,
			"gsm": 180.0,
			"width_inches": 60.0,
			"status": "Available",
			"qc_grade": "Grade A",
			"relaxation_status": relax_status
		}).insert()
		return roll

	def test_01_fabric_relaxation_log_auto_calculates_rest_hours(self):
		"""Excel Rows 231-232: Automatically calculate total rest hours between unroll time and end time."""
		roll = self._create_fabric_roll("REL1", 100.0, 300.0, relax_status="Not Ready")

		log = frappe.get_doc({
			"doctype": "Fabric Relaxation Log",
			"fabric_roll": roll.name,
			"unroll_date": "2026-11-10",
			"unroll_time": "08:00:00",
			"relax_end_date": "2026-11-11",
			"relax_end_time": "14:00:00",
			"required_relaxation_hours": 24.0
		}).insert()

		# From 2026-11-10 08:00 to 2026-11-11 14:00 is exactly 30.0 hours
		self.assertEqual(log.total_relaxation_hours, 30.0)

	def test_02_fabric_relaxation_log_status_ready_vs_not_ready(self):
		"""Excel Row 233: Status is Ready if rest hours >= 24, else mark Not Ready."""
		roll1 = self._create_fabric_roll("RDY", 100.0, 300.0, relax_status="Not Ready")
		ready_log = frappe.get_doc({
			"doctype": "Fabric Relaxation Log",
			"fabric_roll": roll1.name,
			"unroll_date": "2026-11-10",
			"unroll_time": "08:00:00",
			"relax_end_date": "2026-11-11",
			"relax_end_time": "08:30:00", # 24.5 hours
			"required_relaxation_hours": 24.0
		}).insert()
		ready_log.submit()

		self.assertEqual(ready_log.status, "Ready")
		roll1.reload()
		self.assertEqual(roll1.relaxation_status, "Ready")

		# Insufficient relaxation (< 24 hours) is marked Not Ready
		roll2 = self._create_fabric_roll("NTRDY", 100.0, 300.0, relax_status="Not Ready")
		not_ready_log = frappe.get_doc({
			"doctype": "Fabric Relaxation Log",
			"fabric_roll": roll2.name,
			"unroll_date": "2026-11-10",
			"unroll_time": "08:00:00",
			"relax_end_date": "2026-11-10",
			"relax_end_time": "18:00:00", # 10.0 hours
			"required_relaxation_hours": 24.0
		}).insert()

		self.assertEqual(not_ready_log.status, "Not Ready")

	def test_03_marker_planning_validation_and_code_capitalization(self):
		"""Excel Rows 234-236: Validate marker length > 0, pieces > 0, and auto-capitalize code."""
		# Auto-capitalize on save
		marker = frappe.get_doc({
			"doctype": "Marker Planning",
			"marker_code": f"mrk-{self.rnd}",
			"marker_name": "Standard Marker S-M-L",
			"style": self.style.name,
			"marker_length_meters": 6.5,
			"garments_per_layer": 4,
			"cad_efficiency_pct": 86.5
		}).insert()

		self.assertEqual(marker.marker_code, f"MRK-{self.rnd}".upper())
		self.assertEqual(marker.garments_per_layer, 4)

		# Invalid marker length <= 0 raises ValidationError
		invalid_len = frappe.get_doc({
			"doctype": "Marker Planning",
			"marker_code": f"MRK-BAD-{self.rnd}",
			"style": self.style.name,
			"marker_length_meters": 0.0,
			"garments_per_layer": 4
		})
		with self.assertRaises(frappe.ValidationError):
			invalid_len.insert()

	def test_04_lay_plan_remnants_calculation(self):
		"""Excel Rows 237-238: Compute used meters and remaining remnant meters per roll."""
		roll = self._create_fabric_roll("REM", 100.0, 300.0, relax_status="Ready")

		marker = frappe.get_doc({
			"doctype": "Marker Planning",
			"marker_code": f"MRK-LP-{self.rnd}",
			"style": self.style.name,
			"marker_length_meters": 5.0,
			"garments_per_layer": 3,
			"cad_efficiency_pct": 85.0
		}).insert()

		# 50 plies * 5.0m marker length = 250m used out of 300m roll -> 50m remnant
		lay = frappe.get_doc({
			"doctype": "Lay Plan",
			"style": self.style.name,
			"marker": marker.name,
			"total_plies": 50,
			"rolls": [{
				"fabric_roll": roll.name,
				"start_weight_kg": 100.0,
				"end_weight_kg": 16.67,
				"plies_spread": 50,
				"roll_meters": 300.0
			}]
		}).insert()

		item = lay.rolls[0]
		self.assertEqual(item.used_meters, 250.0)
		self.assertEqual(item.remnant_meters, 50.0)

	def test_05_lay_plan_blocks_rolls_not_ready_for_relaxation(self):
		"""Excel Row 239: Strictly block rolls in lay plan if relaxation status is Not Ready."""
		unrelaxed_roll = self._create_fabric_roll("BLOCKED", 100.0, 300.0, relax_status="Not Ready")

		marker = frappe.get_doc({
			"doctype": "Marker Planning",
			"marker_code": f"MRK-CHK-{self.rnd}",
			"style": self.style.name,
			"marker_length_meters": 5.0,
			"garments_per_layer": 3
		}).insert()

		lay = frappe.get_doc({
			"doctype": "Lay Plan",
			"style": self.style.name,
			"marker": marker.name,
			"total_plies": 50,
			"rolls": [{
				"fabric_roll": unrelaxed_roll.name,
				"start_weight_kg": 100.0,
				"end_weight_kg": 20.0,
				"plies_spread": 50
			}]
		})
		with self.assertRaises(frappe.ValidationError):
			lay.insert()

	def test_06_lay_plan_submit_deducts_used_meters_from_roll(self):
		"""Excel Row 240: Deduct used meters from Fabric Roll stock on submit."""
		roll = self._create_fabric_roll("DED", 100.0, 300.0, relax_status="Ready")

		marker = frappe.get_doc({
			"doctype": "Marker Planning",
			"marker_code": f"MRK-DED-{self.rnd}",
			"style": self.style.name,
			"marker_length_meters": 5.0,
			"garments_per_layer": 3
		}).insert()

		lay = frappe.get_doc({
			"doctype": "Lay Plan",
			"style": self.style.name,
			"marker": marker.name,
			"total_plies": 40,
			"rolls": [{
				"fabric_roll": roll.name,
				"start_weight_kg": 100.0,
				"end_weight_kg": 33.33,
				"plies_spread": 40,
				"roll_meters": 300.0
			}]
		}).insert()

		lay.submit()

		roll.reload()
		# 300m initial - (40 plies * 5.0m = 200m used) = 100m left
		self.assertEqual(roll.length_meters, 100.0)

	def test_07_cut_order_gate_g3_pp_sample_approval_enforcement(self):
		"""Excel Row 241 & Gate G3: Cut order requires approved PP Sample reference."""
		roll = self._create_fabric_roll("G3", 100.0, 300.0, relax_status="Ready")
		marker = frappe.get_doc({
			"doctype": "Marker Planning",
			"marker_code": f"MRK-G3-{self.rnd}",
			"style": self.style.name,
			"marker_length_meters": 5.0,
			"garments_per_layer": 2
		}).insert()
		lay = frappe.get_doc({
			"doctype": "Lay Plan",
			"style": self.style.name,
			"marker": marker.name,
			"total_plies": 50,
			"rolls": [{
				"fabric_roll": roll.name,
				"start_weight_kg": 100.0,
				"end_weight_kg": 20.0,
				"plies_spread": 50
			}]
		}).insert()
		lay.submit()

		# Cut order without sample approval is blocked
		no_sample = frappe.get_doc({
			"doctype": "Cut Order",
			"style": self.style.name,
			"lay_plan": lay.name,
			"order_quantity": 100
		})
		with self.assertRaises(frappe.ValidationError):
			no_sample.insert()

	def test_08_cut_order_auto_calculates_cut_quantity_from_plies_and_marker(self):
		"""Excel Row 242: Auto-calculate cut quantity from total plies * garments per layer."""
		roll = self._create_fabric_roll("CQ", 100.0, 300.0, relax_status="Ready")
		marker = frappe.get_doc({
			"doctype": "Marker Planning",
			"marker_code": f"MRK-CQ-{self.rnd}",
			"style": self.style.name,
			"marker_length_meters": 6.0,
			"garments_per_layer": 4
		}).insert()
		lay = frappe.get_doc({
			"doctype": "Lay Plan",
			"style": self.style.name,
			"marker": marker.name,
			"total_plies": 50,
			"rolls": [{
				"fabric_roll": roll.name,
				"start_weight_kg": 100.0,
				"end_weight_kg": 20.0,
				"plies_spread": 50
			}]
		}).insert()
		lay.submit()

		order = frappe.get_doc({
			"doctype": "Cut Order",
			"style": self.style.name,
			"lay_plan": lay.name,
			"sample_approval_pp": self.sample.name,
			"order_quantity": 200
		}).insert()

		# 50 plies * 4 garments per layer = 200 cut pieces
		self.assertEqual(order.cut_quantity, 200)

		order.submit()
		self.assertEqual(order.status, "Completed")

	def test_09_cut_bundle_auto_calculates_quantity_from_ply_numbers(self):
		"""Excel Row 245: Auto-calculate bundle pieces from start and end piece numbers."""
		# Pieces 1 to 50 = 50 pieces
		b1 = frappe.get_doc({
			"doctype": "Cut Bundle",
			"style": self.style.name,
			"size": "M",
			"ply_start": 1,
			"ply_end": 50
		}).insert()
		self.assertEqual(b1.quantity, 50)

		# Pieces 51 to 100 = 50 pieces
		b2 = frappe.get_doc({
			"doctype": "Cut Bundle",
			"style": self.style.name,
			"size": "L",
			"ply_start": 51,
			"ply_end": 100
		}).insert()
		self.assertEqual(b2.quantity, 50)

	def test_10_cutting_wastage_entry_calculates_wastage_and_percentage(self):
		"""Excel Rows 247-248: Automatically calculate total wastage weight and wastage %."""
		# Total input = 100kg. Good cut parts = 88kg. End-bits = 7kg, Side cut = 5kg -> Total waste = 12kg (12%)
		waste_entry = frappe.get_doc({
			"doctype": "Cutting Room Wastage Entry",
			"total_input_fabric_kg": 100.0,
			"cut_parts_weight_kg": 88.0,
			"end_loss_kg": 7.0,
			"side_cutting_kg": 5.0
		}).insert()

		self.assertEqual(waste_entry.total_wastage_kg, 12.0)
		self.assertEqual(waste_entry.wastage_percentage, 12.0)
		self.assertEqual(waste_entry.mass_balance_status, "Balanced")

	def test_11_cutting_wastage_entry_blocks_unbalanced_mass(self):
		"""Excel Row 249: Block saving if good weight + waste weight does not equal input weight."""
		# Input = 100kg. Good = 80kg, Waste = 10kg. Total accounted = 90kg != 100kg (10kg missing > 1.5% tolerance)
		bad_entry = frappe.get_doc({
			"doctype": "Cutting Room Wastage Entry",
			"total_input_fabric_kg": 100.0,
			"cut_parts_weight_kg": 80.0,
			"end_loss_kg": 5.0,
			"side_cutting_kg": 5.0
		})
		with self.assertRaises(frappe.ValidationError):
			bad_entry.insert()

	def test_12_gravitas_zero_core_integrity(self):
		"""Gravitas Rule: Ensure zero modifications to ERPNext and Frappe core."""
		for core_app in ("frappe", "erpnext"):
			res = subprocess.run(
				["git", "status", "--porcelain"],
				cwd=f"/home/pavithran/frappe-bench/apps/{core_app}",
				capture_output=True,
				text=True,
				check=True
			)
			self.assertEqual(
				res.stdout.strip(),
				"",
				f"Gravitas Violation: Untracked or modified files found in {core_app} core!"
			)
