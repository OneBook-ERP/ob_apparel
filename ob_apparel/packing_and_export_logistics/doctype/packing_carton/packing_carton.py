# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe import _
from ob_apparel.utils.conversions import (
	validate_packing_carton_quality_gate,
	validate_packing_carton_stock_balance,
)

class PackingCarton(Document):
	def validate(self):
		# Excel Row 191: Closed carton is locked; cannot be modified without authorization
		if not self.is_new() and self.get_db_value("status") == "Closed" and self.docstatus == 1:
			frappe.throw(_("Closed carton '{0}' is locked and cannot be modified.").format(self.name))

		# Excel Row 189: Quality gate - block packing if lot is in Hold or Reject status
		validate_packing_carton_quality_gate(self.qc_status)

		if self.cut_bundle:
			bundle = frappe.get_doc("Cut Bundle", self.cut_bundle)
			bundle_status = getattr(bundle, "qc_status", None) or getattr(bundle, "status", None)
			if bundle_status in ("QC Hold", "QC Reject", "Hold", "Reject"):
				frappe.throw(
					_("Quality Gate Blocked: Cut Bundle '{0}' is in '{1}' status. Only QC-passed bundles can be boxed into export cartons.").format(
						self.cut_bundle, bundle_status
					)
				)

		# Excel Row 190: Available passed stock balance check
		validate_packing_carton_stock_balance(self.pieces_per_carton, self.available_passed_qty)

		# Auto-generate barcode if missing
		if not self.carton_barcode:
			self.carton_barcode = f"CTN-{self.carton_number or frappe.generate_hash(length=6).upper()}"

	def on_submit(self):
		# Excel Row 191: Set carton status to 'Closed' and record Packed By employee/user ID
		self.status = "Closed"
		if not self.packed_by:
			self.packed_by = frappe.session.user
		self.db_set("status", "Closed")
		self.db_set("packed_by", self.packed_by)
