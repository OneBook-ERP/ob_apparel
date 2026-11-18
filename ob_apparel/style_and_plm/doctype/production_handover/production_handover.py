# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class ProductionHandover(Document):
	def validate(self):
		self.sync_recipe()
		self.validate_quantities()
		self.validate_gate_g3_sample_approval()
		self.fetch_tech_pack_specs()

	def sync_recipe(self):
		if self.approved_tech_pack and not self.approved_recipe:
			self.approved_recipe = self.approved_tech_pack
		elif self.approved_recipe and not self.approved_tech_pack:
			self.approved_tech_pack = self.approved_recipe

	def validate_quantities(self):
		if flt(self.order_quantity) <= 0:
			frappe.throw(_("Order Quantity must be greater than zero."))

	def validate_gate_g3_sample_approval(self):
		"""Hard Gate G3: Blocks handover to factory if buyer has not approved sample shirt."""
		if not self.approved_sample:
			frappe.throw(_("Approved Sample is required for Production Handover."))

		sapr = frappe.get_doc("Sample Approval", self.approved_sample)

		is_approved = (
			sapr.docstatus == 1
			and (
				sapr.gate_g3_status == "Gate G3 Approved"
				or sapr.status == "Approved"
				or sapr.fit_decision in ("Approved", "Approved with Comments")
				or sapr.buyer_decision in ("Passed", "Approved")
			)
		)

		if not is_approved:
			frappe.throw(
				_("Gate G3 Hard Gate: Handover to factory is blocked because Sample Approval '{0}' has not been approved by the buyer.").format(
					self.approved_sample
				)
			)

	def fetch_tech_pack_specs(self):
		if not self.approved_tech_pack:
			frappe.throw(_("Approved Recipe (Tech Pack) is required."))

		tp = frappe.get_doc("Tech Pack", self.approved_tech_pack)
		if tp.docstatus != 1 and tp.status != "Approved":
			frappe.throw(
				_("Tech Pack '{0}' must be submitted and approved before handover to factory.").format(
					self.approved_tech_pack
				)
			)

		self.stitch_spi = tp.stitch_spi or 12
		self.seam_type = tp.seam_spec or "4-Thread Overlock / Flatlock"
		self.factory_status = "Ready for Cutting"

	def on_submit(self):
		# Verify recipe is locked
		tp = frappe.get_doc("Tech Pack", self.approved_tech_pack)
		if tp.docstatus != 1:
			tp.submit()

		# Submitting unlocks the order for cutting
		self.status = "Handed Over to Factory"
		self.factory_status = "Cutting Unlocked"
