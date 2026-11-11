import frappe
from frappe.model.document import Document

class FinishingProcessCard(Document):
	def validate(self):
		if self.batch_qty <= 0:
			frappe.throw("Batch Quantity must be greater than zero.")
