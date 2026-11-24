# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import unittest
import subprocess
import frappe
from frappe.utils import today, flt
from ob_apparel.utils.conversions import (
	calculate_dye_chemical_dispense_qty,
	calculate_dyeing_batch_liquor_volume,
	calculate_dyeing_batch_yield,
	validate_dyeing_stage_sequence
)


class TestTM04DyeingAndWetProcessing(unittest.TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.rnd = frappe.generate_hash(length=6).upper()

		# Setup Customer
		cust = frappe.get_doc({
			"doctype": "Customer",
			"customer_name": f"Dye Customer {self.rnd}",
			"customer_group": "Commercial",
			"territory": "All Territories"
		}).insert(ignore_permissions=True)
		self.customer = cust.name

		# Setup Shade Master
		self.shade_code = f"SHADE-{self.rnd}"
		if not frappe.db.exists("Shade Master", self.shade_code):
			shade = frappe.get_doc({
				"doctype": "Shade Master",
				"shade_code": self.shade_code,
				"shade_name": "Royal Navy Blue",
				"color_family": "Blue"
			}).insert()
			self.shade = shade.name
		else:
			self.shade = self.shade_code

		# Setup Fabric Type
		self.fabric_type_code = f"FT-{self.rnd}"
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
		self.fabric_item_code = f"FAB-ITEM-{self.rnd}"
		if not frappe.db.exists("Item", self.fabric_item_code):
			fitem = frappe.get_doc({
				"doctype": "Item",
				"item_code": self.fabric_item_code,
				"item_name": "Greige Single Jersey",
				"item_group": "Raw Material",
				"gst_hsn_code": "600622",
				"stock_uom": "Kg"
			}).insert(ignore_permissions=True)
			self.fabric_item = fitem.name
		else:
			self.fabric_item = self.fabric_item_code

		# Setup Machine Master
		self.machine_code = f"MC-SOFTFLOW-{self.rnd}"
		if not frappe.db.exists("Machine Master", self.machine_code):
			mc = frappe.get_doc({
				"doctype": "Machine Master",
				"machine_code": self.machine_code,
				"machine_name": "Soft-Flow Dyeing Machine 01",
				"department": "Dyeing",
				"machine_type": "Soft Flow Dyeing",
				"capacity_kg_per_hour": 500.0,
				"status": "Running"
			}).insert()
			self.machine = mc.name
		else:
			self.machine = self.machine_code

		# Setup Chemical Item
		self.chem_code = f"CHEM-DYE-{self.rnd}"
		if not frappe.db.exists("Item", self.chem_code):
			item = frappe.get_doc({
				"doctype": "Item",
				"item_code": self.chem_code,
				"item_name": "Reactive Blue 19",
				"item_group": "Raw Material",
				"gst_hsn_code": "600622",
				"stock_uom": "Kg"
			}).insert(ignore_permissions=True)
			self.chem_item = item.name
		else:
			self.chem_item = self.chem_code

		# Setup Auxiliary Chemical Item
		self.aux_code = f"CHEM-GLAUBER-{self.rnd}"
		if not frappe.db.exists("Item", self.aux_code):
			aux = frappe.get_doc({
				"doctype": "Item",
				"item_code": self.aux_code,
				"item_name": "Glauber Salt",
				"item_group": "Raw Material",
				"gst_hsn_code": "600622",
				"stock_uom": "Kg"
			}).insert(ignore_permissions=True)
			self.aux_item = aux.name
		else:
			self.aux_item = self.aux_code

		# Setup Approved Dyeing Recipe
		self.recipe = frappe.get_doc({
			"doctype": "Dyeing Recipe",
			"recipe_code": f"RCP-{self.rnd}",
			"recipe_name": "Navy Blue 100% Cotton",
			"target_shade": self.shade,
			"customer": self.customer,
			"fabric_type": self.fabric_type,
			"process_type": "Exhaust Dyeing",
			"liquor_ratio": "1:8",
			"target_ph": 5.5,
			"status": "Approved",
			"items": [
				{
					"item_code": self.chem_item,
					"ingredient_category": "Dyestuff",
					"concentration_type": "% owf",
					"concentration_value": 2.5
				},
				{
					"item_code": self.aux_item,
					"ingredient_category": "Salt",
					"concentration_type": "g/l",
					"concentration_value": 50.0
				}
			]
		}).insert()

	def _create_fabric_roll(self, suffix, net_wt=100.0, gross_wt=102.0):
		barcode = f"ROLL-DYE-{self.rnd}-{suffix}"
		if frappe.db.exists("Fabric Roll", barcode):
			frappe.delete_doc("Fabric Roll", barcode, force=1)

		roll = frappe.get_doc({
			"doctype": "Fabric Roll",
			"roll_barcode": barcode,
			"fabric_item": self.fabric_item,
			"fabric_type": self.fabric_type,
			"length_meters": 250.0,
			"net_weight_kg": net_wt,
			"gross_weight_kg": gross_wt,
			"gsm": 180.0,
			"width_inches": 60.0,
			"status": "Available"
		}).insert()
		return roll

	def test_01_dyeing_recipe_creation_and_status(self):
		"""Excel Rows 198-200: Recipe created with shade, customer, liquor ratio, and chemical dosage."""
		self.assertEqual(self.recipe.status, "Approved")
		self.assertEqual(self.recipe.liquor_ratio_numeric, 8.0)
		self.assertEqual(len(self.recipe.items), 2)

	def test_02_batch_card_rejects_unapproved_recipe(self):
		"""Excel Row 202: Only approved shade recipes can be picked in production batches."""
		trial_recipe = frappe.get_doc({
			"doctype": "Dyeing Recipe",
			"recipe_code": f"RCP-TRIAL-{self.rnd}",
			"recipe_name": "Trial Shade",
			"target_shade": self.shade,
			"status": "Trial",
			"liquor_ratio": "1:8",
			"items": [{
				"item_code": self.chem_item,
				"ingredient_category": "Dyestuff",
				"concentration_type": "% owf",
				"concentration_value": 1.0
			}]
		}).insert()

		r1 = self._create_fabric_roll("U1", 100.0)
		batch = frappe.get_doc({
			"doctype": "Dyeing Batch Card",
			"dyeing_machine": self.machine,
			"recipe": trial_recipe.name,
			"rolls": [{"fabric_roll": r1.name, "net_weight_kg": 100.0}]
		})
		with self.assertRaises(frappe.ValidationError):
			batch.insert()

	def test_03_batch_card_calculates_load_weight_and_bath_volume(self):
		"""Excel Rows 202-203: Auto-calculate total batch load weight and bath liquor volume (L)."""
		r1 = self._create_fabric_roll("W1", 120.0)
		r2 = self._create_fabric_roll("W2", 130.0)

		batch = frappe.get_doc({
			"doctype": "Dyeing Batch Card",
			"dyeing_machine": self.machine,
			"recipe": self.recipe.name,
			"liquor_ratio": "1:8",
			"rolls": [
				{"fabric_roll": r1.name, "net_weight_kg": 120.0},
				{"fabric_roll": r2.name, "net_weight_kg": 130.0}
			]
		}).insert()

		self.assertEqual(batch.total_rolls, 2)
		self.assertEqual(batch.total_batch_weight_kg, 250.0)
		# 250 kg * 8.0 liquor ratio = 2000 Litres
		self.assertEqual(batch.total_water_litres, 2000.0)

	def test_04_batch_card_blocks_duplicate_rolls_and_double_allocation(self):
		"""Excel Row 204: Prevent roll double-allocation and duplicate rolls inside same batch."""
		r1 = self._create_fabric_roll("DUP1", 100.0)

		# Duplicate in same batch raises ValidationError
		dup_batch = frappe.get_doc({
			"doctype": "Dyeing Batch Card",
			"dyeing_machine": self.machine,
			"recipe": self.recipe.name,
			"rolls": [
				{"fabric_roll": r1.name, "net_weight_kg": 100.0},
				{"fabric_roll": r1.name, "net_weight_kg": 100.0}
			]
		})
		with self.assertRaises(frappe.ValidationError):
			dup_batch.insert()

		# Submitting active batch allocates roll r1
		active_batch = frappe.get_doc({
			"doctype": "Dyeing Batch Card",
			"dyeing_machine": self.machine,
			"recipe": self.recipe.name,
			"rolls": [{"fabric_roll": r1.name, "net_weight_kg": 100.0}]
		}).insert()
		active_batch.submit()

		# Second batch attempting to use r1 while active_batch is submitted is blocked
		second_batch = frappe.get_doc({
			"doctype": "Dyeing Batch Card",
			"dyeing_machine": self.machine,
			"recipe": self.recipe.name,
			"rolls": [{"fabric_roll": r1.name, "net_weight_kg": 100.0}]
		})
		with self.assertRaises(frappe.ValidationError):
			second_batch.insert()

	def test_05_chemical_issue_dispense_calculation_owf_and_gpl(self):
		"""Excel Row 206: Calculate required dyes and chemicals based on % owf and g/l formulas."""
		r1 = self._create_fabric_roll("CH1", 200.0)
		batch = frappe.get_doc({
			"doctype": "Dyeing Batch Card",
			"dyeing_machine": self.machine,
			"recipe": self.recipe.name,
			"liquor_ratio": "1:8",
			"rolls": [{"fabric_roll": r1.name, "net_weight_kg": 200.0}]
		}).insert()
		batch.submit()

		issue = frappe.get_doc({
			"doctype": "Dyeing Chemical Issue", # or Dye Chemical Issue
			"doctype": "Dye Chemical Issue",
			"dyeing_batch_card": batch.name,
			"dispense_date": today()
		}).insert()

		self.assertEqual(len(issue.items), 2)
		# Item 1: Reactive Dye 2.5% owf on 200kg batch = 5.0 kg
		dye_line = next(i for i in issue.items if i.item_code == self.chem_item)
		self.assertEqual(dye_line.required_qty_kg, 5.0)

		# Item 2: Glauber Salt 50 g/l on 1600 L bath (200kg * 8) = 80.0 kg
		salt_line = next(i for i in issue.items if i.item_code == self.aux_item)
		self.assertEqual(salt_line.required_qty_kg, 80.0)
		self.assertEqual(issue.total_chemicals_kg, 85.0)

	def test_06_chemical_issue_scale_variance_tracking(self):
		"""Excel Row 207: Track scale variance between actual and required dispensed weights."""
		r1 = self._create_fabric_roll("VAR1", 100.0)
		batch = frappe.get_doc({
			"doctype": "Dyeing Batch Card",
			"dyeing_machine": self.machine,
			"recipe": self.recipe.name,
			"liquor_ratio": "1:8",
			"rolls": [{"fabric_roll": r1.name, "net_weight_kg": 100.0}]
		}).insert()
		batch.submit()

		# Required dye = 2.5kg. Dispense 2.55kg (+2% variance)
		issue = frappe.get_doc({
			"doctype": "Dye Chemical Issue",
			"dyeing_batch_card": batch.name,
			"dispense_date": today(),
			"items": [
				{
					"item_code": self.chem_item,
					"ingredient_category": "Dyestuff",
					"concentration_type": "% owf",
					"concentration_value": 2.5,
					"actual_dispensed_qty_kg": 2.55
				}
			]
		}).insert()

		self.assertEqual(issue.items[0].required_qty_kg, 2.5)
		self.assertEqual(issue.items[0].scale_variance_pct, 2.0)

	def test_07_process_entry_stage_sequence_enforcement(self):
		"""Excel Rows 210-212: Enforce stage sequence rules; prevent unloading before dyeing/washing."""
		r1 = self._create_fabric_roll("SEQ1", 100.0)
		batch = frappe.get_doc({
			"doctype": "Dyeing Batch Card",
			"dyeing_machine": self.machine,
			"recipe": self.recipe.name,
			"rolls": [{"fabric_roll": r1.name, "net_weight_kg": 100.0}]
		}).insert()
		batch.submit()

		# Attempting Unloading without Dyeing raises ValidationError
		unloading_entry = frappe.get_doc({
			"doctype": "Dyeing Process Entry",
			"dyeing_batch_card": batch.name,
			"stage_name": "Unloading",
			"bath_temperature_c": 40.0,
			"bath_ph": 6.5
		})
		with self.assertRaises(frappe.ValidationError):
			unloading_entry.insert()

		# Execute Dyeing stage
		dye_stage = frappe.get_doc({
			"doctype": "Dyeing Process Entry",
			"dyeing_batch_card": batch.name,
			"stage_name": "Dyeing",
			"bath_temperature_c": 98.0,
			"bath_ph": 5.5
		}).insert()
		dye_stage.submit()

		# Execute Washing stage
		wash_stage = frappe.get_doc({
			"doctype": "Dyeing Process Entry",
			"dyeing_batch_card": batch.name,
			"stage_name": "Washing",
			"bath_temperature_c": 60.0,
			"bath_ph": 7.0
		}).insert()
		wash_stage.submit()

		# Now Unloading is permitted and updates batch card status to Dyeing Completed
		unload_ok = frappe.get_doc({
			"doctype": "Dyeing Process Entry",
			"dyeing_batch_card": batch.name,
			"stage_name": "Unloading",
			"bath_temperature_c": 35.0,
			"bath_ph": 6.8
		}).insert()
		unload_ok.submit()

		batch.reload()
		self.assertEqual(batch.status, "Dyeing Completed")

	def test_08_quality_inspection_shade_matching_and_fastness(self):
		"""Excel Rows 214-216: Record shade evaluation and fastness grades."""
		r1 = self._create_fabric_roll("QA1", 100.0)
		batch = frappe.get_doc({
			"doctype": "Dyeing Batch Card",
			"dyeing_machine": self.machine,
			"recipe": self.recipe.name,
			"rolls": [{"fabric_roll": r1.name, "net_weight_kg": 100.0}]
		}).insert()
		batch.submit()

		qa = frappe.get_doc({
			"doctype": "Dyeing Quality Inspection",
			"dyeing_batch_card": batch.name,
			"inspection_date": today(),
			"light_source": "D65 Daylight",
			"shade_result": "Pass",
			"wash_fastness_grade": "4-5",
			"rubbing_fastness_dry": "4",
			"rubbing_fastness_wet": "3-4",
			"measured_finished_gsm": 182.0,
			"measured_finished_width_inches": 59.5
		}).insert()
		qa.submit()

		batch.reload()
		self.assertEqual(batch.qc_status, "Approved")
		self.assertEqual(batch.re_dye_required, 0)

	def test_09_quality_inspection_redye_triggers_addition_request(self):
		"""Excel Rows 218, 220: When QA decision is Re-dye, batch card re_dye_required is flagged."""
		r1 = self._create_fabric_roll("REDYE1", 100.0)
		batch = frappe.get_doc({
			"doctype": "Dyeing Batch Card",
			"dyeing_machine": self.machine,
			"recipe": self.recipe.name,
			"rolls": [{"fabric_roll": r1.name, "net_weight_kg": 100.0}]
		}).insert()
		batch.submit()

		# Re-dye without reason is blocked
		no_reason = frappe.get_doc({
			"doctype": "Dyeing Quality Inspection",
			"dyeing_batch_card": batch.name,
			"shade_result": "Re-dye"
		})
		with self.assertRaises(frappe.ValidationError):
			no_reason.insert()

		# Re-dye with reason submitted flags addition request on batch card
		redye_qa = frappe.get_doc({
			"doctype": "Dyeing Quality Inspection",
			"dyeing_batch_card": batch.name,
			"shade_result": "Re-dye",
			"re_dye_reason": "Shade is 5% lighter than D65 standard, requires 0.1% topping."
		}).insert()
		redye_qa.submit()

		batch.reload()
		self.assertEqual(batch.qc_status, "Re-dye")
		self.assertEqual(batch.re_dye_required, 1)

		# Subsequent Supplementary Chemical Issue resets re_dye_required and increments cycle
		sup_issue = frappe.get_doc({
			"doctype": "Dye Chemical Issue",
			"dyeing_batch_card": batch.name,
			"is_redye_addition": 1,
			"dispense_date": today(),
			"items": [{
				"item_code": self.chem_item,
				"ingredient_category": "Dyestuff",
				"concentration_type": "% owf",
				"concentration_value": 0.1,
				"actual_dispensed_qty_kg": 0.1
			}]
		}).insert()
		sup_issue.submit()

		batch.reload()
		self.assertEqual(batch.addition_count, 1)
		self.assertEqual(batch.re_dye_required, 0)

	def test_10_dyed_fabric_receipt_qc_gate_block(self):
		"""Excel Row 224: Strictly block receipt submission if batch inspection result is Hold or Reject or not Approved."""
		r1 = self._create_fabric_roll("GATE1", 100.0)
		batch = frappe.get_doc({
			"doctype": "Dyeing Batch Card",
			"dyeing_machine": self.machine,
			"recipe": self.recipe.name,
			"rolls": [{"fabric_roll": r1.name, "net_weight_kg": 100.0}]
		}).insert()
		batch.submit()

		# Batch QC status is still Pending, so receipt is blocked
		receipt_blocked = frappe.get_doc({
			"doctype": "Dyed Fabric Receipt",
			"dyeing_batch_card": batch.name,
			"receipt_date": today(),
			"rolls": [{
				"source_greige_roll": r1.name,
				"finished_roll_barcode": f"FIN-{r1.name}",
				"finished_net_weight_kg": 95.0
			}]
		})
		with self.assertRaises(frappe.ValidationError):
			receipt_blocked.insert()

	def test_11_dyed_fabric_receipt_batch_yield_and_roll_consumption(self):
		"""Excel Rows 225-226: Auto-calculate batch yield and weight loss % and mark source rolls Consumed."""
		r1 = self._create_fabric_roll("YLD1", 100.0)
		batch = frappe.get_doc({
			"doctype": "Dyeing Batch Card",
			"dyeing_machine": self.machine,
			"recipe": self.recipe.name,
			"rolls": [{"fabric_roll": r1.name, "net_weight_kg": 100.0}]
		}).insert()
		batch.submit()

		# Approve QC
		qa = frappe.get_doc({
			"doctype": "Dyeing Quality Inspection",
			"dyeing_batch_card": batch.name,
			"shade_result": "Pass"
		}).insert()
		qa.submit()

		# Create & submit receipt: Greige 100kg -> Finished 96kg
		receipt = frappe.get_doc({
			"doctype": "Dyed Fabric Receipt",
			"dyeing_batch_card": batch.name,
			"receipt_date": today(),
			"rolls": [{
				"source_greige_roll": r1.name,
				"finished_roll_barcode": f"FIN-{r1.name}",
				"finished_net_weight_kg": 96.0,
				"finished_gsm": 182.0,
				"finished_width_inches": 59.0
			}]
		}).insert()

		self.assertEqual(receipt.greige_batch_weight_kg, 100.0)
		self.assertEqual(receipt.finished_batch_weight_kg, 96.0)
		self.assertEqual(receipt.batch_yield_pct, 96.0)
		self.assertEqual(receipt.process_weight_loss_pct, 4.0)

		receipt.submit()

		# Source greige roll marked Consumed and Batch Card Closed
		r1.reload()
		self.assertEqual(r1.status, "Consumed")
		batch.reload()
		self.assertEqual(batch.status, "Closed")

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
