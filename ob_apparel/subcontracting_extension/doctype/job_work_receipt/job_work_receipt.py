# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, today
from ob_apparel.utils.conversions import (
	validate_job_work_panel_reconciliation,
	calculate_job_work_debit_amount
)


class JobWorkReceipt(Document):
	def validate(self):
		self.sync_from_challan()
		self.validate_reconciliation_and_debit()

	def sync_from_challan(self):
		if not self.job_work_challan:
			frappe.throw(_("Job Work Challan reference is required."))

		ch = frappe.get_doc("Job Work Challan", self.job_work_challan)
		if not self.total_issued_panels:
			self.total_issued_panels = ch.total_panels
		if not self.supplier:
			self.supplier = ch.supplier or ch.vendor
		if not self.receipt_date:
			self.receipt_date = today()

	def validate_reconciliation_and_debit(self):
		# Excel Row 299-300: Received panels plus damaged panels must equal total issued panels
		validate_job_work_panel_reconciliation(
			self.total_issued_panels,
			self.received_panels or 0,
			self.rejected_panels or 0
		)

		# Auto-calculate debit amount for rejected panels
		self.debit_amount = calculate_job_work_debit_amount(
			self.rejected_panels or 0,
			self.panel_cost or 0.0
		)

	def on_submit(self):
		self.status = "Received & Verified"

		# Update Job Work Challan status to Received
		if self.job_work_challan and frappe.db.exists("Job Work Challan", self.job_work_challan):
			frappe.db.set_value("Job Work Challan", self.job_work_challan, "status", "Received")

		# Excel Row 301: Update Cut Bundle status to 'Ready for Sewing' on submit
		ch = frappe.get_doc("Job Work Challan", self.job_work_challan)
		for item in ch.items:
			if item.bundle_barcode and frappe.db.exists("Cut Bundle", item.bundle_barcode):
				frappe.db.set_value(
					"Cut Bundle",
					item.bundle_barcode,
					{
						"status": "Ready for Sewing",
						"current_department": "Sewing Line"
					}
				)

		# Auto-create Job Work Damage Claim if rejected panels exist
		if (self.rejected_panels or 0) > 0 and flt(self.debit_amount) > 0:
			claim = frappe.get_doc({
				"doctype": "Job Work Damage Claim",
				"job_work_challan": self.job_work_challan,
				"vendor": str(self.supplier or ""),
				"damaged_panels": self.rejected_panels,
				"damage_type": self.damage_reason or "Print Misregistration",
				"claim_amount": self.debit_amount,
				"remarks": f"Auto-generated debit claim from Job Work Receipt {self.name}"
			}).insert(ignore_permissions=True)
			claim.submit()

	def on_cancel(self):
		self.status = "Cancelled"
		if self.job_work_challan and frappe.db.exists("Job Work Challan", self.job_work_challan):
			frappe.db.set_value("Job Work Challan", self.job_work_challan, "status", "Dispatched")

		ch = frappe.get_doc("Job Work Challan", self.job_work_challan)
		for item in ch.items:
			if item.bundle_barcode and frappe.db.exists("Cut Bundle", item.bundle_barcode):
				frappe.db.set_value(
					"Cut Bundle",
					item.bundle_barcode,
					{
						"status": "At Subcontractor",
						"current_department": "Subcontractor"
					}
				)
