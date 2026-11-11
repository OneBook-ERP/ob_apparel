import frappe
from frappe.model.document import Document

class GarmentPackingRelease(Document):
	def validate(self):
		if self.cleared_quantity <= 0:
			frappe.throw("Cleared Quantity must be greater than zero.")
