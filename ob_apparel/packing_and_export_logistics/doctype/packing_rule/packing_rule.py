import frappe
from frappe.model.document import Document

class PackingRule(Document):
	def validate(self):
		if self.pieces_per_carton <= 0:
			frappe.throw("Pieces Per Carton must be greater than zero.")
