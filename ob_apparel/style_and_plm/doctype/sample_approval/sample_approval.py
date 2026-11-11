# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class SampleApproval(Document):
	def validate(self):
		has_measurement_failure = False
		for row in self.measurement_audits:
			target = flt(row.target_cm)
			actual = flt(row.actual_cm)
			tol = flt(row.tolerance_cm) or 0.5
			dev = round(abs(actual - target), 2)
			row.deviation_cm = dev
			if dev <= tol:
				row.result = "Pass"
			else:
				row.result = "Fail"
				has_measurement_failure = True

		# Revision requirement flag
		if self.fit_decision == "Rejected - Resubmit":
			self.revised_sample_required = 1
		else:
			self.revised_sample_required = 0

		# Gate G3 Evaluation
		if self.sample_type == "Pre-Production (PP) Sample":
			if self.fit_decision == "Approved":
				if has_measurement_failure:
					frappe.throw(_("Gate G3 Violation: Cannot approve PP Sample with out-of-tolerance measurement deviations."))
				self.gate_g3_status = "Gate G3 Approved"
			elif self.fit_decision == "Approved with Comments":
				self.gate_g3_status = "Gate G3 Approved"
			else:
				self.gate_g3_status = "Gate G3 Rejected"
		else:
			self.gate_g3_status = "Gate G3 Pending"

	def on_submit(self):
		if self.sample_request and frappe.db.exists("Sample Request", self.sample_request):
			new_status = "Revision Required" if self.fit_decision == "Rejected - Resubmit" else "Evaluated"
			frappe.db.set_value("Sample Request", self.sample_request, "status", new_status)
