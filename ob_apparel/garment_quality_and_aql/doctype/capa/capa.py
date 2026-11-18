# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe import _
from frappe.utils import nowdate, getdate
from ob_apparel.utils.conversions import validate_capa_target_closure_date

class CAPA(Document):
	def validate(self):
		# Sync target closure dates
		if self.target_closure_date and not self.target_resolution_date:
			self.target_resolution_date = self.target_closure_date
		elif self.target_resolution_date and not self.target_closure_date:
			self.target_closure_date = self.target_resolution_date

		# Excel Row 316, 317: Target closure date must be in the future (on creation / setting)
		if self.target_closure_date and self.is_new():
			validate_capa_target_closure_date(self.target_closure_date)

		# Excel Row 316, 318: Cannot close ticket without entering verified corrective action
		if self.status in ("Closed", "Resolved") or self.closure_status in ("Closed", "Resolved"):
			if not self.verified_corrective_action and not self.corrective_action:
				frappe.throw(_("Cannot close or resolve CAPA ticket without entering Verified Corrective Action."))

		# Excel Row 318: Set status to 'Resolved' upon manager sign-off
		if self.manager_signoff:
			if not self.manager_signoff_by:
				self.manager_signoff_by = frappe.session.user
			if not self.manager_signoff_date:
				self.manager_signoff_date = nowdate()
			if self.status not in ("Resolved", "Closed"):
				self.status = "Resolved"
			if self.closure_status not in ("Resolved", "Closed"):
				self.closure_status = "Resolved"

		# Keep status and closure_status in sync
		if self.status and not self.closure_status:
			self.closure_status = self.status
		elif self.closure_status and not self.status:
			self.status = self.closure_status

	def on_submit(self):
		# Closing ticket on submit
		if not self.verified_corrective_action and not self.corrective_action:
			frappe.throw(_("Cannot submit CAPA ticket without entering Verified Corrective Action."))
		if not self.manager_signoff:
			self.manager_signoff = 1
			self.manager_signoff_by = frappe.session.user
			self.manager_signoff_date = nowdate()
		self.status = "Closed"
		self.closure_status = "Closed"
		self.db_set("status", "Closed")
		self.db_set("closure_status", "Closed")
		self.db_set("manager_signoff", 1)
		self.db_set("manager_signoff_by", self.manager_signoff_by)
		self.db_set("manager_signoff_date", self.manager_signoff_date)
