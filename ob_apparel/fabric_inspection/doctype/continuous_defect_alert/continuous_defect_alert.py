# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class ContinuousDefectAlert(Document):
	def validate(self):
		if self.supervisor_signoff:
			self.qc_acknowledged = 1
			if not self.qc_reviewer:
				self.qc_reviewer = frappe.session.user
		elif self.qc_acknowledged:
			self.supervisor_signoff = 1
			if not self.qc_reviewer:
				self.qc_reviewer = frappe.session.user
