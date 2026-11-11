# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class OperationBreakdown(Document):
	def validate(self):
		smv = flt(self.total_smv)
		if smv <= 0.0:
			frappe.throw(_("Total SMV must be greater than zero."))
		cpm = flt(self.cost_per_minute) or 0.12
		self.total_cm_cost = round(smv * cpm, 4)
		self.target_pieces_per_hour = round(60.0 / smv, 1)
