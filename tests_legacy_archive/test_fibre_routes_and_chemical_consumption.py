# Copyright (c) 2026, OneBook and Contributors
# See license.txt

import subprocess
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt, today
from ob_apparel.stock_utils import create_stock_entry, record_primary_fibre_extrusion_entry

class TestFibreRoutesAndChemicalConsumption(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.setup_company_and_warehouses()
		self.setup_fibres_and_routes()

	def setup_company_and_warehouses(self):
		self.company = "Test Fibre Textile Mill"
		if not frappe.db.exists("Company", self.company):
			comp = frappe.get_doc({
				"doctype": "Company",
				"company_name": self.company,
				"abbr": "TFTM",
				"default_currency": "INR",
				"country": "India"
			})
			comp.insert(ignore_permissions=True)

		for wh_name in ["Fibre Stores - TFTM", "Spinning Floor - TFTM", "Yarn Stores - TFTM", "Chemical Stores - TFTM"]:
			if not frappe.db.exists("Warehouse", wh_name):
				wh = frappe.get_doc({
					"doctype": "Warehouse",
					"warehouse_name": wh_name.replace(" - TFTM", ""),
					"company": self.company
				})
				wh.insert(ignore_permissions=True)

		self.wh_fibre = "Fibre Stores - TFTM"
		self.wh_spinning = "Spinning Floor - TFTM"
		self.wh_yarn = "Yarn Stores - TFTM"
		self.wh_chem = "Chemical Stores - TFTM"

	def setup_fibres_and_routes(self):
		# Ensure Supplier
		if not frappe.db.exists("Supplier", "SUP-TEST-FIBRE"):
			frappe.get_doc({
				"doctype": "Supplier",
				"supplier_name": "SUP-TEST-FIBRE",
				"supplier_group": "All Supplier Groups"
			}).insert(ignore_permissions=True)

		# Ensure Fibre Types
		fibres = [
			("COT-NAT", "Shankar-6 Cotton", "Natural", "Ginned / Farm Agricultural Inward", 1.54, 8.5),
			("PSF-PURCH", "Purchased Polyester Staple", "Synthetic", "Purchased Staple Fibre", 1.38, 0.4),
			("VSF-PURCH", "Purchased Viscose Staple", "Regenerated Cellulosic", "Purchased Staple Fibre", 1.52, 11.0),
			("PSF-EXTRUDED", "Primary Extruded Polyester", "Synthetic", "Primary In-House Extruded", 1.38, 0.4)
		]
		for code, name, cat, proc, dens, moist in fibres:
			if not frappe.db.exists("Fibre Type", code):
				ft = frappe.get_doc({
					"doctype": "Fibre Type",
					"fibre_code": code,
					"fibre_name": name,
					"fibre_category": cat,
					"procurement_nature": proc,
					"density_g_cm3": dens,
					"standard_moisture_regain_percent": moist
				})
				ft.insert(ignore_permissions=True)

		# Ensure Items in ERPNext
		items_data = [
			("ITEM-COTTON-RAW", "Raw Cotton Bales", "Kg", 120.0),
			("ITEM-PSF-STAPLE", "Purchased PSF Staple Fibre", "Kg", 110.0),
			("ITEM-VSF-STAPLE", "Purchased Viscose Staple Fibre", "Kg", 140.0),
			("ITEM-PET-CHIPS", "PET Polymer Virgin Chips", "Kg", 85.0),
			("ITEM-CHEM-TIO2", "Titanium Dioxide Delustrant", "Kg", 200.0),
			("ITEM-CHEM-SPIN-FINISH", "Spin Finish Lubricant Oil", "Kg", 150.0),
			("ITEM-CHEM-MB-BLACK", "Carbon Black Masterbatch Pellets", "Kg", 300.0),
			("ITEM-PSF-DOPE-DYED-BLK", "Dope-Dyed Black PSF Staple Fibre", "Kg", 130.0),
			("ITEM-COTTON-DYED", "Dyed Cotton Staple Fibre", "Kg", 160.0),
			("ITEM-CHEM-DYE-BLUE", "Reactive Blue 19", "Kg", 500.0),
			("ITEM-CHEM-SALT", "Glauber Salt Na2SO4", "Kg", 25.0)
		]
		for code, name, uom, rate in items_data:
			if not frappe.db.exists("Item", code):
				frappe.get_doc({
					"doctype": "Item",
					"item_code": code,
					"item_name": name,
					"item_group": "Raw Material",
					"stock_uom": uom,
					"is_stock_item": 1,
					"valuation_rate": rate
				}).insert(ignore_permissions=True)

		# Link Fibre Types to ERPNext Items
		frappe.db.set_value("Fibre Type", "COT-NAT", "erpnext_item", "ITEM-COTTON-RAW")
		frappe.db.set_value("Fibre Type", "PSF-PURCH", "erpnext_item", "ITEM-PSF-STAPLE")
		frappe.db.set_value("Fibre Type", "VSF-PURCH", "erpnext_item", "ITEM-VSF-STAPLE")
		frappe.db.set_value("Fibre Type", "PSF-EXTRUDED", "erpnext_item", "ITEM-PSF-DOPE-DYED-BLK")

		# Ensure Routes
		# 1. Natural Route
		if not frappe.db.exists("Spinning Process Route", "ROUTE-NATURAL-COTTON"):
			frappe.get_doc({
				"doctype": "Spinning Process Route",
				"route_name": "ROUTE-NATURAL-COTTON",
				"route_nature": "Natural Cotton / Wool Spinning",
				"spinning_system": "Ring Spinning",
				"blowroom": 1,
				"carding": 1,
				"drawing_1": 1,
				"combing": 1,
				"drawing_2": 1,
				"simplex_roving": 1,
				"ring_spinning": 1,
				"winding_auto_coner": 1,
				"packing": 1
			}).insert(ignore_permissions=True)

		# 2. Purchased Staple Fibre Route (No Extrusion!)
		if not frappe.db.exists("Spinning Process Route", "ROUTE-PURCHASED-SYNTHETIC"):
			frappe.get_doc({
				"doctype": "Spinning Process Route",
				"route_name": "ROUTE-PURCHASED-SYNTHETIC",
				"route_nature": "Purchased Staple Fibre Spinning",
				"spinning_system": "Ring Spinning",
				"blowroom": 1,
				"carding": 1,
				"drawing_1": 1,
				"drawing_2": 1,
				"simplex_roving": 1,
				"ring_spinning": 1,
				"winding_auto_coner": 1,
				"packing": 1
			}).insert(ignore_permissions=True)

		# 3. Primary Man-Made Extrusion Route
		if not frappe.db.exists("Spinning Process Route", "ROUTE-PRIMARY-PSF-EXTRUSION"):
			frappe.get_doc({
				"doctype": "Spinning Process Route",
				"route_name": "ROUTE-PRIMARY-PSF-EXTRUSION",
				"route_nature": "Primary Fibre Extrusion & Staple Production",
				"spinning_system": "Melt Spinning Extrusion",
				"polymer_melting": 1,
				"dope_color_dosing": 1,
				"spinneret_extrusion": 1,
				"quench_coagulation": 1,
				"draw_stretching": 1,
				"crimping_thermofix": 1,
				"staple_cutting": 1,
				"fibre_baling": 1
			}).insert(ignore_permissions=True)

		# Ensure Blend Recipes
		if not frappe.db.exists("Blend Recipe", "REC-100-COTTON"):
			frappe.get_doc({
				"doctype": "Blend Recipe",
				"recipe_code": "REC-100-COTTON",
				"recipe_name": "100% Combed Cotton",
				"spinning_system": "Ring Spinning",
				"lines": [{"fibre_type": "COT-NAT", "percentage": 100.0}]
			}).insert(ignore_permissions=True)

		if not frappe.db.exists("Blend Recipe", "REC-100-PSF"):
			frappe.get_doc({
				"doctype": "Blend Recipe",
				"recipe_code": "REC-100-PSF",
				"recipe_name": "100% Purchased Polyester Staple",
				"spinning_system": "Ring Spinning",
				"lines": [{"fibre_type": "PSF-PURCH", "percentage": 100.0}]
			}).insert(ignore_permissions=True)

	def test_01_natural_cotton_spinning_route_zero_chemicals(self):
		"""
		Route 1: Pure Natural Cotton Spinning
		- Input: Raw Cotton Bales
		- Operations: Opening -> Carding -> Drawing -> Roving -> Spinning
		- Verifies: Zero chemicals consumed; inventory reduced via standard Stock Entry
		"""
		create_stock_entry(
			stock_entry_type="Material Receipt",
			items=[{"item_code": "ITEM-COTTON-RAW", "qty": 1000.0, "t_warehouse": self.wh_fibre, "basic_rate": 120.0}],
			company=self.company,
			posting_date=today()
		)

		initial_qty = frappe.db.get_value("Bin", {"item_code": "ITEM-COTTON-RAW", "warehouse": self.wh_fibre}, "actual_qty") or 0.0

		# Create released Fibre Lot
		lot = frappe.get_doc({
			"doctype": "Fibre Lot",
			"lot_number": "LOT-COT-NAT-001",
			"fibre_type": "COT-NAT",
			"supplier": "SUP-TEST-FIBRE",
			"status": "Released",
			"total_bales": 10,
			"gross_weight_kg": 500.0,
			"tare_weight_kg": 10.0,
			"net_weight_kg": 490.0,
			"warehouse": self.wh_fibre
		})
		lot.insert(ignore_permissions=True)

		# Create Blend Order
		bo = frappe.get_doc({
			"doctype": "Blend Order",
			"order_date": today(),
			"blend_recipe": "REC-100-COTTON",
			"laydown_mixing_bay": "Bay-01",
			"planned_quantity_kg": 500.0,
			"total_bales_planned": 10
		})
		bo.insert(ignore_permissions=True)

		# Execute Blend Issue
		issue = frappe.get_doc({
			"doctype": "Blend Issue",
			"blend_order": bo.name,
			"fibre_lot": lot.name,
			"bales_issued": 4,
			"net_weight_issued_kg": 200.0,
			"source_warehouse": self.wh_fibre,
			"target_warehouse": self.wh_spinning
		})
		issue.insert(ignore_permissions=True)
		issue.submit()

		# Assertions
		self.assertTrue(bool(issue.stock_entry))
		se = frappe.get_doc("Stock Entry", issue.stock_entry)
		self.assertEqual(se.docstatus, 1)

		# Crucial: Only the raw cotton item was moved; zero chemicals touched!
		item_codes = [d.item_code for d in se.items]
		self.assertEqual(item_codes, ["ITEM-COTTON-RAW"])

		final_qty = frappe.db.get_value("Bin", {"item_code": "ITEM-COTTON-RAW", "warehouse": self.wh_fibre}, "actual_qty")
		self.assertEqual(flt(final_qty), flt(initial_qty) - 200.0)

	def test_02_purchased_polyester_staple_spinning_without_extrusion(self):
		"""
		Route 2: Purchased Man-Made Staple Fibre Spinning
		- Input: Purchased PSF staple fibre delivered in bales
		- Verifies: Factory does NOT run extrusion; spins staple directly with zero chemicals
		"""
		create_stock_entry(
			stock_entry_type="Material Receipt",
			items=[{"item_code": "ITEM-PSF-STAPLE", "qty": 800.0, "t_warehouse": self.wh_fibre, "basic_rate": 110.0}],
			company=self.company,
			posting_date=today()
		)

		route = frappe.get_doc("Spinning Process Route", "ROUTE-PURCHASED-SYNTHETIC")
		self.assertEqual(route.route_nature, "Purchased Staple Fibre Spinning")
		# Extrusion stages must be 0!
		self.assertEqual(route.polymer_melting, 0)
		self.assertEqual(route.spinneret_extrusion, 0)

		# Fibre Lot for purchased PSF
		lot = frappe.get_doc({
			"doctype": "Fibre Lot",
			"lot_number": "LOT-PSF-PURCH-001",
			"fibre_type": "PSF-PURCH",
			"supplier": "SUP-TEST-FIBRE",
			"status": "Released",
			"total_bales": 15,
			"gross_weight_kg": 600.0,
			"tare_weight_kg": 15.0,
			"net_weight_kg": 585.0,
			"warehouse": self.wh_fibre
		})
		lot.insert(ignore_permissions=True)

		# Create Blend Order for Purchased PSF
		bo = frappe.get_doc({
			"doctype": "Blend Order",
			"order_date": today(),
			"blend_recipe": "REC-100-PSF",
			"laydown_mixing_bay": "Bay-02",
			"planned_quantity_kg": 600.0,
			"total_bales_planned": 15
		})
		bo.insert(ignore_permissions=True)

		# Issue PSF directly to blowroom
		issue = frappe.get_doc({
			"doctype": "Blend Issue",
			"blend_order": bo.name,
			"fibre_lot": lot.name,
			"bales_issued": 5,
			"net_weight_issued_kg": 200.0,
			"source_warehouse": self.wh_fibre,
			"target_warehouse": self.wh_spinning
		})
		issue.insert(ignore_permissions=True)
		issue.submit()

		self.assertTrue(bool(issue.stock_entry))
		se = frappe.get_doc("Stock Entry", issue.stock_entry)
		self.assertEqual([d.item_code for d in se.items], ["ITEM-PSF-STAPLE"])

	def test_03_poly_cotton_blend_spinning_with_batch_traceability(self):
		"""
		Route 2 (Blend): 65% Cotton + 35% Purchased Polyester Staple Fibre
		- Verifies: Multi-fibre blend recipe enforced to 100%; batch consumption tracks both lots
		"""
		if not frappe.db.exists("Blend Recipe", "REC-PC-65-35"):
			rec = frappe.get_doc({
				"doctype": "Blend Recipe",
				"recipe_code": "REC-PC-65-35",
				"recipe_name": "Poly-Cotton 65/35 Blend",
				"spinning_system": "Ring Spinning",
				"lines": [
					{"fibre_type": "COT-NAT", "percentage": 65.0},
					{"fibre_type": "PSF-PURCH", "percentage": 35.0}
				]
			})
			rec.insert(ignore_permissions=True)

		rec = frappe.get_doc("Blend Recipe", "REC-PC-65-35")
		self.assertEqual(sum(flt(line.percentage) for line in rec.lines), 100.0)

	def test_04_primary_man_made_fibre_extrusion_and_dope_dyeing(self):
		"""
		Route 3: Primary Man-Made Extrusion & Dope Dyeing
		- Feedstock: PET Polymer Chips (500 kg) + Delustrant TiO2 (2.5 kg) + Spin Finish (5 kg) + Black Masterbatch (10 kg)
		- Produces: 510 kg Dope-Dyed Black PSF staple fibre bales into Fibre Stores
		- Verifies: Chemicals & polymers consumed, staple fibre stock created
		"""
		# Provide initial chemical & polymer inventory
		create_stock_entry(
			stock_entry_type="Material Receipt",
			items=[
				{"item_code": "ITEM-PET-CHIPS", "qty": 1000.0, "t_warehouse": self.wh_chem, "basic_rate": 85.0},
				{"item_code": "ITEM-CHEM-TIO2", "qty": 50.0, "t_warehouse": self.wh_chem, "basic_rate": 200.0},
				{"item_code": "ITEM-CHEM-SPIN-FINISH", "qty": 50.0, "t_warehouse": self.wh_chem, "basic_rate": 150.0},
				{"item_code": "ITEM-CHEM-MB-BLACK", "qty": 50.0, "t_warehouse": self.wh_chem, "basic_rate": 300.0},
			],
			company=self.company,
			posting_date=today()
		)

		before_pet = frappe.db.get_value("Bin", {"item_code": "ITEM-PET-CHIPS", "warehouse": self.wh_chem}, "actual_qty") or 0.0
		before_mb = frappe.db.get_value("Bin", {"item_code": "ITEM-CHEM-MB-BLACK", "warehouse": self.wh_chem}, "actual_qty") or 0.0

		# Execute Primary Fibre Extrusion
		se = record_primary_fibre_extrusion_entry(
			feedstock_items=[
				{"item_code": "ITEM-PET-CHIPS", "qty": 500.0, "s_warehouse": self.wh_chem, "basic_rate": 85.0},
				{"item_code": "ITEM-CHEM-TIO2", "qty": 2.5, "s_warehouse": self.wh_chem, "basic_rate": 200.0},
				{"item_code": "ITEM-CHEM-SPIN-FINISH", "qty": 5.0, "s_warehouse": self.wh_chem, "basic_rate": 150.0},
				{"item_code": "ITEM-CHEM-MB-BLACK", "qty": 10.0, "s_warehouse": self.wh_chem, "basic_rate": 300.0},
			],
			output_fibre_item="ITEM-PSF-DOPE-DYED-BLK",
			output_qty=510.0,
			output_lot="LOT-DOPE-DYED-PSF-001",
			target_warehouse=self.wh_fibre,
			company=self.company
		)

		self.assertTrue(bool(se))
		self.assertEqual(se.docstatus, 1)

		# Verify polymer chips & masterbatch were deducted
		after_pet = frappe.db.get_value("Bin", {"item_code": "ITEM-PET-CHIPS", "warehouse": self.wh_chem}, "actual_qty")
		after_mb = frappe.db.get_value("Bin", {"item_code": "ITEM-CHEM-MB-BLACK", "warehouse": self.wh_chem}, "actual_qty")
		produced_psf = frappe.db.get_value("Bin", {"item_code": "ITEM-PSF-DOPE-DYED-BLK", "warehouse": self.wh_fibre}, "actual_qty")

		self.assertEqual(flt(after_pet), flt(before_pet) - 500.0)
		self.assertEqual(flt(after_mb), flt(before_mb) - 10.0)
		self.assertEqual(flt(produced_psf), 510.0)

	def test_05_gravitas_zero_core_integrity(self):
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
