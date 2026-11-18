# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import calculate_cut_bundle_quantity


class CutBundle(Document):
	def before_naming(self):
		self.set_barcode_if_missing()

	def before_insert(self):
		self.set_barcode_if_missing()

	def validate(self):
		self.validate_and_calculate_quantity()
		self.set_barcode_if_missing()

	def validate_and_calculate_quantity(self):
		start = int(self.ply_start or 0)
		end = int(self.ply_end or 0)

		# Excel Row 245: Write Python code to auto-calculate bundle pieces from start and end piece numbers
		if start > 0 and end >= start:
			self.quantity = calculate_cut_bundle_quantity(start, end)
		elif not self.quantity or self.quantity <= 0:
			frappe.throw(_("Bundle Quantity must be greater than zero, or Ply End must be greater than or equal to Ply Start."))

		if not self.status:
			self.status = "Created"

		if self.color and not self.colorway:
			self.colorway = self.color
		elif self.colorway and not self.color:
			self.color = self.colorway

		if not self.current_department:
			self.current_department = "Cutting Room"

	def set_barcode_if_missing(self):
		if not self.bundle_barcode:
			rnd = frappe.generate_hash(length=6).upper()
			order = self.cut_order or "CO"
			size = self.size or "STD"
			seq = self.bundle_sequence or 1
			self.bundle_barcode = f"BNDL-{order}-{size}-{seq}-{rnd}"

	def on_submit(self):
		# Excel Row 246: Generate bundle ticket status
		if self.status == "Available":
			self.status = "Cut"
			self.db_set("status", "Cut")
