# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import subprocess
import frappe
from frappe.tests.utils import FrappeTestCase
from ob_apparel.utils.conversions import (
	validate_sewing_production_balance,
	calculate_sewing_wip_pending,
	calculate_production_progress_balance,
	evaluate_sewing_quality_gate
)
from ob_apparel.sewing_floor.doctype.sewing_quality_inspection.sewing_quality_inspection import check_gate_sewing_quality_release


class TestSewingFloorExecution(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.rnd = frappe.generate_hash(length=6).upper()

		# Setup Customer
		cust = frappe.get_doc({
			"doctype": "Customer",
			"customer_name": f"Sewing Customer {self.rnd}",
			"customer_group": "Commercial",
			"territory": "All Territories"
		}).insert(ignore_permissions=True)
		self.customer = cust.name

		# Setup Size Scale
		scale = frappe.get_doc({
			"doctype": "Size Scale",
			"scale_code": f"SCALE-SEW-{self.rnd}",
			"scale_name": "Standard Scale",
			"scale_type": "Alpha",
			"main_size": "M",
			"size_scale_items": [
				{"size_name": "S", "is_main_size": 0},
				{"size_name": "M", "is_main_size": 1},
				{"size_name": "L", "is_main_size": 0}
			]
		}).insert(ignore_permissions=True)
		self.size_scale = scale.name

		# Ensure a test Style Master exists
		self.style_code = f"STY-SEW-{self.rnd}"
		if not frappe.db.exists("Style Master", self.style_code):
			self.style = frappe.get_doc({
				"doctype": "Style Master",
				"style_code": self.style_code,
				"style_name": f"Polo Shirt {self.rnd}",
				"customer": self.customer,
				"size_scale": self.size_scale,
				"buyer_brand": "Gravitas Apparel",
				"garment_category": "Polo"
			}).insert(ignore_permissions=True)
		else:
			self.style = frappe.get_doc("Style Master", self.style_code)

		# Ensure an Active Sewing Line exists
		self.line_code = f"LINE-{self.rnd}"
		self.sewing_line = frappe.get_doc({
			"doctype": "Sewing Line",
			"line_code": self.line_code,
			"line_name": f"Sewing Line {self.rnd}",
			"factory_unit": "Unit-1",
			"supervisor": "David Miller",
			"daily_capacity": 1200,
			"status": "Active"
		}).insert(ignore_permissions=True)

		# Ensure a test Cut Bundle exists
		self.bundle_code = f"BND-SEW-{self.rnd}"
		self.bundle = frappe.get_doc({
			"doctype": "Cut Bundle",
			"bundle_barcode": self.bundle_code,
			"style": self.style.name,
			"color": "Navy Blue",
			"size": "L",
			"garment_component": "Front",
			"ply_start": 1,
			"ply_end": 100,
			"quantity": 100,
			"status": "Created"
		}).insert(ignore_permissions=True)

	def test_01_sewing_line_creation_and_code_uniqueness(self):
		"""Excel Rows 160-162: Create sewing lines, enforce uppercase code and uniqueness."""
		line = frappe.get_doc({
			"doctype": "Sewing Line",
			"line_code": f"ln-uniq-{self.rnd}",
			"line_name": "Test Unique Line",
			"factory_unit": "Unit-2",
			"daily_capacity": 800,
			"status": "Active"
		}).insert()

		self.assertEqual(line.line_code, f"LN-UNIQ-{self.rnd}".upper())
		self.assertEqual(line.is_active, 1)

		# Duplicate line code raises ValidationError / DuplicateEntryError
		duplicate_line = frappe.get_doc({
			"doctype": "Sewing Line",
			"line_code": f"LN-UNIQ-{self.rnd}",
			"line_name": "Duplicate Line",
			"daily_capacity": 800
		})
		with self.assertRaises(frappe.DuplicateEntryError):
			duplicate_line.insert()

	def test_02_sewing_line_active_status_enforcement(self):
		"""Excel Row 160: Ensure only active lines can be picked in production documents."""
		inactive_line = frappe.get_doc({
			"doctype": "Sewing Line",
			"line_code": f"LN-INACT-{self.rnd}",
			"line_name": "Inactive Line",
			"daily_capacity": 500,
			"status": "Inactive"
		}).insert()

		issue = frappe.get_doc({
			"doctype": "Sewing Floor Issue",
			"sewing_line": inactive_line.name,
			"cut_bundle": self.bundle.name
		})
		with self.assertRaises(frappe.ValidationError):
			issue.insert()

	def test_03_cut_bundle_fields_and_traceability(self):
		"""Excel Rows 164-166: Cut bundle records component, roll, and starts in 'Created' status."""
		b = frappe.get_doc({
			"doctype": "Cut Bundle",
			"style": self.style.name,
			"color": "Heather Grey",
			"size": "M",
			"garment_component": "Sleeve",
			"ply_start": 1,
			"ply_end": 50
		}).insert()

		self.assertEqual(b.garment_component, "Sleeve")
		self.assertEqual(b.quantity, 50)
		self.assertEqual(b.status, "Created")

	def test_04_sewing_floor_issue_trims_checklist_and_status_update(self):
		"""Excel Rows 168-170: Verify trims checklist and update bundle status to 'In Sewing' on submit."""
		issue = frappe.get_doc({
			"doctype": "Sewing Floor Issue",
			"sewing_line": self.sewing_line.name,
			"cut_bundle": self.bundle.name,
			"trims_main_label": 1,
			"trims_size_label": 1,
			"trims_care_label": 1,
			"trims_thread": 1,
			"issued_by": "Feeder John",
			"received_by": "Lead Sarah"
		}).insert()

		self.assertEqual(issue.matched_trims_cleared, 1)
		issue.submit()

		self.assertEqual(issue.status, "Issued")
		self.bundle.reload()
		self.assertEqual(self.bundle.status, "In Sewing")

	def test_05_sewing_production_entry_mass_balance_enforcement(self):
		"""Excel Row 174: Enforce exact mathematical balance (Input == Good + Rejected + Rework)."""
		# Valid balance: Input 100 == Good 92 + Rejected 3 + Rework 5
		valid_entry = frappe.get_doc({
			"doctype": "Sewing Production Entry",
			"sewing_line": self.sewing_line.name,
			"cut_bundle": self.bundle.name,
			"operation": "Attach Collar",
			"input_quantity": 100,
			"good_quantity": 92,
			"rejected_quantity": 3,
			"rework_quantity": 5
		}).insert()

		self.assertEqual(valid_entry.completion_rate_pct, 92.0)
		self.assertEqual(valid_entry.rejection_rate_pct, 3.0)
		self.assertEqual(valid_entry.rework_rate_pct, 5.0)

		# Invalid balance: Input 100 != Good 80 + Rejected 5 + Rework 5 (sum = 90, discrepancy 10)
		bad_entry = frappe.get_doc({
			"doctype": "Sewing Production Entry",
			"sewing_line": self.sewing_line.name,
			"cut_bundle": self.bundle.name,
			"operation": "Attach Collar",
			"input_quantity": 100,
			"good_quantity": 80,
			"rejected_quantity": 5,
			"rework_quantity": 5
		})
		with self.assertRaises(frappe.ValidationError):
			bad_entry.insert()

	def test_06_sewing_production_entry_completion_metrics(self):
		"""Excel Rows 172-174: Auto-calculate completion, rejection, and rework percentage rates."""
		res = validate_sewing_production_balance(
			input_qty=200,
			good_qty=180,
			rejected_qty=10,
			rework_qty=10
		)
		self.assertEqual(res["completion_rate_pct"], 90.0)
		self.assertEqual(res["rejection_rate_pct"], 5.0)
		self.assertEqual(res["rework_rate_pct"], 5.0)

	def test_07_sewing_production_entry_submit_updates_bundle_status(self):
		"""Excel Row 175: Submit production entry to update completed status."""
		entry = frappe.get_doc({
			"doctype": "Sewing Production Entry",
			"sewing_line": self.sewing_line.name,
			"cut_bundle": self.bundle.name,
			"operation": "Final Assembly",
			"input_quantity": 100,
			"good_quantity": 100,
			"rejected_quantity": 0,
			"rework_quantity": 0
		}).insert()

		entry.submit()
		self.assertEqual(entry.status, "Completed")
		self.bundle.reload()
		self.assertEqual(self.bundle.status, "Sewn")

	def test_08_sewing_quality_inspection_validation_and_defect_type(self):
		"""Excel Rows 180-182: Quality inspection validates defect type and result logic."""
		# If defects exist, defect type must be specified
		with self.assertRaises(frappe.ValidationError):
			evaluate_sewing_quality_gate(inspected_qty=100, defect_qty=5, defect_type="None", proposed_result="Hold")

		# Pass cannot be assigned when defective pieces exist
		with self.assertRaises(frappe.ValidationError):
			evaluate_sewing_quality_gate(inspected_qty=100, defect_qty=5, defect_type="Skip Stitch", proposed_result="Pass")

		# Clean inspection passes
		res_pass = evaluate_sewing_quality_gate(inspected_qty=100, defect_qty=0, proposed_result="Pass")
		self.assertEqual(res_pass["packing_gate_cleared"], 1)

		# Defective inspection on Hold locks packing gate
		res_hold = evaluate_sewing_quality_gate(inspected_qty=100, defect_qty=4, defect_type="Broken Stitch", proposed_result="Hold")
		self.assertEqual(res_hold["packing_gate_cleared"], 0)

	def test_09_sewing_quality_inspection_commercial_packing_gate(self):
		"""Excel Row 183: Commercial Packing Gate strictly blocks Hold or Reject garments."""
		# Submitting inspection with Hold
		qc_hold = frappe.get_doc({
			"doctype": "Sewing Quality Inspection",
			"sewing_line": self.sewing_line.name,
			"cut_bundle": self.bundle.name,
			"inspected_quantity": 100,
			"defect_quantity": 6,
			"defect_type": "Tension Irregularity",
			"inspection_result": "Hold"
		}).insert()
		qc_hold.submit()

		self.assertEqual(qc_hold.packing_gate_cleared, 0)
		self.bundle.reload()
		self.assertEqual(self.bundle.status, "QC Hold")

		# Handover to packing is blocked
		with self.assertRaises(frappe.ValidationError):
			check_gate_sewing_quality_release(self.bundle.name)

	def test_10_sewing_wip_report_math(self):
		"""Excel Row 178: Verify pending quantity math = input quantity - completed quantity."""
		pending = calculate_sewing_wip_pending(input_qty=150, completed_qty=110)
		self.assertEqual(pending, 40)

		zero_pending = calculate_sewing_wip_pending(input_qty=100, completed_qty=100)
		self.assertEqual(zero_pending, 0)

	def test_11_production_progress_report_math(self):
		"""Excel Row 186: Verify balance quantity calculation = order quantity - packed quantity."""
		balance = calculate_production_progress_balance(order_qty=1000, packed_qty=850)
		self.assertEqual(balance, 150)

		full_balance = calculate_production_progress_balance(order_qty=500, packed_qty=0)
		self.assertEqual(full_balance, 500)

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
