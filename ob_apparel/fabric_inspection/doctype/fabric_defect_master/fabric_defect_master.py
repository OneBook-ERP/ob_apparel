# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class FabricDefectMaster(Document):
	def validate(self):
		if self.default_penalty_points not in [1, 2, 3, 4]:
			frappe.throw('Default penalty points must be strictly between 1 and 4 per ASTM D5430.')
