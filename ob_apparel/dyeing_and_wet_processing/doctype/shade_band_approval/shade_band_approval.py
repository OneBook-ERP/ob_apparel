# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt

class ShadeBandApproval(Document):
	def validate(self):
		cs_de = flt(self.center_selvedge_delta_e)
		rr_de = flt(self.roll_to_roll_delta_e)

		if cs_de > 1.0 or rr_de > 1.2 or self.visual_assessment == 'Unacceptable Off-Shade':
			self.status = 'Rejected'
		elif cs_de > 0.8 or rr_de > 0.9 or self.visual_assessment == 'Tolerated Slight Off-Shade':
			self.status = 'Tolerated'
		else:
			self.status = 'Approved'
