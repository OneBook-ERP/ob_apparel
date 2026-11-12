# Copyright (c) 2026, OneBook and Contributors
# See license.txt

import subprocess
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, today
from ob_apparel.stock_utils import create_stock_entry

class TestMultiStageDyeingStock(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.setup_company_and_warehouses()
		self.setup_items_and_recipes()

	def setup_company_and_warehouses(self):
		"""Set up isolated test company and warehouses for deterministic stock ledger testing."""
		self.company = "Test Dyeing Company"
		if not frappe.db.exists("Company", self.company):
			comp = frappe.get_doc({
				"doctype": "Company",
				"company_name": self.company,
				"abbr": "TDC",
				"default_currency": "INR",
				"country": "India"
			})
			comp.insert(ignore_permissions=True)

		# Ensure warehouses
		for wh_name in ["Stores - TDC", "Work In Progress - TDC", "Finished Goods - TDC", "Waste - TDC"]:
			if not frappe.db.exists("Warehouse", wh_name):
				wh = frappe.get_doc({
					"doctype": "Warehouse",
					"warehouse_name": wh_name.replace(" - TDC", ""),
					"company": self.company
				})
				wh.insert(ignore_permissions=True)

		self.wh_stores = "Stores - TDC"
		self.wh_wip = "Work In Progress - TDC"
		self.wh_fg = "Finished Goods - TDC"
		self.wh_waste = "Waste - TDC"

	def setup_items_and_recipes(self):
		"""Ensure items across Fibre, Yarn, Fabric, Garment, and Chemicals exist."""
		# Standard shade
		if not frappe.db.exists("Shade Master", "SHD-NAVY-MSD"):
			frappe.get_doc({
				"doctype": "Shade Master",
				"shade_code": "SHD-NAVY-MSD",
				"shade_name": "Navy Multi Stage",
				"color_family": "Navy"
			}).insert(ignore_permissions=True)

		# Items
		items_data = [
			("FIBRE-RAW-COTTON", "Raw Cotton Fibre", "Kg", 120.0),
			("FIBRE-DYED-COTTON", "Dyed Cotton Fibre", "Kg", 150.0),
			("YARN-GREY-30S", "Grey Yarn 30s Carded", "Kg", 250.0),
			("YARN-DYED-30S", "Dyed Yarn 30s Navy", "Kg", 320.0),
			("FAB-GREIGE-SJ", "Greige Single Jersey Fabric", "Kg", 400.0),
			("FAB-DYED-SJ", "Dyed Single Jersey Fabric", "Kg", 480.0),
			("GMT-GREIGE-TEE", "Greige Cotton Crew T-Shirt", "Nos", 150.0),
			("GMT-DYED-TEE", "Dyed Cotton Crew T-Shirt", "Nos", 220.0),
			("CHEM-DYE-A", "Dye Chemical Reactive Blue", "Kg", 500.0),
			("CHEM-AUX-B", "Auxiliary Glauber Salt", "Kg", 30.0),
		]

		for code, name, uom, val_rate in items_data:
			if not frappe.db.exists("Item", code):
				frappe.get_doc({
					"doctype": "Item",
					"item_code": code,
					"item_name": name,
					"item_group": "Raw Material" if "CHEM" in code or "FIBRE" in code else "Products",
					"stock_uom": uom,
					"is_stock_item": 1,
					"valuation_rate": val_rate
				}).insert(ignore_permissions=True)

		# Dyeing Recipe
		if not frappe.db.exists("Dyeing Recipe", "REC-MSD-NAVY"):
			frappe.get_doc({
				"doctype": "Dyeing Recipe",
				"recipe_code": "REC-MSD-NAVY",
				"recipe_name": "Multi-Stage Navy Recipe",
				"target_shade": "SHD-NAVY-MSD",
				"liquor_ratio": "1:8",
				"items": [
					{"item_code": "CHEM-DYE-A", "ingredient_category": "Dyestuff", "concentration_type": "% owf", "concentration_value": 2.0},
					{"item_code": "CHEM-AUX-B", "ingredient_category": "Salt", "concentration_type": "% owf", "concentration_value": 1.0}
				]
			}).insert(ignore_permissions=True)

		# Approved Lab Dip
		ldip_name = frappe.db.get_value("Lab Dip", {"shade_name": "SHD-NAVY-MSD", "approval_status": "Approved"}, "name")
		if not ldip_name:
			ldip = frappe.get_doc({
				"doctype": "Lab Dip",
				"shade_name": "SHD-NAVY-MSD",
				"fabric_type": "SJ",
				"recipe": "REC-MSD-NAVY",
				"target_l": 20.0,
				"target_a": 1.0,
				"target_b": -10.0,
				"measured_l": 20.1,
				"measured_a": 1.1,
				"measured_b": -9.9,
				"approval_status": "Approved"
			})
			ldip.insert(ignore_permissions=True)
			ldip.submit()
			self.lab_dip = ldip.name
		else:
			self.lab_dip = ldip_name

	def test_01_fibre_dyeing_with_chemical_consumption_and_stock_posting(self):
		"""
		Phase 1: Fibre Dyeing
		Input: 100 kg Raw Cotton Fibre + 2 kg Dye A + 1 kg Aux B
		Output: 98 kg Dyed Cotton Fibre + 2 kg Process Loss
		Asserts:
		- Fibre reduced from 500 to 400 kg
		- Chemical A reduced from 25 to 23 kg
		- Aux B reduced from 10 to 9 kg
		- Dyed Fibre increased to 98 kg
		- Standard ERPNext Stock Entry linked and verified
		"""
		# 1. Provide Initial Opening Stock via standard core Stock Entry
		create_stock_entry(
			stock_entry_type="Material Receipt",
			items=[
				{"item_code": "FIBRE-RAW-COTTON", "qty": 500.0, "t_warehouse": self.wh_stores, "basic_rate": 120.0},
				{"item_code": "CHEM-DYE-A", "qty": 25.0, "t_warehouse": self.wh_stores, "basic_rate": 500.0},
				{"item_code": "CHEM-AUX-B", "qty": 10.0, "t_warehouse": self.wh_stores, "basic_rate": 30.0},
			],
			company=self.company,
			posting_date=today(),
			remarks="Opening Stock for Fibre Dyeing Test"
		)

		initial_raw = frappe.db.get_value("Bin", {"item_code": "FIBRE-RAW-COTTON", "warehouse": self.wh_stores}, "actual_qty") or 0.0
		initial_dye = frappe.db.get_value("Bin", {"item_code": "CHEM-DYE-A", "warehouse": self.wh_stores}, "actual_qty") or 0.0
		initial_aux = frappe.db.get_value("Bin", {"item_code": "CHEM-AUX-B", "warehouse": self.wh_stores}, "actual_qty") or 0.0

		# 2. Create and Submit Dye Lot for Fibre Dyeing
		dye_lot = frappe.get_doc({
			"doctype": "Dye Lot",
			"dyeing_stage": "Fibre",
			"manufacturing_division": "Phase 1: Fibre to Yarn",
			"dyeing_method": "Exhaust Dyeing",
			"processing_type": "In-house",
			"chemicals_supplied_by": "Company",
			"recipe": "REC-MSD-NAVY",
			"lab_dip": self.lab_dip,
			"input_item": "FIBRE-RAW-COTTON",
			"input_lot": "FLOT-TEST-001",
			"input_qty": 100.0,
			"source_warehouse": self.wh_stores,
			"output_item": "FIBRE-DYED-COTTON",
			"output_lot": "FLOT-TEST-DYED-001",
			"output_qty": 98.0,
			"target_warehouse": self.wh_fg,
			"liquor_ratio_numeric": 8.0,
			"chemicals": [
				{"item_code": "CHEM-DYE-A", "required_qty": 2.0, "consumed_qty": 2.0, "warehouse": self.wh_stores},
				{"item_code": "CHEM-AUX-B", "required_qty": 1.0, "consumed_qty": 1.0, "warehouse": self.wh_stores},
			]
		})
		dye_lot.insert(ignore_permissions=True)
		self.assertEqual(flt(dye_lot.process_loss_kg), 2.0)
		dye_lot.submit()

		# Verify linked Stock Entry was created
		self.assertTrue(bool(dye_lot.stock_entry))
		se = frappe.get_doc("Stock Entry", dye_lot.stock_entry)
		self.assertEqual(se.docstatus, 1)
		self.assertEqual(se.stock_entry_type, "Manufacture")

		# Verify Inventory Deductions and Additions
		final_raw = frappe.db.get_value("Bin", {"item_code": "FIBRE-RAW-COTTON", "warehouse": self.wh_stores}, "actual_qty")
		final_dye = frappe.db.get_value("Bin", {"item_code": "CHEM-DYE-A", "warehouse": self.wh_stores}, "actual_qty")
		final_aux = frappe.db.get_value("Bin", {"item_code": "CHEM-AUX-B", "warehouse": self.wh_stores}, "actual_qty")
		final_dyed_fibre = frappe.db.get_value("Bin", {"item_code": "FIBRE-DYED-COTTON", "warehouse": self.wh_fg}, "actual_qty")

		self.assertEqual(flt(final_raw), flt(initial_raw) - 100.0)
		self.assertEqual(flt(final_dye), flt(initial_dye) - 2.0)
		self.assertEqual(flt(final_aux), flt(initial_aux) - 1.0)
		self.assertEqual(flt(final_dyed_fibre), 98.0)

	def test_02_yarn_package_dyeing_flow(self):
		"""
		Phase 2: Yarn Dyeing
		Input: 80 kg Grey Yarn + 1.6 kg Dye A + 0.8 kg Aux B
		Output: 78.5 kg Dyed Yarn Lot
		"""
		create_stock_entry(
			stock_entry_type="Material Receipt",
			items=[
				{"item_code": "YARN-GREY-30S", "qty": 200.0, "t_warehouse": self.wh_stores, "basic_rate": 250.0},
				{"item_code": "CHEM-DYE-A", "qty": 20.0, "t_warehouse": self.wh_stores, "basic_rate": 500.0},
				{"item_code": "CHEM-AUX-B", "qty": 20.0, "t_warehouse": self.wh_stores, "basic_rate": 30.0},
			],
			company=self.company,
			posting_date=today()
		)

		initial_grey = frappe.db.get_value("Bin", {"item_code": "YARN-GREY-30S", "warehouse": self.wh_stores}, "actual_qty") or 0.0

		dye_lot = frappe.get_doc({
			"doctype": "Dye Lot",
			"dyeing_stage": "Yarn",
			"manufacturing_division": "Phase 1: Fibre to Yarn",
			"dyeing_method": "Yarn Package Dyeing",
			"processing_type": "In-house",
			"chemicals_supplied_by": "Company",
			"recipe": "REC-MSD-NAVY",
			"lab_dip": self.lab_dip,
			"input_item": "YARN-GREY-30S",
			"input_lot": "YRN-LOT-GREY-01",
			"input_qty": 80.0,
			"source_warehouse": self.wh_stores,
			"output_item": "YARN-DYED-30S",
			"output_lot": "YRN-LOT-DYED-01",
			"output_qty": 78.5,
			"target_warehouse": self.wh_fg,
			"liquor_ratio_numeric": 8.0,
			"chemicals": [
				{"item_code": "CHEM-DYE-A", "required_qty": 1.6, "consumed_qty": 1.6, "warehouse": self.wh_stores},
				{"item_code": "CHEM-AUX-B", "required_qty": 0.8, "consumed_qty": 0.8, "warehouse": self.wh_stores},
			]
		})
		dye_lot.insert(ignore_permissions=True)
		self.assertAlmostEqual(flt(dye_lot.process_loss_kg), 1.5, places=2)
		dye_lot.submit()

		final_grey = frappe.db.get_value("Bin", {"item_code": "YARN-GREY-30S", "warehouse": self.wh_stores}, "actual_qty")
		final_dyed = frappe.db.get_value("Bin", {"item_code": "YARN-DYED-30S", "warehouse": self.wh_fg}, "actual_qty")

		self.assertEqual(flt(final_grey), flt(initial_grey) - 80.0)
		self.assertEqual(flt(final_dyed), 78.5)

	def test_03_fabric_dyeing_transformation(self):
		"""
		Phase 2: Fabric Dyeing
		Input: 150 kg Greige Single Jersey
		Output: 147.0 kg Dyed Fabric + 3.0 kg Loss
		"""
		create_stock_entry(
			stock_entry_type="Material Receipt",
			items=[
				{"item_code": "FAB-GREIGE-SJ", "qty": 300.0, "t_warehouse": self.wh_stores, "basic_rate": 400.0},
				{"item_code": "CHEM-DYE-A", "qty": 20.0, "t_warehouse": self.wh_stores, "basic_rate": 500.0},
				{"item_code": "CHEM-AUX-B", "qty": 20.0, "t_warehouse": self.wh_stores, "basic_rate": 30.0},
			],
			company=self.company,
			posting_date=today()
		)

		initial_greige = frappe.db.get_value("Bin", {"item_code": "FAB-GREIGE-SJ", "warehouse": self.wh_stores}, "actual_qty") or 0.0

		dye_lot = frappe.get_doc({
			"doctype": "Dye Lot",
			"dyeing_stage": "Fabric",
			"manufacturing_division": "Phase 2: Yarn to Fabric",
			"dyeing_method": "Exhaust Dyeing",
			"processing_type": "In-house",
			"chemicals_supplied_by": "Company",
			"recipe": "REC-MSD-NAVY",
			"lab_dip": self.lab_dip,
			"input_item": "FAB-GREIGE-SJ",
			"input_lot": "FBR-ROLL-001",
			"input_qty": 150.0,
			"source_warehouse": self.wh_stores,
			"output_item": "FAB-DYED-SJ",
			"output_lot": "FBR-ROLL-DYED-001",
			"output_qty": 147.0,
			"target_warehouse": self.wh_fg,
			"liquor_ratio_numeric": 8.0,
			"chemicals": [
				{"item_code": "CHEM-DYE-A", "required_qty": 3.0, "consumed_qty": 3.0, "warehouse": self.wh_stores},
				{"item_code": "CHEM-AUX-B", "required_qty": 1.5, "consumed_qty": 1.5, "warehouse": self.wh_stores},
			]
		})
		dye_lot.insert(ignore_permissions=True)
		self.assertEqual(flt(dye_lot.process_loss_kg), 3.0)
		dye_lot.submit()

		final_greige = frappe.db.get_value("Bin", {"item_code": "FAB-GREIGE-SJ", "warehouse": self.wh_stores}, "actual_qty")
		final_dyed_fab = frappe.db.get_value("Bin", {"item_code": "FAB-DYED-SJ", "warehouse": self.wh_fg}, "actual_qty")

		self.assertEqual(flt(final_greige), flt(initial_greige) - 150.0)
		self.assertEqual(flt(final_dyed_fab), 147.0)

	def test_04_garment_dyeing_after_sewing(self):
		"""
		Phase 3: Garment Dyeing
		Input: 50 Nos Greige Crew Tee
		Output: 49 Nos Dyed Crew Tee (1 QC reject)
		"""
		create_stock_entry(
			stock_entry_type="Material Receipt",
			items=[
				{"item_code": "GMT-GREIGE-TEE", "qty": 100.0, "t_warehouse": self.wh_stores, "basic_rate": 150.0},
				{"item_code": "CHEM-DYE-A", "qty": 10.0, "t_warehouse": self.wh_stores, "basic_rate": 500.0},
				{"item_code": "CHEM-AUX-B", "qty": 10.0, "t_warehouse": self.wh_stores, "basic_rate": 30.0},
			],
			company=self.company,
			posting_date=today()
		)

		initial_gmt = frappe.db.get_value("Bin", {"item_code": "GMT-GREIGE-TEE", "warehouse": self.wh_stores}, "actual_qty") or 0.0

		dye_lot = frappe.get_doc({
			"doctype": "Dye Lot",
			"dyeing_stage": "Garment",
			"manufacturing_division": "Phase 3: Garments & Export",
			"dyeing_method": "Garment Paddle Dyeing",
			"processing_type": "In-house",
			"chemicals_supplied_by": "Company",
			"recipe": "REC-MSD-NAVY",
			"lab_dip": self.lab_dip,
			"input_item": "GMT-GREIGE-TEE",
			"input_lot": "GMT-LOT-001",
			"input_qty": 50.0,
			"source_warehouse": self.wh_stores,
			"output_item": "GMT-DYED-TEE",
			"output_lot": "GMT-LOT-DYED-001",
			"output_qty": 49.0,
			"target_warehouse": self.wh_fg,
			"liquor_ratio_numeric": 8.0,
			"chemicals": [
				{"item_code": "CHEM-DYE-A", "required_qty": 1.0, "consumed_qty": 1.0, "warehouse": self.wh_stores},
				{"item_code": "CHEM-AUX-B", "required_qty": 0.5, "consumed_qty": 0.5, "warehouse": self.wh_stores},
			]
		})
		dye_lot.insert(ignore_permissions=True)
		dye_lot.submit()

		final_gmt = frappe.db.get_value("Bin", {"item_code": "GMT-GREIGE-TEE", "warehouse": self.wh_stores}, "actual_qty")
		final_dyed_gmt = frappe.db.get_value("Bin", {"item_code": "GMT-DYED-TEE", "warehouse": self.wh_fg}, "actual_qty")

		self.assertEqual(flt(final_gmt), flt(initial_gmt) - 50.0)
		self.assertEqual(flt(final_dyed_gmt), 49.0)

	def test_05_subcontractor_dyeing_does_not_consume_company_chemicals(self):
		"""
		Outsourced Dyeing Specification:
		When processing_type = 'Subcontractor' and chemicals_supplied_by = 'Subcontractor':
		- Company input material is deducted.
		- Accepted dyed output is received into warehouse.
		- Crucial: Company chemical stock MUST NOT be deducted!
		"""
		create_stock_entry(
			stock_entry_type="Material Receipt",
			items=[
				{"item_code": "FAB-GREIGE-SJ", "qty": 100.0, "t_warehouse": self.wh_stores, "basic_rate": 400.0},
				{"item_code": "CHEM-DYE-A", "qty": 50.0, "t_warehouse": self.wh_stores, "basic_rate": 500.0},
			],
			company=self.company,
			posting_date=today()
		)

		initial_dye = frappe.db.get_value("Bin", {"item_code": "CHEM-DYE-A", "warehouse": self.wh_stores}, "actual_qty")

		dye_lot = frappe.get_doc({
			"doctype": "Dye Lot",
			"dyeing_stage": "Fabric",
			"manufacturing_division": "Phase 2: Yarn to Fabric",
			"processing_type": "Subcontractor",
			"chemicals_supplied_by": "Subcontractor",
			"recipe": "REC-MSD-NAVY",
			"lab_dip": self.lab_dip,
			"input_item": "FAB-GREIGE-SJ",
			"input_qty": 50.0,
			"source_warehouse": self.wh_stores,
			"output_item": "FAB-DYED-SJ",
			"output_qty": 49.0,
			"target_warehouse": self.wh_fg,
			"liquor_ratio_numeric": 8.0,
			"chemicals": [
				{"item_code": "CHEM-DYE-A", "required_qty": 1.0, "consumed_qty": 1.0, "warehouse": self.wh_stores}
			]
		})
		dye_lot.insert(ignore_permissions=True)
		dye_lot.submit()

		final_dye = frappe.db.get_value("Bin", {"item_code": "CHEM-DYE-A", "warehouse": self.wh_stores}, "actual_qty")
		# Company chemical stock MUST remain 100% unchanged!
		self.assertEqual(flt(final_dye), flt(initial_dye))

	def test_06_cancellation_and_stock_rollback(self):
		"""Verify that cancelling a Dye Lot rolls back the Stock Entry and reverses inventory."""
		create_stock_entry(
			stock_entry_type="Material Receipt",
			items=[
				{"item_code": "FIBRE-RAW-COTTON", "qty": 100.0, "t_warehouse": self.wh_stores, "basic_rate": 120.0},
				{"item_code": "CHEM-DYE-A", "qty": 10.0, "t_warehouse": self.wh_stores, "basic_rate": 500.0},
			],
			company=self.company,
			posting_date=today()
		)

		before_raw = frappe.db.get_value("Bin", {"item_code": "FIBRE-RAW-COTTON", "warehouse": self.wh_stores}, "actual_qty")

		dye_lot = frappe.get_doc({
			"doctype": "Dye Lot",
			"dyeing_stage": "Fibre",
			"recipe": "REC-MSD-NAVY",
			"lab_dip": self.lab_dip,
			"input_item": "FIBRE-RAW-COTTON",
			"input_qty": 50.0,
			"source_warehouse": self.wh_stores,
			"output_item": "FIBRE-DYED-COTTON",
			"output_qty": 49.0,
			"target_warehouse": self.wh_fg,
			"liquor_ratio_numeric": 8.0,
		})
		dye_lot.insert(ignore_permissions=True)
		dye_lot.submit()

		se_name = dye_lot.stock_entry
		self.assertTrue(bool(se_name))

		# Cancel Dye Lot
		dye_lot.cancel()
		self.assertEqual(dye_lot.status, "Cancelled")
		self.assertIsNone(dye_lot.stock_entry)

		# Verify linked Stock Entry was cancelled
		se_docstatus = frappe.db.get_value("Stock Entry", se_name, "docstatus")
		self.assertEqual(se_docstatus, 2)

		# Verify inventory reversed to exactly before_raw
		after_raw = frappe.db.get_value("Bin", {"item_code": "FIBRE-RAW-COTTON", "warehouse": self.wh_stores}, "actual_qty")
		self.assertEqual(flt(after_raw), flt(before_raw))

	def test_07_gravitas_zero_core_integrity(self):
		"""DISCIPLINE GATE: Assert zero modifications to frappe or erpnext repositories."""
		for core_app in ["frappe", "erpnext"]:
			res = subprocess.run(
				["git", "status", "--porcelain"],
				cwd=f"/home/pavithran/frappe-bench/apps/{core_app}",
				capture_output=True,
				text=True,
				check=True
			)
			self.assertEqual(
				res.stdout.strip(), "",
				f"Gravitas Rule Violation: Uncommitted core changes found in apps/{core_app}:\n{res.stdout}"
			)

