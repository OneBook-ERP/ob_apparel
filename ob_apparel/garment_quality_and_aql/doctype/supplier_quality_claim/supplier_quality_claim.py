import frappe
from frappe.model.document import Document

class SupplierQualityClaim(Document):
	def validate(self):
		if self.rejected_quantity <= 0:
			frappe.throw("Rejected Quantity must be greater than zero.")
		if self.claim_amount_inr <= 0:
			frappe.throw("Claim Amount (INR) must be greater than zero.")
