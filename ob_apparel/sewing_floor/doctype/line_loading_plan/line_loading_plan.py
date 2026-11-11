import frappe
from frappe.model.document import Document
from frappe.utils import flt

class LineLoadingPlan(Document):
	def validate(self):
		if self.planned_operators > 0 and self.target_smv > 0:
			self.pitch_time_sec = flt((flt(self.target_smv) * 60.0) / flt(self.planned_operators), 2)
		else:
			self.pitch_time_sec = 0.0
