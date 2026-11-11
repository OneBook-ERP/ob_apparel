# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt

class FabricInspectionRule(Document):
	def validate(self):
		a_max = flt(self.grade_a_max_points)
		b_max = flt(self.grade_b_max_points)
		if a_max <= 0:
			frappe.throw('Grade A maximum penalty points must be greater than zero.')
		if a_max >= b_max:
			frappe.throw('Grade A maximum penalty points ({0}) must be strictly less than Grade B maximum penalty points ({1}).'.format(a_max, b_max))
