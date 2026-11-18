# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import unittest
import subprocess
import frappe
from frappe.utils import today, add_days, flt
from ob_apparel.utils.conversions import (
	validate_job_work_panel_reconciliation,
	calculate_job_work_debit_amount
)


class TestTM07SubcontractingJobWork(unittest.TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.rnd = frappe.generate_hash(length=6).upper()

		# Setup Vendor / Supplier
		self.supplier_name = f"Apex Embroidery {self.rnd}"
		if not frappe.db.exists("Supplier", self.supplier_name):
			supp = frappe.get_doc({
				"doctype": "Supplier",
				"supplier_name": self.supplier_name,
				"supplier_group": "Services",
				"supplier_type": "Company"
			}).insert(ignore_permissions=True)
			self.supplier = supp.name
		else:
			self.supplier = self.supplier_name

		# Setup Style Master
		cust = frappe.get_doc({
			"doctype": "Customer",
			"customer_name": f"Subcon Customer {self.rnd}",
			"customer_group": "Commercial",
			"territory": "All Territories"
		}).insert(ignore_permissions=True)

		scale = frappe.get_doc({
			"doctype": "Size Scale",
			"scale_code": f"SCALE-SC-{self.rnd}",
			"scale_name": "Standard Scale",
			"scale_type": "Alpha",
			"main_size": "M",
			"size_scale_items": [{"size_name": "M", "is_main_size": 1}]
		}).insert()

		self.style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": f"STY-SC-{self.rnd}",
			"style_name": "Subcon Polo",
			"customer": cust.name,
			"size_scale": scale.name
		}).insert()

		# Setup Cut Order (stub for cut bundles)
		self.cut_order = frappe.get_doc({
			"doctype": "Cut Order",
			"cut_order_code": f"CO-SC-{self.rnd}",
			"style": self.style.name,
			"target_quantity": 1000,
			"order_quantity": 1000,
			"status": "Draft"
		})
		self.cut_order.flags.ignore_validate = True
		self.cut_order.flags.ignore_mandatory = True
		self.cut_order.insert(ignore_permissions=True)

	def _create_cut_bundle(self, barcode_suffix, status="Cut", qty=100):
		barcode = f"BNDL-{self.rnd}-{barcode_suffix}"
		if frappe.db.exists("Cut Bundle", barcode):
			frappe.delete_doc("Cut Bundle", barcode, force=1)

		bundle = frappe.get_doc({
			"doctype": "Cut Bundle",
			"bundle_barcode": barcode,
			"cut_order": self.cut_order.name,
			"style": self.style.name,
			"size": "M",
			"bundle_sequence": 1,
			"ply_start": 1,
			"ply_end": qty,
			"quantity": qty,
			"status": status,
			"current_department": "Cutting Room"
		}).insert()
		return bundle

	def test_01_job_work_challan_mandatory_vendor_and_process(self):
		"""Excel Row 296: Vendor and process type are mandatory."""
		b1 = self._create_cut_bundle("V1", status="Cut", qty=50)

		# Missing vendor raises ValidationError
		no_vendor = frappe.get_doc({
			"doctype": "Job Work Challan",
			"job_work_process": "Computer Embroidery",
			"dispatch_date": today(),
			"items": [{"bundle_barcode": b1.name, "panel_count": 50}]
		})
		with self.assertRaises(frappe.ValidationError):
			no_vendor.insert()

		# Missing process type raises ValidationError
		no_process = frappe.get_doc({
			"doctype": "Job Work Challan",
			"supplier": self.supplier,
			"job_work_process": "",
			"operation_type": "",
			"dispatch_date": today(),
			"items": [{"bundle_barcode": b1.name, "panel_count": 50}]
		})
		with self.assertRaises(frappe.ValidationError):
			no_process.insert()

	def test_02_job_work_challan_blocks_unavailable_cut_bundles(self):
		"""Excel Rows 296-297: Only cut bundles in 'Available' or 'Cut' status can be selected."""
		# Bundle already at subcontractor or in sewing
		bad_bundle = self._create_cut_bundle("UNAVAIL", status="In Sewing", qty=80)

		challan = frappe.get_doc({
			"doctype": "Job Work Challan",
			"supplier": self.supplier,
			"job_work_process": "Screen Printing",
			"dispatch_date": today(),
			"items": [{"bundle_barcode": bad_bundle.name, "panel_count": 80}]
		})
		with self.assertRaises(frappe.ValidationError):
			challan.insert()

	def test_03_job_work_challan_blocks_duplicate_bundles(self):
		"""Excel Row 297: Write Python code to validate bundle status and prevent duplicate bundle selection."""
		b_dup = self._create_cut_bundle("DUP", status="Cut", qty=60)

		dup_challan = frappe.get_doc({
			"doctype": "Job Work Challan",
			"supplier": self.supplier,
			"job_work_process": "Computer Embroidery",
			"dispatch_date": today(),
			"items": [
				{"bundle_barcode": b_dup.name, "panel_count": 60},
				{"bundle_barcode": b_dup.name, "panel_count": 60}  # Duplicate!
			]
		})
		with self.assertRaises(frappe.ValidationError):
			dup_challan.insert()

	def test_04_job_work_challan_totals_calculation(self):
		"""Excel Row 296: Calculate total bundles, total panels, and gross weight."""
		b1 = self._create_cut_bundle("T1", status="Cut", qty=100)
		b2 = self._create_cut_bundle("T2", status="Cut", qty=150)

		challan = frappe.get_doc({
			"doctype": "Job Work Challan",
			"supplier": self.supplier,
			"job_work_process": "Computer Embroidery",
			"dispatch_date": today(),
			"delivery_date": add_days(today(), 5),
			"piece_rate": 8.50,
			"items": [
				{"bundle_barcode": b1.name, "panel_count": 100, "gross_weight_kg": 20.0},
				{"bundle_barcode": b2.name, "panel_count": 150, "gross_weight_kg": 30.0}
			]
		}).insert()

		self.assertEqual(challan.total_bundles, 2)
		self.assertEqual(challan.total_panels, 250)
		self.assertEqual(flt(challan.total_weight_kg), 50.0)

	def test_05_job_work_challan_submit_updates_bundle_status(self):
		"""Excel Row 298: Write code to update Cut Bundle location and status to 'At Subcontractor' on submit."""
		b = self._create_cut_bundle("SUBM", status="Cut", qty=100)

		challan = frappe.get_doc({
			"doctype": "Job Work Challan",
			"supplier": self.supplier,
			"job_work_process": "Computer Embroidery",
			"dispatch_date": today(),
			"items": [{"bundle_barcode": b.name, "panel_count": 100}]
		}).insert()
		challan.submit()

		self.assertEqual(challan.status, "Dispatched")
		b.reload()
		self.assertEqual(b.status, "At Subcontractor")
		self.assertEqual(b.current_department, "Subcontractor")

	def test_06_job_work_receipt_reconciliation_math_validation(self):
		"""Excel Rows 299-300: Received panels plus damaged panels must equal total issued panels."""
		b = self._create_cut_bundle("RECON", status="Cut", qty=200)

		challan = frappe.get_doc({
			"doctype": "Job Work Challan",
			"supplier": self.supplier,
			"job_work_process": "Screen Printing",
			"dispatch_date": today(),
			"items": [{"bundle_barcode": b.name, "panel_count": 200}]
		}).insert()
		challan.submit()

		# Case 1: Mismatch: Issued 200, but Recv 180 + Rej 10 = 190 (10 missing) -> Throws!
		bad_receipt = frappe.get_doc({
			"doctype": "Job Work Receipt",
			"job_work_challan": challan.name,
			"received_panels": 180,
			"rejected_panels": 10
		})
		with self.assertRaises(frappe.ValidationError):
			bad_receipt.insert()

		# Case 2: Balanced: Issued 200 = Recv 195 + Rej 5 -> Succeeds
		good_receipt = frappe.get_doc({
			"doctype": "Job Work Receipt",
			"job_work_challan": challan.name,
			"received_panels": 195,
			"rejected_panels": 5,
			"panel_cost": 25.0
		}).insert()
		self.assertEqual(good_receipt.total_issued_panels, 200)
		self.assertEqual(good_receipt.received_panels, 195)
		self.assertEqual(good_receipt.rejected_panels, 5)

	def test_07_job_work_receipt_auto_calculates_debit_amount(self):
		"""Excel Row 300: Write Python code to auto-calculate debit amount."""
		b = self._create_cut_bundle("DEBIT", status="Cut", qty=100)

		challan = frappe.get_doc({
			"doctype": "Job Work Challan",
			"supplier": self.supplier,
			"job_work_process": "Computer Embroidery",
			"dispatch_date": today(),
			"items": [{"bundle_barcode": b.name, "panel_count": 100}]
		}).insert()
		challan.submit()

		# 8 damaged panels at $30.00/panel = $240.00 debit claim
		receipt = frappe.get_doc({
			"doctype": "Job Work Receipt",
			"job_work_challan": challan.name,
			"received_panels": 92,
			"rejected_panels": 8,
			"damage_reason": "Embroidery Needle Cut",
			"panel_cost": 30.0
		}).insert()

		self.assertEqual(flt(receipt.debit_amount), 240.0)

	def test_08_job_work_receipt_submit_updates_bundle_ready_for_sewing(self):
		"""Excel Row 301: Write code to update Cut Bundle status to 'Ready for Sewing' on submit."""
		b = self._create_cut_bundle("SEW", status="Cut", qty=120)

		challan = frappe.get_doc({
			"doctype": "Job Work Challan",
			"supplier": self.supplier,
			"job_work_process": "Computer Embroidery",
			"dispatch_date": today(),
			"items": [{"bundle_barcode": b.name, "panel_count": 120}]
		}).insert()
		challan.submit()

		receipt = frappe.get_doc({
			"doctype": "Job Work Receipt",
			"job_work_challan": challan.name,
			"received_panels": 120,
			"rejected_panels": 0
		}).insert()
		receipt.submit()

		self.assertEqual(receipt.status, "Received & Verified")
		b.reload()
		self.assertEqual(b.status, "Ready for Sewing")
		self.assertEqual(b.current_department, "Sewing Line")

	def test_09_job_work_receipt_auto_creates_damage_claim(self):
		"""Excel Rows 299-300: Submitting creates debit note / damage claim for rejected panels."""
		b = self._create_cut_bundle("CLAIM", status="Cut", qty=150)

		challan = frappe.get_doc({
			"doctype": "Job Work Challan",
			"supplier": self.supplier,
			"job_work_process": "Screen Printing",
			"dispatch_date": today(),
			"items": [{"bundle_barcode": b.name, "panel_count": 150}]
		}).insert()
		challan.submit()

		# 10 damaged panels
		receipt = frappe.get_doc({
			"doctype": "Job Work Receipt",
			"job_work_challan": challan.name,
			"received_panels": 140,
			"rejected_panels": 10,
			"damage_reason": "Print Misregistration",
			"panel_cost": 45.0
		}).insert()
		receipt.submit()

		# Verify damage claim record exists in database
		claim = frappe.get_all(
			"Job Work Damage Claim",
			filters={"job_work_challan": challan.name},
			fields=["name", "damaged_panels", "claim_amount", "docstatus"]
		)
		self.assertGreater(len(claim), 0)
		self.assertEqual(claim[0].damaged_panels, 10)
		self.assertEqual(flt(claim[0].claim_amount), 450.0)
		self.assertEqual(claim[0].docstatus, 1)

	def test_10_e2e_cut_bundle_subcontracting_lifecycle(self):
		"""E2E Test: Full cut bundle lifecycle from cutting to subcontracting to sewing floor."""
		bundle = self._create_cut_bundle("LIFECYCLE", status="Cut", qty=250)
		self.assertEqual(bundle.status, "Cut")

		# 1. Issue via Challan
		challan = frappe.get_doc({
			"doctype": "Job Work Challan",
			"supplier": self.supplier,
			"job_work_process": "Computer Embroidery",
			"dispatch_date": today(),
			"delivery_date": add_days(today(), 7),
			"piece_rate": 12.0,
			"items": [{"bundle_barcode": bundle.name, "panel_count": 250, "gross_weight_kg": 40.0}]
		}).insert()
		challan.submit()

		bundle.reload()
		self.assertEqual(bundle.status, "At Subcontractor")
		self.assertEqual(challan.status, "Dispatched")

		# 2. Receive via Receipt with 2 damaged panels
		receipt = frappe.get_doc({
			"doctype": "Job Work Receipt",
			"job_work_challan": challan.name,
			"received_panels": 248,
			"rejected_panels": 2,
			"damage_reason": "Heat Press Scorching",
			"panel_cost": 35.0
		}).insert()
		receipt.submit()

		bundle.reload()
		self.assertEqual(bundle.status, "Ready for Sewing")
		self.assertEqual(bundle.current_department, "Sewing Line")
		challan.reload()
		self.assertEqual(challan.status, "Received")

	def test_11_job_work_compliance_evaluation(self):
		"""Verify Job Work Compliance approves compliant vendors and blocks non-compliant vendors."""
		comp_bad = frappe.get_doc({
			"doctype": "Job Work Compliance",
			"vendor": self.supplier,
			"valid_till": add_days(today(), 365),
			"factory_license_valid": 1,
			"esic_epf_compliant": 0,
			"fire_safety_cleared": 1,
			"child_labor_audit_passed": 1,
			"minimum_wages_compliant": 1
		}).insert()
		self.assertEqual(comp_bad.compliance_status, "Non-Compliant - Blocked")

		comp_good = frappe.get_doc({
			"doctype": "Job Work Compliance",
			"vendor": self.supplier,
			"valid_till": add_days(today(), 365),
			"factory_license_valid": 1,
			"esic_epf_compliant": 1,
			"fire_safety_cleared": 1,
			"child_labor_audit_passed": 1,
			"minimum_wages_compliant": 1
		}).insert()
		self.assertEqual(comp_good.compliance_status, "Compliant - Approved")

		comp_expired = frappe.get_doc({
			"doctype": "Job Work Compliance",
			"vendor": self.supplier,
			"valid_till": add_days(today(), -5),
			"factory_license_valid": 1,
			"esic_epf_compliant": 1,
			"fire_safety_cleared": 1,
			"child_labor_audit_passed": 1,
			"minimum_wages_compliant": 1
		}).insert()
		self.assertEqual(comp_expired.compliance_status, "Expired")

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
				f"Gravitas Zero-Core violation: uncommitted modifications found in apps/{core_app}"
			)
