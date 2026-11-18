# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import today


class DyeingQualityInspection(Document):
	def validate(self):
		if not self.dyeing_batch_card:
			frappe.throw(_("Dyeing Batch Card is mandatory."))

		if not self.inspection_date:
			self.inspection_date = today()

		# Excel Row 218: If shade result is Re-dye, reason is required
		if self.shade_result == "Re-dye" and not self.re_dye_reason:
			frappe.throw(_("Re-dye Reason / Topping description is mandatory when Shade Evaluation Decision is 'Re-dye'."))

		if self.shade_result == "Pass":
			self.status = "Approved"
		else:
			self.status = "Rejected" if self.shade_result == "Reject" else "Draft"

	def on_submit(self):
		if self.shade_result == "Pass":
			self.status = "Approved"
			self.db_set("status", "Approved")
			frappe.db.set_value(
				"Dyeing Batch Card",
				self.dyeing_batch_card,
				{
					"qc_status": "Approved",
					"re_dye_required": 0
				}
			)
		elif self.shade_result == "Re-dye":
			self.status = "Approved" # Inspection document itself is submitted
			self.db_set("status", "Approved")
			# Excel Row 218: Trigger addition request when shade result is set to Re-dye
			frappe.db.set_value(
				"Dyeing Batch Card",
				self.dyeing_batch_card,
				{
					"qc_status": "Re-dye",
					"re_dye_required": 1
				}
			)
		else:
			self.status = "Rejected"
			self.db_set("status", "Rejected")
			frappe.db.set_value(
				"Dyeing Batch Card",
				self.dyeing_batch_card,
				{
					"qc_status": self.shade_result,
					"re_dye_required": 0
				}
			)

	def on_cancel(self):
		self.status = "Draft"
		self.db_set("status", "Draft")
		if self.dyeing_batch_card:
			frappe.db.set_value(
				"Dyeing Batch Card",
				self.dyeing_batch_card,
				"qc_status",
				"Pending"
			)
