import frappe
from frappe.model.document import Document
from frappe.utils import flt

class HourlyProductionLog(Document):
	def validate(self):
		if self.active_operators > 0 and self.smv > 0:
			produced_minutes = flt(self.actual_output) * flt(self.smv)
			available_minutes = flt(self.active_operators) * 60.0
			self.line_efficiency_pct = flt((produced_minutes / available_minutes) * 100.0, 2)
		else:
			self.line_efficiency_pct = 0.0
