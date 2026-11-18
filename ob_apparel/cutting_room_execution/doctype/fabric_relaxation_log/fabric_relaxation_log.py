# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

from datetime import datetime
import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import (
	calculate_fabric_relaxation_hours,
	evaluate_relaxation_readiness
)


class FabricRelaxationLog(Document):
	def validate(self):
		if not self.fabric_roll:
			frappe.throw(_("Fabric Roll is mandatory."))

		if self.unroll_date and self.unroll_time and self.relax_end_date and self.relax_end_time:
			d1_str = f"{self.unroll_date} {self.unroll_time}"
			d2_str = f"{self.relax_end_date} {self.relax_end_time}"
			
			hours = calculate_fabric_relaxation_hours(d1_str, d2_str)
			self.total_relaxation_hours = hours
			
			req_hours = flt(self.required_relaxation_hours) or 24.0
			res = evaluate_relaxation_readiness(hours, req_hours)
			
			# Set both standard Excel status and legacy status
			self.status = res["status"]
			self.relaxation_status = res["legacy_status"]
		else:
			self.status = "Not Ready"
			self.relaxation_status = "Incomplete - Rejected"

	def on_submit(self):
		if self.fabric_roll and frappe.db.exists("Fabric Roll", self.fabric_roll):
			frappe.db.set_value(
				"Fabric Roll",
				self.fabric_roll,
				{
					"relaxation_status": self.status
				}
			)
