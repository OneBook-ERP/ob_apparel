# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe import _
from ob_apparel.utils.conversions import (
	lookup_iso_aql_2_5_sample_size,
	evaluate_aql_audit_decision,
)

class AQLInspectionAudit(Document):
	def validate(self):
		# Auto-lookup sample size and allowed major defects if lot_quantity is provided
		if self.lot_quantity and self.lot_quantity > 0:
			sampling = lookup_iso_aql_2_5_sample_size(self.lot_quantity, self.inspection_level or "General Level II")
			self.sample_size = sampling["sample_size"]
			self.allowed_major_defects = sampling["allowed_major_defects"]

		if not self.sampled_pieces and self.sample_size:
			self.sampled_pieces = self.sample_size

		# Evaluate Gate G7 Decision
		res = evaluate_aql_audit_decision(
			self.critical_defects,
			self.major_defects,
			self.allowed_major_defects,
			self.minor_defects
		)
		self.aql_decision = res["aql_decision"]
		self.gate_g7_status = res["gate_g7_status"]
		self.carton_packing_status = res["carton_packing_status"]

	def on_submit(self):
		# Excel Row 313, 315: Update carton packing status to 'Passed for Export' or 'Quarantine Hold'
		if self.packing_carton and frappe.db.exists("Packing Carton", self.packing_carton):
			carton = frappe.get_doc("Packing Carton", self.packing_carton)
			if hasattr(carton, "packing_status"):
				carton.packing_status = self.carton_packing_status
			elif hasattr(carton, "status"):
				carton.status = self.carton_packing_status
			carton.save(ignore_permissions=True)

		# Auto-create CAPA on failure
		if self.gate_g7_status == "Gate G7 Rejected" and not self.auto_created_capa:
			from frappe.utils import add_days, nowdate
			capa = frappe.get_doc({
				"doctype": "CAPA",
				"source_audit": self.name,
				"defect_reference": self.name,
				"department": "Sewing Floor",
				"root_cause_category": "Method",
				"problem_statement": f"AQL Audit {self.name} failed Gate G7: {self.critical_defects} Critical, {self.major_defects} Major defects (Max allowed: {self.allowed_major_defects}).",
				"root_cause_analysis": "ANSI/ASQ Z1.4 sampling rejection limit breached. Root cause investigation initiated under 5-Why methodology.",
				"corrective_action": "Quarantine rejected production cartons under 'Quarantine Hold' and initiate 100% sorting/re-audit.",
				"preventive_action": "Reinforce sewing line end-of-line QC gates and recalibrate line tension standards.",
				"target_closure_date": add_days(nowdate(), 7),
				"status": "Open"
			})
			capa.insert(ignore_permissions=True)
			self.db_set("auto_created_capa", capa.name)
