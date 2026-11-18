# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe import _
from ob_apparel.utils.conversions import (
	calculate_shipment_carton_totals,
	validate_export_compliance_readiness,
)

class ExportShipment(Document):
	def validate(self):
		# Excel Row 194: Calculate total cartons and total shipment pieces
		totals = calculate_shipment_carton_totals(self.cartons)
		self.total_cartons = totals["total_cartons"]
		self.total_shipment_pieces = totals["total_quantity_pieces"]

		# Total gross weight calculation
		gross = sum(float(getattr(c, "gross_weight_kg", 0) or 0) for c in (self.cartons or []))
		self.total_gross_weight_kg = round(gross, 2)

		# Excel Row 195, 196: Document checklist & compliance gate validation
		comp = validate_export_compliance_readiness(
			commercial_invoice_ready=bool(self.commercial_invoice_ready),
			packing_list_ready=bool(self.packing_list_ready),
			certificate_of_origin_ready=bool(self.certificate_of_origin_ready),
			bill_of_lading_ready=bool(self.bill_of_lading_ready),
		)
		self.compliance_status = "Ready for Export" if comp["is_compliant"] else "Pending Documents"

		# Excel Row 196: Validate readiness: block shipment status from changing to 'Ready' if mandatory documents are missing
		if self.status in ("Ready", "In Transit", "Delivered") and not comp["is_compliant"]:
			frappe.throw(
				_("Export Compliance Gate: Cannot mark shipment as '{0}'. Missing mandatory export documents: {1}.").format(
					self.status, ", ".join(comp["missing_documents"])
				)
			)

	def on_submit(self):
		# Re-verify compliance
		comp = validate_export_compliance_readiness(
			commercial_invoice_ready=bool(self.commercial_invoice_ready),
			packing_list_ready=bool(self.packing_list_ready),
			certificate_of_origin_ready=bool(self.certificate_of_origin_ready),
			bill_of_lading_ready=bool(self.bill_of_lading_ready),
		)
		if not comp["is_compliant"]:
			frappe.throw(
				_("Export Compliance Gate: Cannot submit shipment. Missing mandatory documents: {0}.").format(
					", ".join(comp["missing_documents"])
				)
			)

		self.status = "Ready"
		self.db_set("status", "Ready")

		# Update linked packing cartons
		for row in (self.cartons or []):
			if row.carton and frappe.db.exists("Packing Carton", row.carton):
				carton = frappe.get_doc("Packing Carton", row.carton)
				carton.db_set("export_shipment", self.name)
				carton.db_set("status", "Passed for Export")
