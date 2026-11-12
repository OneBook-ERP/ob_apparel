# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import time_diff_in_seconds, flt

class DyeingProcessRun(Document):
	def validate(self):
		if self.start_time and self.end_time:
			seconds = time_diff_in_seconds(self.end_time, self.start_time)
			if seconds < 0:
				frappe.throw("End Time cannot be before Start Time.")
			self.actual_cycle_time_min = int(seconds / 60)
		ph = flt(self.neutralization_ph)
		if ph < 3.0 or ph > 11.0:
			frappe.throw(f"Neutralization pH ({ph}) must be within realistic processing range (3.0 to 11.0).")

	def on_submit(self):
		if self.dye_lot and frappe.db.exists("Dye Lot", self.dye_lot):
			frappe.db.set_value("Dye Lot", self.dye_lot, "status", "Completed")
			qc_curr = frappe.db.get_value("Dye Lot", self.dye_lot, "qc_status")
			if qc_curr == "Pending QC":
				frappe.db.set_value("Dye Lot", self.dye_lot, "qc_status", "Accepted")
