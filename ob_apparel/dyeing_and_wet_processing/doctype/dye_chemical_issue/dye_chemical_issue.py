# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, today
from ob_apparel.utils.conversions import calculate_dye_chemical_dispense_qty


class DyeChemicalIssue(Document):
	def validate(self):
		self.validate_batch_card()
		self.populate_and_calculate_items()
		self.calculate_totals()

	def validate_batch_card(self):
		if not self.dyeing_batch_card:
			frappe.throw(_("Dyeing Batch Card is mandatory."))

		batch = frappe.db.get_value(
			"Dyeing Batch Card",
			self.dyeing_batch_card,
			["recipe", "total_batch_weight_kg", "total_water_litres", "status", "re_dye_required", "addition_count"],
			as_dict=True
		)
		if not batch:
			frappe.throw(_("Invalid Dyeing Batch Card: {0}").format(self.dyeing_batch_card))

		if not self.recipe:
			self.recipe = batch.recipe
		if not self.batch_weight_kg:
			self.batch_weight_kg = batch.total_batch_weight_kg
		if not self.total_water_litres:
			self.total_water_litres = batch.total_water_litres

		if flt(self.batch_weight_kg) <= 0:
			frappe.throw(_("Dyeing Batch Card has zero batch weight. Allocate greige rolls first."))

		if not self.dispense_date:
			self.dispense_date = today()

		if self.is_redye_addition and not self.addition_cycle:
			self.addition_cycle = (batch.addition_count or 0) + 1

	def populate_and_calculate_items(self):
		# If items are not provided, auto-load from recipe
		if not self.items and self.recipe:
			recipe_doc = frappe.get_doc("Dyeing Recipe", self.recipe)
			for r_item in (recipe_doc.items or []):
				self.append("items", {
					"item_code": r_item.item_code,
					"item_name": r_item.item_name,
					"ingredient_category": r_item.ingredient_category,
					"concentration_type": r_item.concentration_type,
					"concentration_value": r_item.concentration_value
				})

		if not self.items:
			frappe.throw(_("Dye Chemical Issue must contain at least one chemical or dyestuff line."))

		for row in self.items:
			conc_type = row.concentration_type or "% owf"
			conc_val = flt(row.concentration_value)
			req_qty = calculate_dye_chemical_dispense_qty(
				self.batch_weight_kg,
				self.total_water_litres,
				conc_type,
				conc_val
			)
			row.required_qty_kg = req_qty

			# If actual dispensed is not set, default to required
			if not row.actual_dispensed_qty_kg or flt(row.actual_dispensed_qty_kg) <= 0:
				row.actual_dispensed_qty_kg = req_qty

			# Calculate scale variance %
			act = flt(row.actual_dispensed_qty_kg)
			if req_qty > 0:
				row.scale_variance_pct = round(abs(act - req_qty) / req_qty * 100.0, 2)
			else:
				row.scale_variance_pct = 0.0

	def calculate_totals(self):
		tot = 0.0
		for row in (self.items or []):
			tot += flt(row.actual_dispensed_qty_kg)
		self.total_chemicals_kg = round(tot, 4)

	def on_submit(self):
		self.status = "Submitted"
		self.db_set("status", "Submitted")

		# Excel Row 220: Issue supplementary dyes linked to original batch and increment re-dye cycle counter
		if self.is_redye_addition and self.dyeing_batch_card:
			frappe.db.set_value(
				"Dyeing Batch Card",
				self.dyeing_batch_card,
				{
					"addition_count": self.addition_cycle,
					"re_dye_required": 0
				}
			)

	def on_cancel(self):
		self.status = "Cancelled"
		self.db_set("status", "Cancelled")
