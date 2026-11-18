# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import unittest
import subprocess
import frappe
from frappe.utils import today, add_days
from ob_apparel.utils.conversions import calculate_tech_pack_consumption, evaluate_sample_measurements


class TestTM05StyleAndPLM(unittest.TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.rnd = frappe.generate_hash(length=6).upper()

		# Setup customer with USD currency
		cust = frappe.get_doc({
			"doctype": "Customer",
			"customer_name": f"Buyer {self.rnd}",
			"customer_group": "Commercial",
			"territory": "All Territories",
			"default_currency": "USD"
		}).insert(ignore_permissions=True)
		self.customer = cust.name

		# Setup size scale
		self.scale_code = f"SCALE-{self.rnd}"
		self.size_scale = frappe.get_doc({
			"doctype": "Size Scale",
			"scale_code": self.scale_code,
			"scale_name": "Adult Standard",
			"scale_type": "Alpha",
			"main_size": "M",
			"size_scale_items": [
				{"size_name": "S", "is_main_size": 0, "ratio": 1.0},
				{"size_name": "M", "is_main_size": 1, "ratio": 2.0},
				{"size_name": "L", "is_main_size": 0, "ratio": 2.0},
				{"size_name": "XL", "is_main_size": 0, "ratio": 1.0}
			]
		}).insert()

	def test_01_style_master_autoname_and_uppercase(self):
		"""Excel Rows 266-267: Style code auto-saves in CAPITAL letters."""
		style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": f"tee-lowercase-{self.rnd.lower()}",
			"style_name": "Summer Crewneck",
			"customer": self.customer,
			"brand": "EcoWear",
			"season": "Spring/Summer",
			"size_scale": self.scale_code
		}).insert()

		self.assertEqual(style.style_code, f"TEE-LOWERCASE-{self.rnd}")
		self.assertEqual(style.name, f"TEE-LOWERCASE-{self.rnd}")

	def test_02_style_master_currency_autopull(self):
		"""Excel Row 266: Selecting the customer automatically pulls their currency."""
		style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": f"STY-CURR-{self.rnd}",
			"style_name": "Polo Tee",
			"customer": self.customer,
			"size_scale": self.scale_code
		}).insert()

		self.assertEqual(style.currency, "USD")

	def test_03_style_master_blocks_duplicate_for_same_customer(self):
		"""Excel Row 268: Write code to stop saving duplicate style codes for the same customer."""
		style_code = f"STY-DUP-{self.rnd}"
		frappe.get_doc({
			"doctype": "Style Master",
			"style_code": style_code,
			"style_name": "Polo V1",
			"customer": self.customer,
			"size_scale": self.scale_code
		}).insert()

		duplicate_style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": style_code,
			"style_name": "Polo Duplicate",
			"customer": self.customer,
			"size_scale": self.scale_code
		})

		with self.assertRaises(frappe.ValidationError):
			duplicate_style.insert()

	def test_04_size_scale_blocks_duplicate_sizes(self):
		"""Excel Rows 269-270: The system blocks typing the same size twice."""
		bad_scale = frappe.get_doc({
			"doctype": "Size Scale",
			"scale_code": f"BAD-SCALE-{self.rnd}",
			"scale_name": "Duplicate Scale",
			"scale_type": "Alpha",
			"main_size": "M",
			"size_scale_items": [
				{"size_name": "M", "is_main_size": 1},
				{"size_name": "L", "is_main_size": 0},
				{"size_name": "M", "is_main_size": 0}  # Duplicate M
			]
		})
		with self.assertRaises(frappe.ValidationError):
			bad_scale.insert()

	def test_05_size_scale_requires_main_size(self):
		"""Excel Rows 269, 271: Must pick one main size (like Medium)."""
		no_main_scale = frappe.get_doc({
			"doctype": "Size Scale",
			"scale_code": f"NOMAIN-{self.rnd}",
			"scale_name": "No Main Scale",
			"scale_type": "Alpha",
			"size_scale_items": [
				{"size_name": "S", "is_main_size": 0},
				{"size_name": "M", "is_main_size": 0},
				{"size_name": "L", "is_main_size": 0}
			]
		})
		with self.assertRaises(frappe.ValidationError):
			no_main_scale.insert()

	def test_06_measurement_spec_positive_and_auto_sizes(self):
		"""Excel Rows 272-274: Measurements must be > 0 and auto-load sizes into measurement table."""
		style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": f"STY-POM-{self.rnd}",
			"style_name": "Spec Test Tee",
			"customer": self.customer,
			"size_scale": self.scale_code
		}).insert()

		tp = frappe.get_doc({
			"doctype": "Tech Pack",
			"style": style.name,
			"bom_lines": [
				{"item_type": "Fabric", "item_code": f"FAB-{self.rnd}", "consumption": 1.2, "wastage_pct": 5.0}
			]
		})
		# Test auto-loading sizes
		tp.load_sizes_from_style()
		self.assertGreater(len(tp.measurement_specs), 0)

		# Verify all loaded target dimensions > 0 and tolerance is 0.5
		for spec in tp.measurement_specs:
			self.assertGreater(spec.target_dimension_cm, 0.0)
			self.assertEqual(spec.tolerance_plus_minus_cm, 0.5)

		# Non-positive measurement dimension raises error
		tp.append("measurement_specs", {
			"point_of_measure": "Armhole",
			"size": "M",
			"target_dimension_cm": -2.0,
			"tolerance_plus_minus_cm": 0.5
		})
		with self.assertRaises(frappe.ValidationError):
			tp.insert()

	def test_07_tech_pack_requires_cloth_item(self):
		"""Excel Rows 275, 277: Must add at least one cloth item before saving."""
		style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": f"STY-NOCLOTH-{self.rnd}",
			"style_name": "No Cloth Test",
			"customer": self.customer,
			"size_scale": self.scale_code
		}).insert()

		# Only trims, no cloth
		bad_tp = frappe.get_doc({
			"doctype": "Tech Pack",
			"style": style.name,
			"bom_lines": [
				{"item_type": "Button", "item_code": "BTN-20L", "consumption": 4.0, "wastage_pct": 2.0},
				{"item_type": "Label", "item_code": "LBL-CARE", "consumption": 1.0, "wastage_pct": 0.0}
			]
		})
		with self.assertRaises(frappe.ValidationError):
			bad_tp.insert()

	def test_08_tech_pack_calculates_wastage_and_locks_on_submit(self):
		"""Excel Rows 275-276: Total cloth needed calculates automatically with wastage. Submitting locks recipe."""
		style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": f"STY-BOM-{self.rnd}",
			"style_name": "Wastage Calc Tee",
			"customer": self.customer,
			"size_scale": self.scale_code
		}).insert()

		tp = frappe.get_doc({
			"doctype": "Tech Pack",
			"style": style.name,
			"bom_lines": [
				{"item_type": "Fabric", "item_code": "FAB-COTTON-180", "consumption": 1.25, "wastage_pct": 4.0},
				{"item_type": "Button", "item_code": "BTN-16L", "consumption": 6.0, "wastage_pct": 5.0}
			]
		}).insert()

		# 1.25 * (1 + 0.04) = 1.30
		self.assertAlmostEqual(tp.bom_lines[0].gross_consumption, 1.30, places=2)
		self.assertAlmostEqual(tp.total_fabric_required, 1.30, places=2)

		# Submitting locks recipe
		tp.submit()
		self.assertEqual(tp.docstatus, 1)
		self.assertEqual(tp.status, "Approved")

	def test_09_sample_approval_measurement_evaluation_and_rejection(self):
		"""Excel Rows 278-280: If actual measurement deviates > tolerance, mark Fail and block approval."""
		style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": f"STY-FIT-{self.rnd}",
			"style_name": "Sample Test Tee",
			"customer": self.customer,
			"size_scale": self.scale_code
		}).insert()

		# Actual chest is 54.0 cm instead of 50.0 cm (deviation 4.0 cm > 0.5 cm tolerance)
		bad_sample = frappe.get_doc({
			"doctype": "Sample Approval",
			"style": style.name,
			"sample_type": "Fit Sample",
			"evaluation_date": today(),
			"evaluator": "Lead Fit Specialist",
			"buyer_decision": "Passed",
			"measurement_audits": [
				{"point_of_measure": "Chest Width", "size": "M", "target_cm": 50.0, "tolerance_cm": 0.5, "actual_cm": 54.0}
			]
		})
		# Must throw error because measurements failed
		with self.assertRaises(frappe.ValidationError):
			bad_sample.insert()

		# When buyer rejects or deviations exist and buyer rejects:
		rejected_sample = frappe.get_doc({
			"doctype": "Sample Approval",
			"style": style.name,
			"sample_type": "Fit Sample",
			"evaluation_date": today(),
			"evaluator": "Lead Fit Specialist",
			"buyer_decision": "Rejected",
			"measurement_audits": [
				{"point_of_measure": "Chest Width", "size": "M", "target_cm": 50.0, "tolerance_cm": 0.5, "actual_cm": 54.0}
			]
		}).insert()
		self.assertEqual(rejected_sample.measurement_audits[0].result, "Fail")
		self.assertEqual(rejected_sample.status, "Rejected")
		rejected_sample.submit()
		self.assertEqual(rejected_sample.status, "Rejected")
		self.assertEqual(rejected_sample.gate_g3_status, "Gate G3 Rejected")

	def test_10_gate_g3_production_handover_hard_gate(self):
		"""Excel Rows 281-284: Hard Gate blocks handover to factory if buyer has not approved sample."""
		style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": f"STY-G3-{self.rnd}",
			"style_name": "Gate G3 Shirt",
			"customer": self.customer,
			"size_scale": self.scale_code
		}).insert()

		tp = frappe.get_doc({
			"doctype": "Tech Pack",
			"style": style.name,
			"stitch_spi": 14,
			"seam_spec": "5-Thread Safety Stitch",
			"bom_lines": [
				{"item_type": "Fabric", "item_code": "FAB-INTERLOCK", "consumption": 1.4, "wastage_pct": 3.0}
			]
		}).insert()
		tp.submit()

		# Rejected sample
		rejected_sample = frappe.get_doc({
			"doctype": "Sample Approval",
			"style": style.name,
			"sample_type": "Pre-Production (PP) Sample",
			"evaluation_date": today(),
			"evaluator": "Buyer QA Inspector",
			"buyer_decision": "Rejected",
			"measurement_audits": [
				{"point_of_measure": "Chest Width", "size": "M", "target_cm": 52.0, "tolerance_cm": 0.5, "actual_cm": 53.0}
			]
		}).insert()
		rejected_sample.submit()

		# Production handover with rejected sample must be blocked
		bad_handover = frappe.get_doc({
			"doctype": "Production Handover",
			"style": style.name,
			"approved_tech_pack": tp.name,
			"approved_sample": rejected_sample.name,
			"order_quantity": 2500,
			"delivery_date": add_days(today(), 30)
		})
		with self.assertRaises(frappe.ValidationError):
			bad_handover.insert()

		# Approved sample (within tolerance)
		good_sample = frappe.get_doc({
			"doctype": "Sample Approval",
			"style": style.name,
			"sample_type": "Pre-Production (PP) Sample",
			"evaluation_date": today(),
			"evaluator": "Buyer QA Inspector",
			"buyer_decision": "Passed",
			"measurement_audits": [
				{"point_of_measure": "Chest Width", "size": "M", "target_cm": 52.0, "tolerance_cm": 0.5, "actual_cm": 52.2}
			]
		}).insert()
		good_sample.submit()
		self.assertEqual(good_sample.gate_g3_status, "Gate G3 Approved")

		# Handover succeeds with approved sample
		good_handover = frappe.get_doc({
			"doctype": "Production Handover",
			"style": style.name,
			"approved_tech_pack": tp.name,
			"approved_sample": good_sample.name,
			"buyer_po": f"PO-BUYER-{self.rnd}",
			"order_quantity": 2500,
			"delivery_date": add_days(today(), 30)
		}).insert()

		self.assertEqual(good_handover.factory_status, "Ready for Cutting")
		self.assertEqual(good_handover.stitch_spi, 14)
		self.assertEqual(good_handover.seam_type, "5-Thread Safety Stitch")

		# Submitting unlocks order for cutting
		good_handover.submit()
		self.assertEqual(good_handover.status, "Handed Over to Factory")
		self.assertEqual(good_handover.factory_status, "Cutting Unlocked")

	def test_11_gravitas_zero_core_integrity(self):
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
