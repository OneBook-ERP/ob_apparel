# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class ReDyeingApproval(Document):
	def on_submit(self):
		if self.dye_lot and frappe.db.exists("Dye Lot", self.dye_lot):
			frappe.db.set_value("Dye Lot", self.dye_lot, "status", "Off-Shade")
