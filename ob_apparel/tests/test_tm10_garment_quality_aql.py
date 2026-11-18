# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import unittest
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate, add_days, getdate
from ob_apparel.utils.conversions import (
	validate_garment_line_qc_balance,
	lookup_iso_aql_2_5_sample_size,
	evaluate_aql_audit_decision,
	validate_capa_target_closure_date,
)

class TestTM10GarmentQualityAQL(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		cls.setup_base_records()

	@classmethod
	def setup_base_records(cls):
		# Setup Customer
		if not frappe.db.exists("Customer", "Quality Test Buyer"):
			cust = frappe.get_doc({
				"doctype": "Customer",
				"customer_name": "Quality Test Buyer",
				"customer_group": "Commercial",
				"territory": "All Territories"
			})
			cust.insert(ignore_permissions=True)

		# Setup Size Scale
		if not frappe.db.exists("Size Scale", "QA-SIZE-SCALE"):
			scale = frappe.get_doc({
				"doctype": "Size Scale",
				"scale_code": "QA-SIZE-SCALE",
				"scale_name": "QA-SIZE-SCALE",
				"scale_type": "Alpha",
				"main_size": "M",
				"sizes": "S\nM\nL\nXL"
			})
			scale.insert(ignore_permissions=True)

		# Setup Style Master
		if not frappe.db.exists("Style Master", "STYLE-QA-AQL-01"):
			style = frappe.get_doc({
				"doctype": "Style Master",
				"style_code": "STYLE-QA-AQL-01",
				"style_name": "QA Premium Polo",
				"customer": "Quality Test Buyer",
				"size_scale": "QA-SIZE-SCALE",
				"garment_category": "T-Shirt / Polo",
				"target_smv": 15.0
			})
			style.insert(ignore_permissions=True)

		# Setup Sewing Line
		if not frappe.db.exists("Sewing Line", "LINE-QA-01"):
			line = frappe.get_doc({
				"doctype": "Sewing Line",
				"line_code": "LINE-QA-01",
				"line_name": "QA Sewing Line 01",
				"is_active": 1,
				"daily_capacity": 500
			})
			line.insert(ignore_permissions=True)

	def test_01_pure_math_garment_line_qc_balance(self):
		"""Excel Row 310, 311: Passed + Rejected must equal Inspected; defect rate calculates automatically"""
		# Balanced case
		res = validate_garment_line_qc_balance(inspected_pieces=100, passed_pieces=95, rejected_pieces=5)
		self.assertEqual(res["defect_rate_pct"], 5.0)
		self.assertEqual(res["pass_rate_pct"], 95.0)
		self.assertTrue(res["is_balanced"])

		# Mismatched case throws error
		with self.assertRaises(frappe.ValidationError):
			validate_garment_line_qc_balance(inspected_pieces=100, passed_pieces=90, rejected_pieces=5)

		# Zero inspected throws error
		with self.assertRaises(frappe.ValidationError):
			validate_garment_line_qc_balance(inspected_pieces=0, passed_pieces=0, rejected_pieces=0)

	def test_02_pure_math_aql_sampling_lookup(self):
		"""Excel Row 313, 314: ISO 2859-1 / ANSI/ASQ Z1.4 Normal Level II AQL 2.5 table lookup"""
		# Lot 50 -> Sample 8, Ac 0, Re 1 (Code D)
		res_50 = lookup_iso_aql_2_5_sample_size(50)
		self.assertEqual(res_50["sample_size"], 8)
		self.assertEqual(res_50["allowed_major_defects"], 0)
		self.assertEqual(res_50["code_letter"], "D")

		# Lot 500 -> Sample 50, Ac 3, Re 4 (Code H)
		res_500 = lookup_iso_aql_2_5_sample_size(500)
		self.assertEqual(res_500["sample_size"], 50)
		self.assertEqual(res_500["allowed_major_defects"], 3)
		self.assertEqual(res_500["code_letter"], "H")

		# Lot 1000 -> Sample 80, Ac 5, Re 6 (Code J)
		res_1000 = lookup_iso_aql_2_5_sample_size(1000)
		self.assertEqual(res_1000["sample_size"], 80)
		self.assertEqual(res_1000["allowed_major_defects"], 5)
		self.assertEqual(res_1000["code_letter"], "J")

	def test_03_pure_math_aql_decision_eval(self):
		"""Excel Row 313, 315: Decision pass/fail and gate release"""
		# Pass case: 0 critical, 2 major (allowed 3)
		pass_res = evaluate_aql_audit_decision(critical_defects=0, major_defects=2, allowed_major_defects=3)
		self.assertEqual(pass_res["aql_decision"], "Pass")
		self.assertEqual(pass_res["gate_g7_status"], "Gate G7 Cleared")
		self.assertEqual(pass_res["carton_packing_status"], "Passed for Export")

		# Fail case 1: major > allowed
		fail_res1 = evaluate_aql_audit_decision(critical_defects=0, major_defects=4, allowed_major_defects=3)
		self.assertEqual(fail_res1["aql_decision"], "Fail")
		self.assertEqual(fail_res1["gate_g7_status"], "Gate G7 Rejected")
		self.assertEqual(fail_res1["carton_packing_status"], "Quarantine Hold")

		# Fail case 2: critical > 0 even if major is 0
		fail_res2 = evaluate_aql_audit_decision(critical_defects=1, major_defects=0, allowed_major_defects=3)
		self.assertEqual(fail_res2["aql_decision"], "Fail")
		self.assertEqual(fail_res2["gate_g7_status"], "Gate G7 Rejected")
		self.assertEqual(fail_res2["carton_packing_status"], "Quarantine Hold")

	def test_04_pure_math_capa_target_date(self):
		"""Excel Row 316, 317: Target closure date must be in the future"""
		today = nowdate()
		future = add_days(today, 5)
		past = add_days(today, -1)

		# Future succeeds
		self.assertTrue(validate_capa_target_closure_date(future, today))

		# Past or today throws error
		with self.assertRaises(frappe.ValidationError):
			validate_capa_target_closure_date(past, today)
		with self.assertRaises(frappe.ValidationError):
			validate_capa_target_closure_date(today, today)

	def test_05_garment_line_qc_flow_pass(self):
		"""Excel Row 310, 312: Create Line QC with 100% pass -> submit sets bundle QC Passed"""
		# Create test cut bundle
		bundle = frappe.get_doc({
			"doctype": "Cut Bundle",
			"bundle_barcode": f"BNDL-QA-PASS-{frappe.generate_hash(length=6)}",
			"bundle_sequence": 1,
			"style": "STYLE-QA-AQL-01",
			"size": "M",
			"ply_start": 1,
			"ply_end": 50,
			"quantity": 50,
			"status": "In Sewing"
		})
		bundle.insert(ignore_permissions=True)

		lqc = frappe.get_doc({
			"doctype": "Garment Line QC",
			"posting_date": nowdate(),
			"sewing_line": "LINE-QA-01",
			"style": "STYLE-QA-AQL-01",
			"cut_bundle": bundle.name,
			"bundle_barcode": bundle.bundle_barcode,
			"inspected_pieces": 50,
			"passed_pieces": 50,
			"rejected_pieces": 0
		})
		lqc.insert(ignore_permissions=True)
		self.assertEqual(lqc.defect_rate_pct, 0.0)
		self.assertEqual(lqc.status, "Passed")

		lqc.submit()
		self.assertEqual(lqc.docstatus, 1)

		# Check bundle status updated
		bundle.reload()
		self.assertEqual(bundle.status, "QC Passed")

	def test_06_garment_line_qc_flow_rework(self):
		"""Excel Row 310, 312: Create Line QC with defects -> routes to rework and updates bundle to QC Reject"""
		bundle = frappe.get_doc({
			"doctype": "Cut Bundle",
			"bundle_barcode": f"BNDL-QA-REJ-{frappe.generate_hash(length=6)}",
			"bundle_sequence": 2,
			"style": "STYLE-QA-AQL-01",
			"size": "M",
			"ply_start": 1,
			"ply_end": 40,
			"quantity": 40,
			"status": "In Sewing"
		})
		bundle.insert(ignore_permissions=True)

		lqc = frappe.get_doc({
			"doctype": "Garment Line QC",
			"posting_date": nowdate(),
			"sewing_line": "LINE-QA-01",
			"style": "STYLE-QA-AQL-01",
			"cut_bundle": bundle.name,
			"bundle_barcode": bundle.bundle_barcode,
			"inspected_pieces": 40,
			"passed_pieces": 36,
			"rejected_pieces": 4,
			"defects": [
				{
					"defect_type": "Skip Stitch",
					"zone_location": "Collar",
					"defect_count": 2,
					"rework_action": "Restitch collar seam"
				},
				{
					"defect_type": "Open Seam",
					"zone_location": "Sleeve",
					"defect_count": 2,
					"rework_action": "Resew sleeve joining"
				}
			]
		})
		lqc.insert(ignore_permissions=True)
		self.assertEqual(lqc.defect_rate_pct, 10.0)
		self.assertEqual(lqc.status, "Rework Required")

		lqc.submit()
		self.assertEqual(lqc.docstatus, 1)

		# Check bundle status updated to QC Reject / Rework
		bundle.reload()
		self.assertEqual(bundle.status, "QC Reject")

	def test_07_aql_inspection_audit_pass(self):
		"""Excel Row 313: AQL audit passing results in Gate G7 Cleared and Passed for Export"""
		audit = frappe.get_doc({
			"doctype": "AQL Inspection Audit",
			"audit_date": nowdate(),
			"style": "STYLE-QA-AQL-01",
			"buyer_po": "PO-EXPORT-001",
			"lot_quantity": 1000,
			"critical_defects": 0,
			"major_defects": 2,
			"minor_defects": 3
		})
		audit.insert(ignore_permissions=True)

		# Sample size auto-lookup: lot 1000 -> sample 80, allowed 5
		self.assertEqual(audit.sample_size, 80)
		self.assertEqual(audit.allowed_major_defects, 5)
		self.assertEqual(audit.aql_decision, "Pass")
		self.assertEqual(audit.gate_g7_status, "Gate G7 Cleared")
		self.assertEqual(audit.carton_packing_status, "Passed for Export")

		audit.submit()
		self.assertEqual(audit.docstatus, 1)

	def test_08_aql_inspection_audit_fail_and_auto_capa(self):
		"""Excel Row 313, 315: AQL audit failure locks as Quarantine Hold and triggers CAPA"""
		audit = frappe.get_doc({
			"doctype": "AQL Inspection Audit",
			"audit_date": nowdate(),
			"style": "STYLE-QA-AQL-01",
			"buyer_po": "PO-EXPORT-FAIL-002",
			"lot_quantity": 500,
			"critical_defects": 0,
			"major_defects": 7,  # allowed is 3 for lot 500
			"minor_defects": 4
		})
		audit.insert(ignore_permissions=True)

		self.assertEqual(audit.sample_size, 50)
		self.assertEqual(audit.allowed_major_defects, 3)
		self.assertEqual(audit.aql_decision, "Fail")
		self.assertEqual(audit.gate_g7_status, "Gate G7 Rejected")
		self.assertEqual(audit.carton_packing_status, "Quarantine Hold")

		audit.submit()
		self.assertEqual(audit.docstatus, 1)
		self.assertTrue(bool(audit.auto_created_capa))

		# Verify auto-created CAPA exists and has details
		capa = frappe.get_doc("CAPA", audit.auto_created_capa)
		self.assertEqual(capa.source_audit, audit.name)
		self.assertEqual(capa.status, "Open")

	def test_09_capa_lifecycle_and_signoff(self):
		"""Excel Row 316, 318: CAPA requires verified action to close and sets Resolved on manager sign-off"""
		capa = frappe.get_doc({
			"doctype": "CAPA",
			"defect_reference": "LINE-QC-AUDIT-TEST",
			"department": "Sewing Floor",
			"root_cause_category": "Machine",
			"problem_statement": "Needle breakage causing skipped stitches across Line 01.",
			"root_cause_analysis": "Worn needle guides and incorrect needle gauge (size 11 instead of 14).",
			"action_plan": "Replace needle plates and install size 14 needles.",
			"corrective_action": "Replaced all needle guides and inspected line tensions.",
			"preventive_action": "Weekly needle replacement schedule implemented.",
			"target_closure_date": add_days(nowdate(), 10),
			"status": "In Progress"
		})
		capa.insert(ignore_permissions=True)

		# Attempting to resolve without verified_corrective_action or corrective action
		# When manager sign-off is checked:
		capa.manager_signoff = 1
		capa.verified_corrective_action = "Verified by QA Manager: No skipped stitches recorded for 3 production shifts."
		capa.save(ignore_permissions=True)

		self.assertEqual(capa.status, "Resolved")
		self.assertEqual(capa.manager_signoff, 1)
		self.assertTrue(bool(capa.manager_signoff_by))

		capa.submit()
		self.assertEqual(capa.status, "Closed")
		self.assertEqual(capa.docstatus, 1)
