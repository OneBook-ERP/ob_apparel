import frappe
from frappe.model.document import Document

class JobWorkCompliance(Document):
	def validate(self):
		if self.factory_license_valid and self.esic_epf_compliant and self.fire_safety_cleared and self.child_labor_audit_passed:
			self.compliance_status = "Compliant - Approved"
		else:
			self.compliance_status = "Non-Compliant - Blocked"
