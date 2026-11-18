# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import unittest
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate, add_days
from ob_apparel.utils.conversions import (
	validate_supplier_certificate_dates,
	evaluate_supplier_procurement_gate,
	validate_dpp_completeness,
)

class TestTM12ComplianceAndDPP(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		cls.setup_base_records()

	@classmethod
	def setup_base_records(cls):
		# Setup Supplier
		if not frappe.db.exists("Supplier", "Green Cotton Mills"):
			supp = frappe.get_doc({
				"doctype": "Supplier",
				"supplier_name": "Green Cotton Mills",
				"supplier_group": "All Supplier Groups",
				"supplier_type": "Company"
			})
			supp.insert(ignore_permissions=True)

		# Setup Customer & Style Master
		if not frappe.db.exists("Customer", "DPP Global Brands"):
			cust = frappe.get_doc({
				"doctype": "Customer",
				"customer_name": "DPP Global Brands",
				"customer_group": "Commercial",
				"territory": "All Territories"
			})
			cust.insert(ignore_permissions=True)

		if not frappe.db.exists("Size Scale", "DPP-SCALE"):
			scale = frappe.get_doc({
				"doctype": "Size Scale",
				"scale_code": "DPP-SCALE",
				"scale_name": "DPP-SCALE",
				"scale_type": "Alpha",
				"main_size": "M",
				"sizes": "S\nM\nL\nXL"
			})
			scale.insert(ignore_permissions=True)

		if not frappe.db.exists("Style Master", "STYLE-DPP-01"):
			style = frappe.get_doc({
				"doctype": "Style Master",
				"style_code": "STYLE-DPP-01",
				"style_name": "Organic Crew Tee",
				"customer": "DPP Global Brands",
				"size_scale": "DPP-SCALE",
				"garment_category": "T-Shirt / Polo",
				"target_smv": 12.0
			})
			style.insert(ignore_permissions=True)

	def test_01_pure_math_certificate_dates(self):
		"""Excel Row 320, 321, 325: Date validation, expiry calculation, and invalid date check"""
		today = nowdate()
		start = add_days(today, -30)
		future = add_days(today, 180)
		past = add_days(today, -5)

		# Valid future certificate
		res = validate_supplier_certificate_dates(valid_from=start, valid_until=future, reference_date=today)
		self.assertEqual(res["status"], "Valid")
		self.assertFalse(res["is_expired"])
		self.assertGreater(res["days_left"], 0)

		# Expired certificate
		exp_res = validate_supplier_certificate_dates(valid_from=start, valid_until=past, reference_date=today)
		self.assertEqual(exp_res["status"], "Expired")
		self.assertTrue(exp_res["is_expired"])

		# End date earlier than start date throws error
		with self.assertRaises(frappe.ValidationError):
			validate_supplier_certificate_dates(valid_from=future, valid_until=start, reference_date=today)

	def test_02_pure_math_procurement_gate(self):
		"""Excel Row 322, 329: Procurement gate strictly blocks expired or blocked suppliers"""
		# Approved supplier with valid certificate passes
		self.assertTrue(evaluate_supplier_procurement_gate(compliance_status="Approved", has_valid_certificate=True))

		# Blocked status raises error
		with self.assertRaises(frappe.ValidationError):
			evaluate_supplier_procurement_gate(compliance_status="Blocked", has_valid_certificate=True)

		# Expired status raises error
		with self.assertRaises(frappe.ValidationError):
			evaluate_supplier_procurement_gate(compliance_status="Expired", has_valid_certificate=True)

		# Uncertified supplier raises error
		with self.assertRaises(frappe.ValidationError):
			evaluate_supplier_procurement_gate(compliance_status="Approved", has_valid_certificate=False)

	def test_03_pure_math_dpp_completeness(self):
		"""Excel Row 342-345: Validates 100% of required passport details before publishing"""
		# Complete passport
		res = validate_dpp_completeness(
			fiber_composition="100% Organic Combed Cotton",
			country_of_origin="India",
			wash_care_instructions="Machine wash cold 30C, line dry, iron medium",
			gtin_barcode="8901234567890"
		)
		self.assertTrue(res["is_complete"])
		self.assertEqual(res["status"], "Verified & Published")

		# Incomplete passport missing fiber composition
		inc = validate_dpp_completeness(
			fiber_composition="",
			country_of_origin="India",
			wash_care_instructions="Machine wash cold 30C"
		)
		self.assertFalse(inc["is_complete"])
		self.assertIn("Fiber Composition (e.g. 100% Organic Cotton)", inc["missing_fields"])

	def test_04_supplier_certificate_lifecycle(self):
		"""Excel Row 320, 326: Certificate record, unique registration, and auto-status"""
		today = nowdate()
		cert_no = f"GOTS-ORG-{frappe.generate_hash(length=6).upper()}"

		cert = frappe.get_doc({
			"doctype": "Supplier Certificate",
			"certificate_number": cert_no,
			"supplier": "Green Cotton Mills",
			"certificate_standard": "GOTS Organic",
			"issuing_body": "Control Union Certifications",
			"valid_from": add_days(today, -60),
			"valid_until": add_days(today, 300)
		})
		cert.insert(ignore_permissions=True)
		self.assertEqual(cert.status, "Valid")

		# Submitting certificate
		cert.submit()
		self.assertEqual(cert.docstatus, 1)

		# Attempting duplicate certificate registration number throws error
		dup_cert = frappe.get_doc({
			"doctype": "Supplier Certificate",
			"certificate_number": cert_no,
			"supplier": "Green Cotton Mills",
			"certificate_standard": "GOTS Organic",
			"valid_from": add_days(today, -30),
			"valid_until": add_days(today, 100)
		})
		with self.assertRaises((frappe.ValidationError, frappe.DuplicateEntryError)):
			dup_cert.insert(ignore_permissions=True)

	def test_05_supplier_compliance_profile(self):
		"""Excel Row 327-329: Supplier compliance profile risk rating and status mapping"""
		code = f"SCP-{frappe.generate_hash(length=5).upper()}"
		profile = frappe.get_doc({
			"doctype": "Supplier Compliance Profile",
			"profile_code": code,
			"supplier": "Green Cotton Mills",
			"vendor_category": "Cotton Supplier",
			"risk_rating": "Low",
			"compliance_status": "Approved"
		})
		profile.insert(ignore_permissions=True)
		self.assertEqual(profile.clearance_status, "Approved for Orders")

		# Setting to Blocked
		profile.compliance_status = "Blocked"
		profile.save(ignore_permissions=True)
		self.assertEqual(profile.clearance_status, "Blacklisted")

	def test_06_product_dpp_record_lifecycle(self):
		"""Excel Row 342-347: Digital Product Passport verification and QR generation"""
		dpp = frappe.get_doc({
			"doctype": "Product DPP Record",
			"style": "STYLE-DPP-01",
			"brand": "EcoWear Global",
			"gtin_barcode": "8909876543210",
			"hs_code": "6109.10.00",
			"fiber_composition": "100% Organic Pima Cotton",
			"country_of_origin": "India",
			"manufacturing_facility": "Coimbatore Sustainable Spinning & Sewing Mill #4",
			"wash_care_instructions": "Machine wash warm 40C, gentle cycle, tumble dry low",
			"estimated_wash_life": 60,
			"recycled_content_pct": 10.0,
			"carbon_footprint_kg_co2": 2.4
		})
		dpp.insert(ignore_permissions=True)

		self.assertEqual(dpp.completeness_status, "Verified & Published")
		self.assertTrue(bool(dpp.public_verification_url))
		self.assertIn("STYLE-DPP-01", dpp.public_verification_url)

		# Submit passport
		dpp.submit()
		self.assertEqual(dpp.docstatus, 1)

	def test_07_traceability_record_resolution(self):
		"""Excel Row 339-341: Traceability chain resolution from barcode"""
		trace = frappe.get_doc({
			"doctype": "Traceability Record",
			"search_barcode": "CTN-EXP-001",
			"style": "STYLE-DPP-01",
			"cotton_bale_lot": "BALE-TX-2026-901",
			"yarn_lot": "YARN-40S-NE-221",
			"trace_status": "Trace Verified"
		})
		trace.insert(ignore_permissions=True)
		self.assertEqual(trace.trace_status, "Trace Verified")
		self.assertTrue("BALE-TX-2026-901" in trace.summary_report)
