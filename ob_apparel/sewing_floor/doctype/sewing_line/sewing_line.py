import frappe
from frappe.model.document import Document

class SewingLine(Document):
	def validate(self):
		if self.workstation_count <= 0:
			frappe.throw("Workstation Count must be greater than zero.")
		if self.standard_daily_capacity <= 0:
			frappe.throw("Standard Daily Capacity must be greater than zero.")
