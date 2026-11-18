# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class SupplierComplianceProfile(Document):
	def validate(self):
		if self.compliance_status in ("Expired", "Blocked"):
			self.clearance_status = "Blacklisted"
		elif self.compliance_status == "At Risk":
			self.clearance_status = "Quarantine - On Hold"
		elif self.compliance_status == "Approved":
			self.clearance_status = "Approved for Orders"
