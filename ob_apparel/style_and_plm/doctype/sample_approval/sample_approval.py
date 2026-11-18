# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import evaluate_sample_measurements


class SampleApproval(Document):
	def validate(self):
		self.sync_decisions()
		self.evaluate_measurements()

	def sync_decisions(self):
		# Sync buyer_decision and fit_decision
		if self.buyer_decision:
			if self.buyer_decision in ("Passed", "Approved"):
				self.fit_decision = "Approved"
			else:
				self.fit_decision = "Rejected - Resubmit"
		elif self.fit_decision:
			if self.fit_decision in ("Approved", "Approved with Comments"):
				self.buyer_decision = "Passed"
			else:
				self.buyer_decision = "Rejected"

	def evaluate_measurements(self):
		has_measurement_failure = False

		for row in (self.measurement_audits or []):
			tol = flt(row.tolerance_cm) if (row.tolerance_cm is not None and flt(row.tolerance_cm) > 0) else 0.5
			res = evaluate_sample_measurements(row.target_cm, row.actual_cm, tol)
			row.deviation_cm = res["deviation_cm"]
			row.result = res["result"]
			if not res["passed"]:
				has_measurement_failure = True

		is_approved = (
			self.buyer_decision in ("Passed", "Approved")
			and self.fit_decision in ("Approved", "Approved with Comments")
		)

		# Excel Row 278: If actual shirt measurement is too big or too small by more than the allowed error, mark as Fail. Sample cannot be Approved if measurements fail.
		if is_approved and has_measurement_failure:
			frappe.throw(_("Sample cannot be Approved if garment measurements fail allowable tolerance (+/- 0.5 cm)."))

		if is_approved:
			self.status = "Approved"
			self.gate_g3_status = "Gate G3 Approved"
			self.revised_sample_required = 0
		else:
			self.status = "Rejected"
			self.gate_g3_status = "Gate G3 Rejected"
			self.revised_sample_required = 1

	@frappe.whitelist()
	def load_measurements_from_tech_pack(self):
		"""Pulls measurement specifications from linked Tech Pack into measurement check table."""
		tp_name = self.tech_pack
		if not tp_name and self.style:
			tp_name = frappe.db.get_value("Tech Pack", {"style": self.style, "docstatus": 1}, "name")

		if not tp_name:
			frappe.throw(_("No submitted Tech Pack found for Style {0}.").format(self.style))

		tp_doc = frappe.get_doc("Tech Pack", tp_name)
		self.measurement_audits = []
		for spec in tp_doc.measurement_specs:
			self.append("measurement_audits", {
				"pom_code": spec.pom_code,
				"point_of_measure": spec.point_of_measure,
				"size": spec.size,
				"target_cm": spec.target_dimension_cm,
				"tolerance_cm": spec.tolerance_plus_minus_cm or 0.5,
				"actual_cm": spec.target_dimension_cm,  # Default to target
				"deviation_cm": 0.0,
				"result": "Pass"
			})
		return len(self.measurement_audits)

	def on_submit(self):
		is_approved = (
			self.buyer_decision in ("Passed", "Approved")
			and self.fit_decision in ("Approved", "Approved with Comments")
		)
		self.status = "Approved" if is_approved else "Rejected"
