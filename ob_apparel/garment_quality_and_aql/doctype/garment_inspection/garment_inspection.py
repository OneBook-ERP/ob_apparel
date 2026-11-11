import frappe
from frappe.model.document import Document
from frappe.utils import flt

class GarmentInspection(Document):
	def validate(self):
		if self.inspected_qty > 0:
			passed = self.inspected_qty - self.defective_qty
			self.pass_rate_pct = flt((max(0, passed) / self.inspected_qty) * 100.0, 2)
		else:
			self.pass_rate_pct = 0.0
