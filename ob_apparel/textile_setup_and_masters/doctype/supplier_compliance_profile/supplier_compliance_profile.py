import frappe
from frappe.model.document import Document

class SupplierComplianceProfile(Document):
	def validate(self):
		if not self.social_audit_cleared or not self.child_labor_audit_passed:
			self.clearance_status = "Quarantine - On Hold"
