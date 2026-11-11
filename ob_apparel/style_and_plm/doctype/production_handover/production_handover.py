# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

class ProductionHandover(Document):
	def validate(self):
		# 1. Fetch details from approved Tech Pack if available
		if self.approved_tech_pack:
			tp = frappe.get_doc("Tech Pack", self.approved_tech_pack)
			self.stitch_spi = getattr(tp, "stitch_spi", None)
			self.seam_type = getattr(tp, "seam_spec", None) or getattr(tp, "seam_type", None)
			if not self.style:
				self.style = tp.style

		# 2. Enforce Buyer Approval check (Gate G3 / Fit Approval)
		if self.approved_sample:
			sapr = frappe.get_doc("Sample Approval", self.approved_sample)
			if sapr.fit_decision not in ["Approved", "Approved with Comments"]:
				frappe.throw(
					_("Bulk Production cannot start without buyer approval. Sample Approval {0} decision is '{1}'.").format(
						self.approved_sample, sapr.fit_decision
					)
				)
			if sapr.sample_type == "Pre-Production (PP) Sample" and sapr.gate_g3_status != "Gate G3 Approved":
				frappe.throw(
					_("Gate G3 Violation: Pre-Production Sample must have 'Gate G3 Approved' status before bulk handover.")
				)

		if self.order_quantity <= 0:
			frappe.throw(_("Bulk Order Quantity must be greater than zero."))

	def before_submit(self):
		self.status = "Approved for Bulk Production"

	def on_submit(self):
		self.status = "Handed Over to Factory"
		# Update linked Customer Inquiry status if exists
		if self.customer_inquiry and frappe.db.exists("Customer Inquiry", self.customer_inquiry):
			frappe.db.set_value("Customer Inquiry", self.customer_inquiry, "status", "Approved / Converted to Order")
