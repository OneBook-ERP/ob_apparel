# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class TechPack(Document):
	def validate(self):
		if not self.bom_lines:
			frappe.throw(_("Tech Pack must contain at least one Bill of Materials (BOM) line."))
		
		for line in self.bom_lines:
			cons = flt(line.consumption)
			if cons <= 0.0:
				frappe.throw(_("Net consumption must be greater than zero for {0}.").format(line.item_code))
			wastage = flt(line.wastage_pct)
			line.gross_consumption = round(cons * (1.0 + (wastage / 100.0)), 4)

	def on_submit(self):
		self.status = "Approved"
