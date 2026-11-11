# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class CuttingRoomWastageEntry(Document):
	def validate(self):
		input_wt = flt(self.total_input_fabric_kg)
		cut_parts = flt(self.cut_parts_weight_kg)
		if input_wt <= 0.0:
			frappe.throw(_("Total Input Fabric Weight (kg) must be greater than zero."))
		if cut_parts <= 0.0:
			frappe.throw(_("Cut Parts Weight (kg) must be greater than zero."))

		end_loss = flt(self.end_loss_kg)
		side_cut = flt(self.side_cutting_kg)
		remnants = flt(self.remnants_kg)

		total_waste = round(end_loss + side_cut + remnants, 2)
		self.total_wastage_kg = total_waste
		self.wastage_percentage = round((total_waste / input_wt) * 100.0, 2)

		total_accounted = round(cut_parts + total_waste, 2)
		variance = round(abs(total_accounted - input_wt), 2)
		self.mass_balance_variance_kg = variance

		# Enforce 1.5% mass balance tolerance
		allowed_discrepancy = round(input_wt * 0.015, 2)
		if variance > allowed_discrepancy:
			self.mass_balance_status = "Unbalanced Discrepancy"
			frappe.throw(
				_("Mass Balance Violation: Accounted cutting weight ({0}kg) does not reconcile with input fabric ({1}kg) within 1.5% tolerance (Variance: {2}kg).").format(
					total_accounted, input_wt, variance
				)
			)
		else:
			self.mass_balance_status = "Balanced"
