import frappe
from frappe.model.document import Document

class WashBatch(Document):
	def validate(self):
		if self.piece_count <= 0:
			frappe.throw("Piece Count must be greater than zero.")
