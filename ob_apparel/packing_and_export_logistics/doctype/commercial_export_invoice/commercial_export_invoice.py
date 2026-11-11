import frappe
from frappe.model.document import Document
from frappe.utils import flt

class CommercialExportInvoice(Document):
	def validate(self):
		self.total_fob_usd = flt(flt(self.total_pieces) * flt(self.unit_price_usd), 2)
		self.export_incentive_usd = flt(flt(self.total_fob_usd) * (flt(self.export_incentive_rate) / 100.0), 2)
