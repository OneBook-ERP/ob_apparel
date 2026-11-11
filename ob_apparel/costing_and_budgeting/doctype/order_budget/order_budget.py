# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt

class OrderBudget(Document):
	def validate(self):
		fab = flt(self.budgeted_fabric_cost)
		trim = flt(self.budgeted_trim_cost)
		cm = flt(self.budgeted_cm_cost)
		total = round(fab + trim + cm, 2)
		self.total_budget = total

		actual = flt(self.actual_cost_incurred)
		self.variance = round(actual - total, 2)
		if actual > total:
			self.status = "Over-Budget Alert"
