# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

class CustomerInquiry(Document):
	def validate(self):
		if self.expected_quantity <= 0:
			frappe.throw(_("Expected Quantity must be greater than zero."))
		if self.target_delivery_date and self.inquiry_date and str(self.target_delivery_date) < str(self.inquiry_date):
			frappe.throw(_("Target Delivery Date cannot be before Inquiry Date."))

