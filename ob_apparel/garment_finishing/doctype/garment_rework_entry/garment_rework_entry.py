import frappe
from frappe.model.document import Document

class GarmentReworkEntry(Document):
	def validate(self):
		if self.pieces_received <= 0:
			frappe.throw("Pieces Received must be greater than zero.")
		if (self.pieces_repaired + self.pieces_scrapped) > self.pieces_received:
			frappe.throw("Sum of repaired and scrapped pieces cannot exceed pieces received.")
