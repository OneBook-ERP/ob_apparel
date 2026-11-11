# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class LayPlan(Document):
	def validate(self):
		if not self.rolls:
			frappe.throw(_("Lay Plan must contain at least one fabric roll."))
		
		total_wt = 0.0
		for r in self.rolls:
			start = flt(r.start_weight_kg)
			end = flt(r.end_weight_kg)
			if start <= 0.0:
				frappe.throw(_("Start weight must be greater than zero for roll {0}.").format(r.fabric_roll))
			if end >= start:
				frappe.throw(_("End / Remnant weight cannot exceed or equal start weight for roll {0}.").format(r.fabric_roll))
			cons = round(start - end, 2)
			r.consumed_weight_kg = cons
			total_wt += cons
		
		self.total_fabric_weight_kg = round(total_wt, 2)
		
		if self.marker:
			marker_length = flt(frappe.db.get_value("Marker Planning", self.marker, "marker_length_meters"))
			self.total_meters_spread = round(flt(self.total_plies) * marker_length, 2)
