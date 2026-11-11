import frappe
from frappe.model.document import Document
from frappe.utils import flt

class JobWorkRateCard(Document):
	def validate(self):
		if flt(self.rate_per_piece) <= 0:
			frappe.throw("Rate per Piece must be greater than zero.")
		if flt(self.process_loss_allowance_pct) < 0 or flt(self.process_loss_allowance_pct) > 20:
			frappe.throw("Process Loss Cap (%) must be between 0.0% and 20.0%.")
