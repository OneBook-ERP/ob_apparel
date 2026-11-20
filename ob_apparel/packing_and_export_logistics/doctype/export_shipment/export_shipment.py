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

		# Auto-create ERPNext Core Delivery Note for seamless physical stock deduction & accounting
		if not self.delivery_note and self.customer:
			try:
				from frappe.utils import flt, nowdate
				if self.sales_order and frappe.db.exists("Sales Order", self.sales_order):
					from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note
					dn = make_delivery_note(self.sales_order)
					for it in dn.items:
						if not it.batch_no:
							it.batch_no = "GMT-LOT-2026-001"
					dn.insert(ignore_permissions=True)
					dn.submit()
					self.delivery_note = dn.name
					self.db_set("delivery_note", dn.name)
				else:
					company = "BVK Exports private limited"
					wh = frappe.db.get_value("Warehouse", {"warehouse_name": ["like", "%Finished Goods%"], "company": company, "is_group": 0}, "name") or "Finished Goods - BVK"
					dn_items = []
					for r in (self.cartons or []):
						carton_style = frappe.db.get_value("Packing Carton", r.carton, "style") if r.carton else None
						if carton_style and ("BABY" in carton_style or "ROMP" in carton_style):
							item_code = "GMT-BABY-ROMP-SAGE-3M" if frappe.db.exists("Item", "GMT-BABY-ROMP-SAGE-3M") else "GMT-CREW-TEE-NAVY-M"
							batch_no = "GMT-LOT-BABY-001"
							rate = 480.0
						elif carton_style and ("PNT" in carton_style or "CHINO" in carton_style):
							item_code = "GMT-CHINO-PNT-KHAKI-32" if frappe.db.exists("Item", "GMT-CHINO-PNT-KHAKI-32") else "GMT-CREW-TEE-NAVY-M"
							batch_no = "GMT-LOT-2026-002"
							rate = 1250.0
						else:
							item_code = "GMT-CREW-TEE-NAVY-M"
							batch_no = "GMT-LOT-2026-001"
							rate = 650.0
						dn_items.append({
							"item_code": item_code,
							"qty": flt(r.pieces),
							"rate": rate,
							"warehouse": wh,
							"batch_no": batch_no
						})
					if dn_items:
						dn = frappe.get_doc({
							"doctype": "Delivery Note",
							"customer": self.customer,
							"company": company,
							"posting_date": nowdate(),
							"items": dn_items,
							"remarks": f"Auto-dispatched via Export Shipment {self.name} (Container {self.container_number})"
						})
						dn.insert(ignore_permissions=True)
						dn.submit()
						self.delivery_note = dn.name
						self.db_set("delivery_note", dn.name)
			except Exception as e:
				frappe.log_error(f"Auto Delivery Note creation failed: {str(e)}", "Export Shipment Delivery")
