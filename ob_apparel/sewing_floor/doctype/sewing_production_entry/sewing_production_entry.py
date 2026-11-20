# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from ob_apparel.utils.conversions import validate_sewing_production_balance


class SewingProductionEntry(Document):
	def validate(self):
		# Excel Row 172: Check sewing line active
		if self.sewing_line:
			line = frappe.get_doc("Sewing Line", self.sewing_line)
			if not line.is_active or line.status == "Inactive":
				frappe.throw(_("Sewing Line '{0}' is Inactive. Production entries can only be logged on Active lines.").format(self.sewing_line))

		# Auto-populate bundle or cut order links if missing
		if self.cut_bundle and frappe.db.exists("Cut Bundle", self.cut_bundle):
			bundle = frappe.get_doc("Cut Bundle", self.cut_bundle)
			if not self.style and bundle.style:
				self.style = bundle.style
			if not self.cut_order and bundle.cut_order:
				self.cut_order = bundle.cut_order
			if not self.input_quantity and bundle.quantity:
				self.input_quantity = bundle.quantity
		elif self.cut_order and frappe.db.exists("Cut Order", self.cut_order):
			co = frappe.get_doc("Cut Order", self.cut_order)
			if not self.style and co.style:
				self.style = co.style
			if not self.input_quantity and (co.cut_quantity or co.order_quantity):
				self.input_quantity = co.cut_quantity or co.order_quantity

		# Excel Row 174: Enforce exact input balance: Input == Good + Rejected + Rework
		res = validate_sewing_production_balance(
			self.input_quantity,
			self.good_quantity,
			self.rejected_quantity,
			self.rework_quantity
		)

		self.completion_rate_pct = res["completion_rate_pct"]
		self.rejection_rate_pct = res["rejection_rate_pct"]
		self.rework_rate_pct = res["rework_rate_pct"]

	def on_submit(self):
		self.status = "Completed"
		self.db_set("status", "Completed")

		# Update Cut Bundle completed status if good qty accounts for full bundle
		if self.cut_bundle and frappe.db.exists("Cut Bundle", self.cut_bundle):
			bundle_qty = frappe.db.get_value("Cut Bundle", self.cut_bundle, "quantity") or 0
			if self.good_quantity >= bundle_qty:
				frappe.db.set_value("Cut Bundle", self.cut_bundle, "status", "Sewn")
