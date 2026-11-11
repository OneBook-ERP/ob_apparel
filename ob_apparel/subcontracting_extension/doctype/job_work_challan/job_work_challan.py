import frappe
from frappe.model.document import Document
from frappe.utils import flt

class JobWorkChallan(Document):
	def validate(self):
		if self.items:
			self.total_bundles = len(self.items)
			self.total_panels = sum(d.panel_count for d in self.items)
			self.total_weight_kg = flt(sum(flt(d.gross_weight_kg) for d in self.items), 2)
		else:
			self.total_bundles = 0
			self.total_panels = 0
			self.total_weight_kg = 0.0

	def before_submit(self):
		if not self.items or self.total_panels <= 0:
			frappe.throw("Cannot submit Job Work Challan without items or panels.")
		self.status = "Dispatched"
