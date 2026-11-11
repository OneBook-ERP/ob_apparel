import frappe
from frappe.model.document import Document

class BuyerQualityClaim(Document):
	def validate(self):
		if self.defective_pieces <= 0:
			frappe.throw("Defective Pieces must be greater than zero.")
		if self.claim_value_usd <= 0:
			frappe.throw("Claim Value (USD) must be greater than zero.")
