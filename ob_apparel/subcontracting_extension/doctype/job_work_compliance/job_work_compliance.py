# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, nowdate


class JobWorkCompliance(Document):
	def validate(self):
		self.evaluate_compliance_status()

	def evaluate_compliance_status(self):
		if self.valid_till and getdate(self.valid_till) < getdate(nowdate()):
			self.compliance_status = "Expired"
			return

		checks = [
			self.factory_license_valid,
			self.esic_epf_compliant,
			self.fire_safety_cleared,
			self.child_labor_audit_passed,
			self.minimum_wages_compliant,
		]

		if all(checks):
			self.compliance_status = "Compliant - Approved"
		else:
			self.compliance_status = "Non-Compliant - Blocked"
