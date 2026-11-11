import frappe
from frappe.model.document import Document
from frappe.utils import flt

class CartonPackingEntry(Document):
	def validate(self):
		if self.carton_master:
			self.cbm = frappe.db.get_value("Carton Master", self.carton_master, "cbm") or 0.0
		if self.items:
			self.scanned_pieces = len(self.items)

	def before_submit(self):
		if self.scanned_pieces <= 0:
			frappe.throw("Cannot submit an empty Carton Packing Entry.")
		if self.target_pieces > 0 and self.scanned_pieces != self.target_pieces:
			frappe.throw(f"Carton Packing Mismatch: Scanned pieces ({self.scanned_pieces}) does not match target ({self.target_pieces}).")
		self.status = "Closed"
