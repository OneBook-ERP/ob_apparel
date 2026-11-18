# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, today


class JobWorkChallan(Document):
	def validate(self):
		self.validate_vendor_and_process()
		self.validate_bundles()
		self.calculate_totals()

	def validate_vendor_and_process(self):
		# Sync supplier and legacy vendor
		if self.supplier and not self.vendor:
			self.vendor = self.supplier
		elif self.vendor and not self.supplier:
			self.supplier = self.vendor

		# Sync job_work_process and operation_type
		if self.job_work_process and not self.operation_type:
			self.operation_type = self.job_work_process
		elif self.operation_type and not self.job_work_process:
			self.job_work_process = self.operation_type

		# Excel Row 296: Vendor and process type are mandatory
		if not self.supplier and not self.vendor:
			frappe.throw(_("Subcontractor / Vendor is mandatory for Job Work Challan."))
		if not self.job_work_process and not self.operation_type:
			frappe.throw(_("Job Work Process type is mandatory."))

		if not self.dispatch_date:
			self.dispatch_date = today()

	def validate_bundles(self):
		if not self.items:
			frappe.throw(_("Job Work Challan must contain at least one Cut Bundle item."))

		seen_bundles = set()
		for item in self.items:
			barcode = item.bundle_barcode
			if not barcode:
				continue

			# Excel Row 297: Prevent duplicate bundle selection
			if barcode in seen_bundles:
				frappe.throw(
					_("Duplicate bundle error: Bundle '{0}' is selected more than once in this challan.").format(barcode)
				)
			seen_bundles.add(barcode)

			# Excel Row 296-297: Only cut bundles in 'Available' status can be selected
			if frappe.db.exists("Cut Bundle", barcode):
				bundle_status = frappe.db.get_value("Cut Bundle", barcode, "status")
				allowed_statuses = ("Available", "Cut")
				if bundle_status not in allowed_statuses:
					frappe.throw(
						_("Bundle Status Violation: Cut Bundle '{0}' has status '{1}'. Only bundles in 'Available' or 'Cut' status can be dispatched.").format(
							barcode, bundle_status
						)
					)

	def calculate_totals(self):
		self.total_bundles = len(self.items or [])
		self.total_panels = sum((int(d.panel_count) for d in self.items if d.panel_count), 0)
		self.total_weight_kg = flt(sum(flt(d.gross_weight_kg) for d in self.items), 2)

	def on_submit(self):
		self.status = "Dispatched"
		# Excel Row 298: Update Cut Bundle location and status to 'At Subcontractor' on submit
		for item in self.items:
			if item.bundle_barcode and frappe.db.exists("Cut Bundle", item.bundle_barcode):
				frappe.db.set_value(
					"Cut Bundle",
					item.bundle_barcode,
					{
						"status": "At Subcontractor",
						"current_department": "Subcontractor"
					}
				)

	def on_cancel(self):
		self.status = "Cancelled"
		for item in self.items:
			if item.bundle_barcode and frappe.db.exists("Cut Bundle", item.bundle_barcode):
				frappe.db.set_value(
					"Cut Bundle",
					item.bundle_barcode,
					{
						"status": "Cut",
						"current_department": "Cutting Room"
					}
				)
