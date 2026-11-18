# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import calculate_dyeing_batch_liquor_volume


class DyeingBatchCard(Document):
	def validate(self):
		self.validate_recipe()
		self.validate_liquor_ratio()
		self.validate_rolls()
		self.calculate_totals()

	def validate_recipe(self):
		if not self.recipe:
			frappe.throw(_("Dyeing Recipe is mandatory."))
		
		recipe_status = frappe.db.get_value("Dyeing Recipe", self.recipe, "status")
		if recipe_status and recipe_status != "Approved":
			frappe.throw(
				_("Only 'Approved' Dyeing Recipes can be selected for production batches. Recipe '{0}' is in '{1}' status.").format(
					self.recipe, recipe_status
				)
			)

	def validate_liquor_ratio(self):
		if self.liquor_ratio:
			try:
				parts = self.liquor_ratio.split(":")
				self.liquor_ratio_numeric = flt(parts[1]) / flt(parts[0])
			except Exception:
				self.liquor_ratio_numeric = 8.0

	def validate_rolls(self):
		if not self.rolls:
			frappe.throw(_("Dyeing Batch Card must contain at least one Greige Fabric Roll."))

		seen_rolls = set()
		for item in self.rolls:
			if not item.fabric_roll:
				continue

			# Excel Row 204: Prevent duplicate roll selection inside the batch
			if item.fabric_roll in seen_rolls:
				frappe.throw(
					_("Duplicate roll error: Fabric Roll '{0}' is selected multiple times in this batch.").format(
						item.fabric_roll
					)
				)
			seen_rolls.add(item.fabric_roll)

			# Auto-fill roll weight if empty
			if not item.net_weight_kg:
				roll_data = frappe.db.get_value("Fabric Roll", item.fabric_roll, ["net_weight_kg", "gross_weight_kg", "roll_barcode"], as_dict=True)
				if roll_data:
					item.net_weight_kg = roll_data.net_weight_kg or 0.0
					item.gross_weight_kg = roll_data.gross_weight_kg or 0.0
					item.roll_barcode = roll_data.roll_barcode or item.fabric_roll

			if flt(item.net_weight_kg) <= 0:
				frappe.throw(_("Roll '{0}' net weight must be greater than zero.").format(item.fabric_roll))

			# Excel Row 204: Block rolls already assigned to active batches
			active_batch = frappe.db.sql(
				"""
				SELECT parent FROM `tabDyeing Batch Roll Item`
				WHERE fabric_roll = %s AND parent != %s AND docstatus = 1
				LIMIT 1
				""",
				(item.fabric_roll, self.name or ""),
				as_dict=True
			)
			if active_batch:
				frappe.throw(
					_("Roll Double-Allocation Block: Fabric Roll '{0}' is already allocated to active Batch Card '{1}'.").format(
						item.fabric_roll, active_batch[0].parent
					)
				)

	def calculate_totals(self):
		total_wt = 0.0
		for item in (self.rolls or []):
			total_wt += flt(item.net_weight_kg)

		self.total_rolls = len(self.rolls or [])
		self.total_batch_weight_kg = round(total_wt, 3)

		# Auto-calculate bath liquor volume in litres (Excel Row 202)
		ratio = self.liquor_ratio_numeric or 8.0
		self.total_water_litres = calculate_dyeing_batch_liquor_volume(self.total_batch_weight_kg, ratio)

	def on_submit(self):
		if self.status == "Draft":
			self.status = "In Process"
		# Set batch number name
		self.batch_card_number = self.name
		self.db_set("batch_card_number", self.name)
		self.db_set("status", self.status)

	def on_cancel(self):
		self.status = "Cancelled"
		self.db_set("status", "Cancelled")
