# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class SewingFloorIssue(Document):
	def validate(self):
		# Excel Row 168: Ensure only active lines can be picked
		if self.sewing_line:
			line = frappe.get_doc("Sewing Line", self.sewing_line)
			if not line.is_active or line.status == "Inactive":
				frappe.throw(_("Sewing Line '{0}' is Inactive. Issues can only be made to Active sewing lines.").format(self.sewing_line))

		# Auto-load bundle attributes
		if self.cut_bundle and frappe.db.exists("Cut Bundle", self.cut_bundle):
			bundle = frappe.get_doc("Cut Bundle", self.cut_bundle)
			if not self.style and bundle.style:
				self.style = bundle.style
			if not self.cut_order and bundle.cut_order:
				self.cut_order = bundle.cut_order
			if not self.bundle_quantity and bundle.quantity:
				self.bundle_quantity = bundle.quantity

		if not self.issued_bundles_count:
			self.issued_bundles_count = 1

		# Excel Row 169: Verify trims checklist
		trims = [
			self.trims_main_label,
			self.trims_size_label,
			self.trims_care_label,
			self.trims_thread,
			self.trims_buttons,
			self.trims_zipper,
			self.trims_elastic
		]
		# If any trim is checked, set matched_trims_cleared
		if any(trims) or self.matched_trims_cleared:
			self.matched_trims_cleared = 1

	def before_submit(self):
		if not self.matched_trims_cleared:
			frappe.throw(_("Cannot issue cut bundles to sewing line without matched trims clearance."))
		self.status = "Issued"

	def on_submit(self):
		# Excel Row 170: Update cut bundle status to "In Sewing"
		if self.cut_bundle and frappe.db.exists("Cut Bundle", self.cut_bundle):
			frappe.db.set_value("Cut Bundle", self.cut_bundle, "status", "In Sewing")
