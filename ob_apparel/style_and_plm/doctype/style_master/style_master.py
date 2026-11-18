# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class StyleMaster(Document):
	def autoname(self):
		if self.style_code:
			self.style_code = self.style_code.strip().upper()
			self.name = self.style_code

	def validate(self):
		# Auto-save style code in CAPITAL letters
		if self.style_code:
			self.style_code = self.style_code.strip().upper()
			if not self.name or self.name != self.style_code:
				self.name = self.style_code

		# Sync customer and legacy buyer
		if self.customer and not self.buyer:
			self.buyer = self.customer
		elif self.buyer and not self.customer:
			self.customer = self.buyer

		if not self.customer:
			frappe.throw(_("Customer is required for Style Master."))

		# Auto-pull customer currency
		if self.customer:
			cust_curr = frappe.db.get_value("Customer", self.customer, "default_currency")
			if cust_curr:
				self.currency = cust_curr
			elif not self.currency:
				self.currency = frappe.db.get_single_value("Global Defaults", "default_currency") or "USD"

		# Block duplicate style code for the same customer
		if self.customer and self.style_code:
			is_inserting = self.get_doc_before_save() is None
			if is_inserting:
				existing = frappe.db.exists("Style Master", {
					"customer": self.customer,
					"style_code": self.style_code
				})
			else:
				existing = frappe.db.exists("Style Master", {
					"customer": self.customer,
					"style_code": self.style_code,
					"name": ("!=", self.name)
				})

			if existing:
				frappe.throw(
					_("Duplicate Style Code: Style Code '{0}' already exists for Customer '{1}'.").format(
						self.style_code, self.customer
					)
				)
