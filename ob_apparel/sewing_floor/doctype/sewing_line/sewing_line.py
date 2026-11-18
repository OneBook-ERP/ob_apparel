# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class SewingLine(Document):
	def before_naming(self):
		if self.line_code:
			self.line_code = self.line_code.strip().upper()

	def before_insert(self):
		if self.line_code:
			self.line_code = self.line_code.strip().upper()

	def validate(self):
		if self.line_code:
			self.line_code = self.line_code.strip().upper()

		# Sync status and is_active
		if self.status == "Inactive":
			self.is_active = 0
		elif self.status == "Active":
			self.is_active = 1
		elif self.is_active:
			self.status = "Active"
		else:
			self.status = "Inactive"

		# Sync capacities
		if self.daily_capacity and not self.standard_daily_capacity:
			self.standard_daily_capacity = self.daily_capacity
		elif self.standard_daily_capacity and not self.daily_capacity:
			self.daily_capacity = self.standard_daily_capacity

		if self.daily_capacity and int(self.daily_capacity) <= 0:
			frappe.throw(_("Daily Capacity must be greater than zero."))

		if self.workstation_count and int(self.workstation_count) <= 0:
			frappe.throw(_("Workstations Count must be greater than zero."))
