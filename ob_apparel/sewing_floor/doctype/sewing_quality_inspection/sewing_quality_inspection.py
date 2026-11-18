# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from ob_apparel.utils.conversions import evaluate_sewing_quality_gate


class SewingQualityInspection(Document):
	def validate(self):
		# Auto-populate bundle links if missing
		if self.cut_bundle and frappe.db.exists("Cut Bundle", self.cut_bundle):
			bundle = frappe.get_doc("Cut Bundle", self.cut_bundle)
			if not self.style and bundle.style:
				self.style = bundle.style
			if not self.cut_order and bundle.cut_order:
				self.cut_order = bundle.cut_order
			if not self.size and bundle.size:
				self.size = bundle.size
			if not self.inspected_quantity and bundle.quantity:
				self.inspected_quantity = bundle.quantity

		# Excel Rows 180-183: Validate QC gate and packing clearance
		res = evaluate_sewing_quality_gate(
			self.inspected_quantity,
			self.defect_quantity,
			self.defect_type,
			self.inspection_result
		)

		self.inspection_result = res["inspection_result"]
		self.packing_gate_cleared = res["packing_gate_cleared"]

	def on_submit(self):
		# Excel Row 183: Enforce commercial packing gate: Lock/block Hold or Reject garments
		if self.inspection_result in ("Hold", "Reject"):
			self.packing_gate_cleared = 0
			self.db_set("packing_gate_cleared", 0)
			if self.cut_bundle and frappe.db.exists("Cut Bundle", self.cut_bundle):
				frappe.db.set_value("Cut Bundle", self.cut_bundle, "status", f"QC {self.inspection_result}")
		else:
			self.packing_gate_cleared = 1
			self.db_set("packing_gate_cleared", 1)
			if self.cut_bundle and frappe.db.exists("Cut Bundle", self.cut_bundle):
				frappe.db.set_value("Cut Bundle", self.cut_bundle, "status", "QC Passed")


def check_gate_sewing_quality_release(cut_bundle_name: str):
	"""
	Excel Row 183 Commercial Quality Gate:
	Blocks any packing handover or dispatch if the cut bundle has a Hold or Reject status.
	"""
	if not cut_bundle_name or not frappe.db.exists("Cut Bundle", cut_bundle_name):
		return

	inspections = frappe.get_all(
		"Sewing Quality Inspection",
		filters={"cut_bundle": cut_bundle_name, "docstatus": 1},
		fields=["name", "inspection_result", "packing_gate_cleared"],
		order_by="creation desc",
		limit=1
	)

	if inspections:
		latest = inspections[0]
		if not latest.packing_gate_cleared or latest.inspection_result in ("Hold", "Reject"):
			frappe.throw(
				_("Commercial Packing Gate Block: Cut Bundle '{0}' was marked '{1}' in Sewing QC Inspection {2}. Handover to packing is strictly prohibited.").format(
					cut_bundle_name, latest.inspection_result, latest.name
				)
			)
