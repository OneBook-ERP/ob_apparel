# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import calculate_operation_cm_cost


class OperationBreakdown(Document):
	def validate(self):
		self.calculate_smv_and_cm_cost()

	def calculate_smv_and_cm_cost(self):
		if self.operations:
			total_smv = 0.0
			for op in self.operations:
				op_smv = flt(op.smv_minutes)
				if op_smv <= 0.0:
					frappe.throw(
						_("SMV minutes must be greater than zero for operation '{0}'.").format(
							op.operation_name or "Operation"
						)
					)
				total_smv += op_smv
			self.total_smv = round(total_smv, 4)

		smv = flt(self.total_smv)
		if smv <= 0.0:
			frappe.throw(_("Total SMV must be greater than zero."))

		cpm = flt(self.cost_per_minute) or 0.12
		calc = calculate_operation_cm_cost(smv, cpm)
		self.total_cm_cost = calc["total_cm_cost"]
		self.target_pieces_per_hour = calc["target_pieces_per_hour"]

	def on_submit(self):
		# Auto-update style target SMV
		if self.style and frappe.db.exists("Style Master", self.style):
			frappe.db.set_value("Style Master", self.style, "target_smv", flt(self.total_smv))
