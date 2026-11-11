# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt

class FinishingProcessParameter(Document):
	def validate(self):
		if flt(self.machine_speed_mpm) <= 0:
			frappe.throw('Machine speed must be greater than zero m/min.')
		if flt(self.target_finished_gsm) <= 0:
			frappe.throw('Target finished GSM must be greater than zero.')
		if flt(self.target_finished_width_inches) <= 0:
			frappe.throw('Target finished width must be greater than zero inches.')
		for ch in [self.chamber_1_temp_c, self.chamber_2_temp_c, self.chamber_3_temp_c, self.chamber_4_temp_c]:
			if flt(ch) < 60.0 or flt(ch) > 230.0:
				frappe.throw(f'Chamber temperature ({ch}°C) must be in standard finishing range (60°C to 230°C).')
