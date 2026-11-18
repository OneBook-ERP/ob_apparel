# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class MarkerPlanning(Document):
	def before_naming(self):
		if self.marker_code:
			self.marker_code = self.marker_code.strip().upper()

	def before_insert(self):
		if self.marker_code:
			self.marker_code = self.marker_code.strip().upper()

	def validate(self):
		# Excel Row 236: Auto-capitalize marker code on save
		if self.marker_code:
			self.marker_code = self.marker_code.strip().upper()

		# Sync garments_per_layer and total_garments_in_marker
		if self.garments_per_layer and not self.total_garments_in_marker:
			self.total_garments_in_marker = self.garments_per_layer
		elif self.total_garments_in_marker and not self.garments_per_layer:
			self.garments_per_layer = self.total_garments_in_marker

		# Excel Row 235: Validate marker length > 0 and pieces > 0
		if flt(self.marker_length_meters) <= 0:
			frappe.throw(_("Marker Length (meters) must be greater than zero."))

		pieces = int(self.garments_per_layer or self.total_garments_in_marker or 0)
		if pieces <= 0:
			frappe.throw(_("Garments per Layer in marker must be greater than zero."))
