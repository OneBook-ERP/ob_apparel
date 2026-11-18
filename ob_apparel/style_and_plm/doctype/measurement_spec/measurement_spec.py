# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class MeasurementSpec(Document):
	def validate(self):
		if flt(self.target_dimension_cm) <= 0.0:
			frappe.throw(_("Measurement numbers must be greater than zero. Target (cm) must be > 0."))
		if self.tolerance_plus_minus_cm is None or flt(self.tolerance_plus_minus_cm) <= 0.0:
			self.tolerance_plus_minus_cm = 0.5
