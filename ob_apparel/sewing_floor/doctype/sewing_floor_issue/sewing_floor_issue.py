import frappe
from frappe.model.document import Document

class SewingFloorIssue(Document):
	def validate(self):
		if self.issued_bundles_count <= 0:
			frappe.throw("Issued Bundles Count must be greater than zero.")
	def before_submit(self):
		if not self.matched_trims_cleared:
			frappe.throw("Cannot issue cut bundles to sewing line without matched trims clearance.")
		self.status = "Issued"
