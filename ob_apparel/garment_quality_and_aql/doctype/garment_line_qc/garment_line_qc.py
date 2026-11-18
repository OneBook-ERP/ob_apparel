# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe import _
from ob_apparel.utils.conversions import validate_garment_line_qc_balance

class GarmentLineQC(Document):
	def validate(self):
		# Validate active sewing line
		if self.sewing_line:
			line_doc = frappe.get_cached_doc("Sewing Line", self.sewing_line)
			if hasattr(line_doc, "is_active") and not line_doc.is_active:
				frappe.throw(_("Cannot log QC inspection on inactive Sewing Line '{0}'.").format(self.sewing_line))

		# Auto-balance & defect rate validation
		res = validate_garment_line_qc_balance(self.inspected_pieces, self.passed_pieces, self.rejected_pieces)
		self.defect_rate_pct = res["defect_rate_pct"]

		if self.rejected_pieces > 0:
			self.status = "Rework Required"
		else:
			self.status = "Passed"

	def on_submit(self):
		self.db_set("status", "Submitted")

		# Excel Row 310, 312: Submitting sets bundle QC status and routes defects to rework
		if self.cut_bundle:
			bundle = frappe.get_doc("Cut Bundle", self.cut_bundle)
			if self.rejected_pieces > 0:
				bundle.status = "QC Reject"
				if hasattr(bundle, "qc_status"):
					bundle.qc_status = "QC Reject"
				if not self.rework_notes:
					self.db_set("rework_notes", f"Routed {self.rejected_pieces} pieces to Sewing Line {self.sewing_line} rework.")
			else:
				bundle.status = "QC Passed"
				if hasattr(bundle, "qc_status"):
					bundle.qc_status = "QC Passed"
			bundle.save(ignore_permissions=True)

		# Auto-trigger CAPA if high defect rate (> 5%)
		if self.defect_rate_pct > 5.0:
			existing_capa = frappe.db.exists("CAPA", {"source_audit": self.name})
			if not existing_capa:
				from frappe.utils import add_days, nowdate
				capa = frappe.get_doc({
					"doctype": "CAPA",
					"source_audit": self.name,
					"defect_reference": self.name,
					"department": "Sewing Floor",
					"root_cause_category": "Operator",
					"problem_statement": f"High defect rate {self.defect_rate_pct}% on Sewing Line {self.sewing_line} for Style {self.style}.",
					"root_cause_analysis": "Line QC logged exceeding 5% defect tolerance. Root cause analysis required under 5-Why methodology.",
					"corrective_action": "Route defective garments for sewing rework and retrain operators on seam construction.",
					"preventive_action": "Implement inline roving checks every 2 hours.",
					"target_closure_date": add_days(nowdate(), 7),
					"status": "Open"
				})
				capa.insert(ignore_permissions=True)
