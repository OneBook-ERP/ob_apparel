import frappe
from frappe.model.document import Document

class ContainerStuffingEntry(Document):
	def validate(self):
		if self.cartons_loaded <= 0:
			frappe.throw("Cartons Loaded must be greater than zero.")
		if self.total_cbm_loaded <= 0:
			frappe.throw("Total CBM Loaded must be greater than zero.")
