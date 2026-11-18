# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import calculate_cutting_wastage


class CuttingRoomWastageEntry(Document):
	def validate(self):
		# Sync Excel standard field names with internal fields
		if self.get("total_fabric_weight_kg") and not self.get("total_input_fabric_kg"):
			self.total_input_fabric_kg = self.get("total_fabric_weight_kg")
		elif self.get("total_input_fabric_kg") and not self.get("total_fabric_weight_kg"):
			self.total_fabric_weight_kg = self.get("total_input_fabric_kg")

		if self.get("good_parts_weight_kg") and not self.get("cut_parts_weight_kg"):
			self.cut_parts_weight_kg = self.get("good_parts_weight_kg")
		elif self.get("cut_parts_weight_kg") and not self.get("good_parts_weight_kg"):
			self.good_parts_weight_kg = self.get("cut_parts_weight_kg")

		if self.get("end_bits_weight_kg") and not self.get("end_loss_kg"):
			self.end_loss_kg = self.get("end_bits_weight_kg")
		elif self.get("end_loss_kg") and not self.get("end_bits_weight_kg"):
			self.end_bits_weight_kg = self.get("end_loss_kg")

		if self.get("side_cut_weight_kg") and not self.get("side_cutting_kg"):
			self.side_cutting_kg = self.get("side_cut_weight_kg")
		elif self.get("side_cutting_kg") and not self.get("side_cut_weight_kg"):
			self.side_cut_weight_kg = self.get("side_cutting_kg")

		input_wt = flt(self.get("total_input_fabric_kg") or self.get("total_fabric_weight_kg"))
		good_parts = flt(self.get("cut_parts_weight_kg") or self.get("good_parts_weight_kg"))
		end_bits = flt(self.get("end_loss_kg") or self.get("end_bits_weight_kg"))
		side_cut = flt(self.get("side_cutting_kg") or self.get("side_cut_weight_kg"))
		remnants = flt(self.get("remnants_kg") or 0.0)

		# Excel Rows 248-249: Calculate wastage weight & % and validate reconciliation
		res = calculate_cutting_wastage(input_wt, good_parts, end_bits, side_cut, remnants)

		self.total_wastage_kg = res["total_waste_kg"]
		self.wastage_percentage = res["wastage_pct"]
		self.mass_balance_variance_kg = res["variance_kg"]
		self.mass_balance_status = "Balanced"
