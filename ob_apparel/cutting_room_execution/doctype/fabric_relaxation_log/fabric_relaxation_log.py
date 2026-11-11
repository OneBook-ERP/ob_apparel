# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

from datetime import datetime
import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class FabricRelaxationLog(Document):
	def validate(self):
		if self.unroll_date and self.unroll_time and self.relax_end_date and self.relax_end_time:
			d1_str = f"{self.unroll_date} {self.unroll_time}"
			d2_str = f"{self.relax_end_date} {self.relax_end_time}"
			
			t1 = datetime.strptime(d1_str[:19], "%Y-%m-%d %H:%M:%S")
			t2 = datetime.strptime(d2_str[:19], "%Y-%m-%d %H:%M:%S")
			
			diff_sec = (t2 - t1).total_seconds()
			if diff_sec < 0:
				frappe.throw(_("Relaxation End Time cannot be before Unroll Time."))
			
			hours = round(diff_sec / 3600.0, 2)
			self.total_relaxation_hours = hours
			
			req_hours = flt(self.required_relaxation_hours) or 24.0
			if hours < req_hours:
				self.relaxation_status = "Incomplete - Rejected"
			else:
				self.relaxation_status = "Completed - Sufficient"
