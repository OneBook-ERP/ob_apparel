import frappe
from frappe.model.document import Document

class AQLLevelMaster(Document):
	def validate(self):
		if self.lot_size_min > self.lot_size_max:
			frappe.throw("Lot Size Min cannot be greater than Lot Size Max.")
		if self.sample_size <= 0:
			frappe.throw("Sample Size must be greater than zero.")
