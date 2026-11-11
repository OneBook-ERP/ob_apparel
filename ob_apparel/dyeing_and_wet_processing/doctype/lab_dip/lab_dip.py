# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import math, frappe
from frappe.model.document import Document
from frappe.utils import flt

class LabDip(Document):
	def validate(self):
		dL = flt(self.measured_l) - flt(self.target_l)
		da = flt(self.measured_a) - flt(self.target_a)
		db = flt(self.measured_b) - flt(self.target_b)
		de = math.sqrt(dL * dL + da * da + db * db)
		self.delta_e = flt(de, 3)

		if self.delta_e <= 0.8:
			self.gate_g2_status = 'Approved for Bulk (dE <= 0.8)'
		else:
			self.gate_g2_status = 'Rejected / Off-Shade (dE > 0.8)'

		# Gate G2 Enforcement: Reject approval if delta_e > 0.8
		if self.approval_status == 'Approved' and self.delta_e > 0.8:
			frappe.throw(f'Gate G2 Enforcement: Cannot approve Lab Dip with dE ({self.delta_e:.3f}) exceeding the 0.80 tolerance threshold.')
