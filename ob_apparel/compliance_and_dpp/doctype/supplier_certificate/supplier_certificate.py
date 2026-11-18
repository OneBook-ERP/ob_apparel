# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe import _
from ob_apparel.utils.conversions import validate_supplier_certificate_dates

class SupplierCertificate(Document):
	def validate(self):
		# Excel Row 321, 325: Date validation & auto-status determination
		res = validate_supplier_certificate_dates(self.valid_from, self.valid_until)
		self.status = res["status"]

		# Excel Row 326: Ensure unique certificate number (case-insensitive check)
		existing = frappe.db.get_value(
			"Supplier Certificate",
			{"certificate_number": self.certificate_number, "name": ["!=", self.name]},
			"name"
		)
		if existing:
			frappe.throw(_("Certificate registration number '{0}' already exists under record '{1}'.").format(
				self.certificate_number, existing
			))

	def on_submit(self):
		# Update supplier compliance profile if linked
		if self.supplier and frappe.db.exists("Supplier Compliance Profile", {"supplier": self.supplier}):
			profile_name = frappe.db.get_value("Supplier Compliance Profile", {"supplier": self.supplier}, "name")
			profile = frappe.get_doc("Supplier Compliance Profile", profile_name)
			if self.status == "Expired":
				profile.status = "Expired"
				if hasattr(profile, "compliance_status"):
					profile.compliance_status = "Expired"
			elif self.status == "Valid" and profile.status == "Expired":
				profile.status = "Approved"
				if hasattr(profile, "compliance_status"):
					profile.compliance_status = "Approved"
			profile.save(ignore_permissions=True)
