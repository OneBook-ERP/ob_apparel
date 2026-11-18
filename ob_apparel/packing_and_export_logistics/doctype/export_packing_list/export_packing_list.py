# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

from frappe.model.document import Document

class ExportPackingList(Document):
	def on_submit(self):
		self.status = "Confirmed"
		self.db_set("status", "Confirmed")
