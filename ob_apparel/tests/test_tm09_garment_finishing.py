# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import subprocess
import frappe
from frappe.tests.utils import FrappeTestCase
from ob_apparel.utils.conversions import (
	validate_garment_wash_shrinkage,
	validate_finishing_piece_count
)


class TestTM09GarmentFinishing(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.rnd = frappe.generate_hash(length=6).upper()

		# Setup Customer
		cust = frappe.get_doc({
			"doctype": "Customer",
			"customer_name": f"Finishing Customer {self.rnd}",
			"customer_group": "Commercial",
			"territory": "All Territories"
		}).insert(ignore_permissions=True)
		self.customer = cust.name

		# Setup Size Scale
		scale = frappe.get_doc({
			"doctype": "Size Scale",
			"scale_code": f"SCALE-FIN-{self.rnd}",
			"scale_name": "Finishing Scale",
			"scale_type": "Alpha",
			"main_size": "M",
			"size_scale_items": [
				{"size_name": "S", "is_main_size": 0},
				{"size_name": "M", "is_main_size": 1},
				{"size_name": "L", "is_main_size": 0}
			]
		}).insert(ignore_permissions=True)
		self.size_scale = scale.name

		# Setup Style Master
		self.style_code = f"STY-FIN-{self.rnd}"
		self.style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": self.style_code,
			"style_name": f"Washed Chino Pant {self.rnd}",
			"customer": self.customer,
			"size_scale": self.size_scale,
			"buyer_brand": "Gravitas Denim",
			"garment_category": "Trousers"
		}).insert(ignore_permissions=True)

		# Setup Work Order
		item_code = f"ITEM-FIN-{self.rnd}"
		if not frappe.db.exists("Item", item_code):
			item = frappe.get_doc({
				"doctype": "Item",
				"item_code": item_code,
				"item_name": "Finished Garment Item",
				"item_group": "Raw Material",
				"gst_hsn_code": "600622",
				"stock_uom": "Nos",
				"is_stock_item": 1
			}).insert(ignore_permissions=True)

		self.work_order = frappe.get_doc({
			"doctype": "Work Order",
			"production_item": item_code,
			"qty": 500
		})
		self.work_order.flags.ignore_validate = True
		self.work_order.flags.ignore_mandatory = True
		self.work_order.flags.ignore_links = True
		self.work_order.insert(ignore_permissions=True)

	def test_01_garment_wash_batch_creation_and_attributes(self):
		"""Excel Row 303: Log garment wash recipe, cycle temperature, duration, and post-wash shrinkage."""
		batch = frappe.get_doc({
			"doctype": "Garment Wash Batch",
			"style": self.style.name,
			"batch_quantity": 250,
			"wash_recipe_type": "Enzyme Wash",
			"wash_duration_minutes": 50,
			"drying_temperature": 75.0,
			"shrinkage_pct": 2.8,
			"shrinkage_tolerance_pct": 4.0
		}).insert()

		self.assertEqual(batch.batch_quantity, 250)
		self.assertEqual(batch.wash_recipe_type, "Enzyme Wash")
		self.assertEqual(batch.status, "Draft")

	def test_02_garment_wash_batch_shrinkage_tolerance_check(self):
		"""Excel Row 304: Validate post-wash shrinkage against style tolerance."""
		# Measured 3.0% with 4.0% tolerance passes
		res = validate_garment_wash_shrinkage(3.0, 4.0, self.style.name)
		self.assertTrue(res["is_within_tolerance"])

		# Measured 5.5% with 4.0% tolerance raises ValidationError
		with self.assertRaises(frappe.ValidationError):
			validate_garment_wash_shrinkage(5.5, 4.0, self.style.name)

		# Creating batch with out-of-tolerance shrinkage is blocked
		bad_batch = frappe.get_doc({
			"doctype": "Garment Wash Batch",
			"style": self.style.name,
			"batch_quantity": 200,
			"wash_recipe_type": "Stone Wash",
			"shrinkage_pct": 6.2,
			"shrinkage_tolerance_pct": 4.0
		})
		with self.assertRaises(frappe.ValidationError):
			bad_batch.insert()

	def test_03_garment_wash_batch_submit_updates_status(self):
		"""Excel Row 305: Update wash batch status to 'Completed' on submit."""
		batch = frappe.get_doc({
			"doctype": "Garment Wash Batch",
			"style": self.style.name,
			"batch_quantity": 300,
			"wash_recipe_type": "Silicon Softener",
			"shrinkage_pct": 2.0,
			"shrinkage_tolerance_pct": 4.0
		}).insert()

		batch.submit()
		self.assertEqual(batch.status, "Completed")

	def test_04_finishing_process_card_operations_and_operator(self):
		"""Excel Row 306: Track trimming, pressing, tagging, and polybagging with operator name."""
		card = frappe.get_doc({
			"doctype": "Finishing Process Card",
			"style": self.style.name,
			"work_order": self.work_order.name,
			"operation": "Pressing",
			"operator_name": "Robert Ironer",
			"passed_pieces": 180,
			"rework_pieces": 5
		}).insert()

		self.assertEqual(card.operation, "Pressing")
		self.assertEqual(card.operator_name, "Robert Ironer")
		self.assertEqual(card.batch_qty, 185)
		self.assertEqual(card.ready_to_pack_qty, 180)

	def test_05_finishing_process_card_validates_piece_count_against_work_order(self):
		"""Excel Row 307: Validate finished piece count against work order total."""
		# Work order has 500 pcs. Card with 600 passed pieces raises ValidationError
		bad_card = frappe.get_doc({
			"doctype": "Finishing Process Card",
			"style": self.style.name,
			"work_order": self.work_order.name,
			"operation": "Polybagging",
			"passed_pieces": 650,
			"rework_pieces": 0
		})
		with self.assertRaises(frappe.ValidationError):
			bad_card.insert()

	def test_06_finishing_process_card_submit_updates_ready_to_pack(self):
		"""Excel Row 308: Update ready-to-pack garment quantity and complete on submit."""
		card = frappe.get_doc({
			"doctype": "Finishing Process Card",
			"style": self.style.name,
			"work_order": self.work_order.name,
			"operation": "Polybagging",
			"operator_name": "Linda Pack",
			"passed_pieces": 200,
			"rework_pieces": 2
		}).insert()

		card.submit()
		self.assertEqual(card.status, "Completed")
		self.assertEqual(card.ready_to_pack_qty, 200)

	def test_07_gravitas_zero_core_integrity(self):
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
