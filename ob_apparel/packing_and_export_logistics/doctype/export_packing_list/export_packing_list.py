import frappe
from frappe.model.document import Document
from frappe.utils import flt

class ExportPackingList(Document):
	def validate(self):
		# Gate G8 Integrity Check
		if flt(self.total_gross_weight_kg) <= flt(self.total_net_weight_kg):
			self.gate_g8_status = "Gate G8 Blocked"
			frappe.throw("Gate G8 Violation: Total Gross Weight must be greater than Total Net Weight (Tare weight required).")
		if flt(self.total_cbm) <= 0 or self.total_pieces <= 0:
			self.gate_g8_status = "Gate G8 Blocked"
			frappe.throw("Gate G8 Violation: Total CBM and Total Pieces must be strictly positive.")

		self.gate_g8_status = "Gate G8 Cleared"
