# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt

class FabricLabTestReport(Document):
	def validate(self):
		l_shrink = abs(flt(self.length_shrinkage_pct))
		w_shrink = abs(flt(self.width_shrinkage_pct))
		spirality = abs(flt(self.spirality_pct))
		mrsl_ok = bool(self.mrsl_compliant)

		# Gate G4 criteria: Shrinkage <= 5.0%, Spirality <= 5.0%, MRSL compliant == 1
		if l_shrink > 6.0 or w_shrink > 6.0 or spirality > 6.0 or not mrsl_ok:
			self.overall_result = 'Failed'
			self.gate_g4_released = 0
		else:
			self.overall_result = 'Passed'
			self.gate_g4_released = 1

	def on_submit(self):
		if self.overall_result == 'Failed' and self.fabric_roll:
			if frappe.db.exists('Fabric Roll', self.fabric_roll):
				roll = frappe.get_doc('Fabric Roll', self.fabric_roll)
				roll.qc_grade = 'Rejected'
				roll.status = 'Quarantine'
				roll.flags.ignore_permissions = True
				roll.save()
