import frappe
from frappe.model.document import Document
from frappe.utils import flt

class JobWorkSLA(Document):
	def validate(self):
		if self.actual_days > self.target_days:
			self.delay_days = self.actual_days - self.target_days
			self.total_penalty_deduction = flt(self.delay_days * flt(self.penalty_per_day), 2)
		else:
			self.delay_days = 0
			self.total_penalty_deduction = 0.0
