import frappe
from frappe.model.document import Document

class JobWorkDamageClaim(Document):
	def validate(self):
		if self.damaged_panels <= 0:
			frappe.throw("Damaged Panels must be greater than zero.")
		if self.claim_amount <= 0:
			frappe.throw("Claim Amount must be greater than zero.")
