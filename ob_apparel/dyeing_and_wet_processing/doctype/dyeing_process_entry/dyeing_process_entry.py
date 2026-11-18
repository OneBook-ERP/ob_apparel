# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, time_diff_in_seconds
from ob_apparel.utils.conversions import validate_dyeing_stage_sequence


class DyeingProcessEntry(Document):
	def validate(self):
		self.validate_parameters()
		self.validate_sequence()
		self.calculate_duration()

	def validate_parameters(self):
		if not self.dyeing_batch_card:
			frappe.throw(_("Dyeing Batch Card is mandatory."))

		if flt(self.bath_temperature_c) <= 0:
			frappe.throw(_("Bath Temperature must be greater than zero."))

		ph = flt(self.bath_ph)
		if ph < 1.0 or ph > 14.0:
			frappe.throw(_("Bath pH must be between 1.0 and 14.0 (acidic to alkaline range)."))

	def validate_sequence(self):
		# Fetch all previous stages executed for this batch card
		prev_stages = frappe.db.sql_list(
			"""
			SELECT stage_name FROM `tabDyeing Process Entry`
			WHERE dyeing_batch_card = %s AND name != %s AND docstatus = 1
			ORDER BY creation asc
			""",
			(self.dyeing_batch_card, self.name or "")
		)

		validate_dyeing_stage_sequence(prev_stages, self.stage_name)

	def calculate_duration(self):
		if self.start_time and self.end_time:
			diff_sec = time_diff_in_seconds(self.end_time, self.start_time)
			if diff_sec > 0:
				self.cycle_duration_min = int(round(diff_sec / 60.0))

	def on_submit(self):
		self.status = "Completed"
		self.db_set("status", "Completed")

		# If stage is Unloading, update batch card status
		if self.stage_name == "Unloading" and self.dyeing_batch_card:
			frappe.db.set_value(
				"Dyeing Batch Card",
				self.dyeing_batch_card,
				"status",
				"Dyeing Completed"
			)

	def on_cancel(self):
		self.status = "Cancelled"
		self.db_set("status", "Cancelled")
