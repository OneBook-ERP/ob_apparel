# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe import _
from ob_apparel.utils.conversions import validate_dpp_completeness

class ProductDPPRecord(Document):
	def validate(self):
		# Auto-pull style name from Style Master if empty
		if self.style and not self.product_name:
			self.product_name = frappe.db.get_value("Style Master", self.style, "style_name")

		# Excel Row 345: Validate completeness before publishing or generating QR
		comp = validate_dpp_completeness(
			fiber_composition=self.fiber_composition,
			country_of_origin=self.country_of_origin,
			wash_care_instructions=self.wash_care_instructions,
			gtin_barcode=self.gtin_barcode
		)

		if comp["is_complete"]:
			self.completeness_status = "Verified & Published"
			# Generate public verification link
			clean_style = (self.style or "").replace(" ", "-")
			self.public_verification_url = f"/dpp/passport?style={clean_style}&gtin={self.gtin_barcode or 'EAN13'}"
		else:
			self.completeness_status = "Draft - Incomplete Details"

	def on_submit(self):
		comp = validate_dpp_completeness(
			fiber_composition=self.fiber_composition,
			country_of_origin=self.country_of_origin,
			wash_care_instructions=self.wash_care_instructions,
			gtin_barcode=self.gtin_barcode
		)
		if not comp["is_complete"]:
			frappe.throw(
				_("DPP Completeness Blocked: Cannot publish Digital Product Passport. Missing required EU fields: {0}.").format(
					", ".join(comp["missing_fields"])
				)
			)
		self.completeness_status = "Verified & Published"
		self.db_set("completeness_status", "Verified & Published")
