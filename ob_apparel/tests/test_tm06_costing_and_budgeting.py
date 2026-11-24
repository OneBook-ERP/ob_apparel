# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import unittest
import subprocess
import frappe
from frappe.utils import today, add_days, flt
from ob_apparel.utils.conversions import (
	calculate_operation_cm_cost,
	calculate_fabric_cost_with_wastage,
	calculate_garment_fob_price,
	validate_order_budget_margin
)


class TestTM06CostingAndBudgeting(unittest.TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.rnd = frappe.generate_hash(length=6).upper()

		# Setup Customer
		cust = frappe.get_doc({
			"doctype": "Customer",
			"customer_name": f"Costing Buyer {self.rnd}",
			"customer_group": "Commercial",
			"territory": "All Territories",
			"default_currency": "USD"
		}).insert(ignore_permissions=True)
		self.customer = cust.name

		# Setup Size Scale
		self.scale_code = f"SCALE-COST-{self.rnd}"
		frappe.get_doc({
			"doctype": "Size Scale",
			"scale_code": self.scale_code,
			"scale_name": "Standard Scale",
			"scale_type": "Alpha",
			"main_size": "M",
			"size_scale_items": [
				{"size_name": "S", "is_main_size": 0},
				{"size_name": "M", "is_main_size": 1},
				{"size_name": "L", "is_main_size": 0}
			]
		}).insert()

		# Setup Style Master
		self.style = frappe.get_doc({
			"doctype": "Style Master",
			"style_code": f"STY-COST-{self.rnd}",
			"style_name": "Costing Polo",
			"customer": self.customer,
			"size_scale": self.scale_code,
			"target_smv": 12.0
		}).insert()

		# Setup Raw Material Fabric Item in ERPNext
		self.fabric_item = f"FAB-PIQUE-{self.rnd}"
		if not frappe.db.exists("Item", self.fabric_item):
			frappe.get_doc({
				"doctype": "Item",
				"item_code": self.fabric_item,
				"item_name": "100% Cotton Pique 220 GSM",
				"item_group": "Raw Material",
				"gst_hsn_code": "600622",
				"stock_uom": "Meter",
				"is_stock_item": 1
			}).insert(ignore_permissions=True)

	def test_01_operation_breakdown_smv_and_cm_cost_math(self):
		"""Excel Rows 285-286: Auto-calculates total garment SMV and tailor CM labor cost."""
		ob = frappe.get_doc({
			"doctype": "Operation Breakdown",
			"style": self.style.name,
			"cost_per_minute": 0.15,
			"operations": [
				{"operation_name": "Collar Preparation", "smv_minutes": 2.5, "operator_piece_rate": 0.40},
				{"operation_name": "Sleeve Hemming", "smv_minutes": 3.0, "operator_piece_rate": 0.45},
				{"operation_name": "Front Placket", "smv_minutes": 4.5, "operator_piece_rate": 0.70},
				{"operation_name": "Body Assembly", "smv_minutes": 5.0, "operator_piece_rate": 0.75}
			]
		}).insert()

		# Total SMV = 2.5 + 3.0 + 4.5 + 5.0 = 15.0 minutes
		self.assertEqual(flt(ob.total_smv), 15.0)
		# CM Cost = 15.0 * 0.15 = 2.25
		self.assertEqual(flt(ob.total_cm_cost), 2.25)
		# Target pcs/hour = 60 / 15.0 = 4.0
		self.assertEqual(flt(ob.target_pieces_per_hour), 4.0)

	def test_02_operation_breakdown_requires_positive_smv(self):
		"""Excel Row 285: Values must be greater than zero."""
		bad_ob = frappe.get_doc({
			"doctype": "Operation Breakdown",
			"style": self.style.name,
			"cost_per_minute": 0.12,
			"operations": [
				{"operation_name": "Collar Preparation", "smv_minutes": 0.0}
			]
		})
		with self.assertRaises(frappe.ValidationError):
			bad_ob.insert()

	def test_03_operation_breakdown_auto_updates_style_smv(self):
		"""Excel Row 286: Submitting operation breakdown syncs SMV to Style Master."""
		ob = frappe.get_doc({
			"doctype": "Operation Breakdown",
			"style": self.style.name,
			"cost_per_minute": 0.10,
			"operations": [
				{"operation_name": "Assembly", "smv_minutes": 18.5}
			]
		}).insert()
		ob.submit()

		# Check style was updated
		target_smv = frappe.db.get_value("Style Master", self.style.name, "target_smv")
		self.assertEqual(flt(target_smv), 18.5)

	def test_04_pre_costing_fabric_wastage_range_enforcement(self):
		"""Excel Row 287: Fabric wastage percentage must be between 2% and 10%."""
		# Case 1: Wastage < 2.0% (e.g. 1.0%) must throw
		bad_low_wastage = frappe.get_doc({
			"doctype": "Pre Costing Sheet",
			"style": self.style.name,
			"order_quantity": 1000,
			"total_cm_cost": 2.0,
			"fabrics": [
				{"fabric_item": self.fabric_item, "consumption_meters": 1.2, "rate_per_meter": 5.0, "wastage_pct": 1.0}
			]
		})
		with self.assertRaises(frappe.ValidationError):
			bad_low_wastage.insert()

		# Case 2: Wastage > 10.0% (e.g. 12.0%) must throw
		bad_high_wastage = frappe.get_doc({
			"doctype": "Pre Costing Sheet",
			"style": self.style.name,
			"order_quantity": 1000,
			"total_cm_cost": 2.0,
			"fabrics": [
				{"fabric_item": self.fabric_item, "consumption_meters": 1.2, "rate_per_meter": 5.0, "wastage_pct": 12.0}
			]
		})
		with self.assertRaises(frappe.ValidationError):
			bad_high_wastage.insert()

	def test_05_pre_costing_fabric_cost_with_wastage_calculation(self):
		"""Excel Rows 287-288: Calculate fabric cost with wastage allowance."""
		# Consumption 1.5m at $4.00/m with 6.0% wastage
		# Gross = 1.5 * (1 + 0.06) = 1.59m -> Cost = 1.59 * 4.00 = 6.36
		sheet = frappe.get_doc({
			"doctype": "Pre Costing Sheet",
			"style": self.style.name,
			"order_quantity": 500,
			"total_cm_cost": 2.0,
			"fabrics": [
				{"fabric_item": self.fabric_item, "consumption_meters": 1.5, "rate_per_meter": 4.0, "wastage_pct": 6.0}
			]
		}).insert()

		self.assertAlmostEqual(sheet.fabrics[0].total_cost, 6.36, places=2)
		self.assertAlmostEqual(sheet.total_fabric_cost, 6.36, places=2)

	def test_06_pre_costing_trims_cost_summation(self):
		"""Excel Rows 287-288: Sum all trim items and calculate total raw material cost."""
		sheet = frappe.get_doc({
			"doctype": "Pre Costing Sheet",
			"style": self.style.name,
			"order_quantity": 1000,
			"total_cm_cost": 2.50,
			"fabrics": [
				{"fabric_item": self.fabric_item, "consumption_meters": 1.0, "rate_per_meter": 5.0, "wastage_pct": 5.0}
			],
			"trims": [
				{"item_type": "Button", "trim_name": "Pearl 16L Buttons", "consumption": 4.0, "rate": 0.05},  # 0.20
				{"item_type": "Sewing Thread", "trim_name": "Spun Poly Thread", "consumption": 1.0, "rate": 0.15},  # 0.15
				{"item_type": "Label", "trim_name": "Woven Main Label", "consumption": 1.0, "rate": 0.10},  # 0.10
				{"item_type": "Polybag", "trim_name": "Self-Adhesive Polybag", "consumption": 1.0, "rate": 0.08}  # 0.08
			]
		}).insert()

		# Total Trims = 0.20 + 0.15 + 0.10 + 0.08 = 0.53
		self.assertAlmostEqual(sheet.total_trim_cost, 0.53, places=2)
		# Fabric: 1.0 * 5.0 * 1.05 = 5.25
		self.assertAlmostEqual(sheet.total_fabric_cost, 5.25, places=2)
		# Total Raw Material = 5.25 + 0.53 = 5.78
		self.assertAlmostEqual(sheet.total_material_cost, 5.78, places=2)

	def test_07_pre_costing_fob_price_with_overhead_and_margin(self):
		"""Excel Rows 289-290: Calculate total garment cost, profit amount, and final quoted FOB price."""
		# Direct: Material $6.00 + CM $2.00 + Wash $0.50 = $8.50
		# Overhead 10%: $8.50 * 0.10 = $0.85 -> Total Cost = $9.35
		# Profit Margin: 15% -> Quoted FOB = 9.35 / (1 - 0.15) = 9.35 / 0.85 = $11.00
		# Profit Amount = 11.00 - 9.35 = $1.65
		sheet = frappe.get_doc({
			"doctype": "Pre Costing Sheet",
			"style": self.style.name,
			"order_quantity": 2000,
			"total_cm_cost": 2.00,
			"wash_print_cost": 0.50,
			"factory_overhead_pct": 10.0,
			"margin_pct": 15.0,
			"fabrics": [
				{"fabric_item": self.fabric_item, "consumption_meters": 1.2, "rate_per_meter": 4.7619, "wastage_pct": 5.0}  # ~6.00
			]
		}).insert()

		self.assertAlmostEqual(sheet.overhead_amount, 0.85, places=2)
		self.assertAlmostEqual(sheet.fob_price, 11.00, places=2)
		self.assertAlmostEqual(sheet.profit_amount, 1.65, places=2)

	def test_08_pre_costing_locks_on_submit(self):
		"""Excel Row 291: Write code to set status to Approved and lock cost sheet on submit."""
		sheet = frappe.get_doc({
			"doctype": "Pre Costing Sheet",
			"style": self.style.name,
			"order_quantity": 1000,
			"total_cm_cost": 1.80,
			"margin_pct": 20.0,
			"fabrics": [
				{"fabric_item": self.fabric_item, "consumption_meters": 1.0, "rate_per_meter": 4.0, "wastage_pct": 5.0}
			]
		}).insert()

		self.assertEqual(sheet.status, "Draft")
		sheet.submit()
		self.assertEqual(sheet.docstatus, 1)
		self.assertEqual(sheet.status, "Approved")

	def test_09_order_budget_margin_hard_gate_blocks_low_profit(self):
		"""Excel Rows 292-293: Hard Gate blocks saving if gross profit margin is below threshold (e.g. 15%)."""
		# Order Value = $10,000, Total Budget = $9,000 -> Margin = $1,000 (10.0% < 15.0%) -> BLOCKED
		bad_budget = frappe.get_doc({
			"doctype": "Order Budget",
			"style": self.style.name,
			"order_quantity": 1000,
			"total_order_value": 10000.0,
			"budgeted_fabric_cost": 5000.0,
			"budgeted_trim_cost": 2000.0,
			"budgeted_cm_cost": 2000.0,  # Total budget = 9000, Margin = 10%
			"minimum_margin_threshold": 15.0
		})
		with self.assertRaises(frappe.ValidationError):
			bad_budget.insert()

	def test_10_order_budget_locks_against_sales_order_on_submit(self):
		"""Excel Rows 292, 294: Valid margin passes and locks budget against Sales Order on submit."""
		# Create test ERPNext Sales Order
		company = frappe.db.get_single_value("Global Defaults", "default_company") or frappe.get_all("Company")[0].name
		so = frappe.get_doc({
			"doctype": "Sales Order",
			"customer": self.customer,
			"company": company,
			"delivery_date": add_days(today(), 30),
			"items": [
				{
					"item_code": self.fabric_item,
					"qty": 1000,
					"rate": 15.0,  # Total Value = 15,000
					"delivery_date": add_days(today(), 30)
				}
			]
		}).insert(ignore_permissions=True)
		so.submit()

		# Order Value $15,000, Budget = $12,000 -> Margin = $3,000 (20.0% >= 15.0%) -> PASS
		budget = frappe.get_doc({
			"doctype": "Order Budget",
			"style": self.style.name,
			"sales_order": so.name,
			"total_order_value": 15000.0,
			"budgeted_fabric_cost": 7000.0,
			"budgeted_trim_cost": 2500.0,
			"budgeted_cm_cost": 2500.0,
			"minimum_margin_threshold": 15.0
		}).insert()

		self.assertEqual(flt(budget.total_budget), 12000.0)
		self.assertEqual(flt(budget.gross_profit_amount), 3000.0)
		self.assertEqual(flt(budget.gross_profit_margin_pct), 20.0)

		# Submit locks budget against Sales Order
		budget.submit()
		self.assertEqual(budget.docstatus, 1)
		self.assertEqual(budget.status, "Locked against Sales Order")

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
