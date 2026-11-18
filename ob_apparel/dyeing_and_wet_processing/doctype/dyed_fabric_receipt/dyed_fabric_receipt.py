# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, today
from ob_apparel.utils.conversions import calculate_dyeing_batch_yield


class DyedFabricReceipt(Document):
	def validate(self):
		self.validate_batch_card()
		self.validate_rolls()
		self.calculate_yield_and_loss()

	def validate_batch_card(self):
		if not self.dyeing_batch_card:
			frappe.throw(_("Dyeing Batch Card is mandatory."))

		batch = frappe.db.get_value(
			"Dyeing Batch Card",
			self.dyeing_batch_card,
			["total_batch_weight_kg", "target_shade", "qc_status", "status"],
			as_dict=True
		)
		if not batch:
			frappe.throw(_("Invalid Dyeing Batch Card: {0}").format(self.dyeing_batch_card))

		if not self.greige_batch_weight_kg:
			self.greige_batch_weight_kg = batch.total_batch_weight_kg
		if not self.target_shade:
			self.target_shade = batch.target_shade

		if not self.receipt_date:
			self.receipt_date = today()

		# Excel Row 224: Strictly block receipt if batch inspection result is Hold or Reject or not Approved
		if batch.qc_status != "Approved":
			frappe.throw(
				_("QC Gate Block: Cannot create Dyed Fabric Receipt because Dyeing Batch Card '{0}' QC status is '{1}'. Only 'Approved' batches can be received.").format(
					self.dyeing_batch_card, batch.qc_status
				)
			)

	def validate_rolls(self):
		if not self.rolls:
			frappe.throw(_("Dyed Fabric Receipt must contain at least one finished dyed fabric roll."))

		seen_barcodes = set()
		for item in self.rolls:
			if not item.finished_roll_barcode:
				frappe.throw(_("Finished Roll Barcode is required for all received rolls."))

			if item.finished_roll_barcode in seen_barcodes:
				frappe.throw(
					_("Duplicate barcode error: Roll barcode '{0}' appears multiple times.").format(
						item.finished_roll_barcode
					)
				)
			seen_barcodes.add(item.finished_roll_barcode)

			if flt(item.finished_net_weight_kg) <= 0:
				frappe.throw(_("Roll '{0}' finished net weight must be greater than zero.").format(item.finished_roll_barcode))

	def calculate_yield_and_loss(self):
		tot_fin = 0.0
		for item in (self.rolls or []):
			tot_fin += flt(item.finished_net_weight_kg)

		self.finished_batch_weight_kg = round(tot_fin, 3)

		# Excel Row 225: Auto-calculate batch yield and weight loss %
		if flt(self.greige_batch_weight_kg) > 0:
			res = calculate_dyeing_batch_yield(self.greige_batch_weight_kg, self.finished_batch_weight_kg)
			self.batch_yield_pct = res["yield_pct"]
			self.process_weight_loss_pct = res["process_loss_pct"]
		else:
			self.batch_yield_pct = 0.0
			self.process_weight_loss_pct = 0.0

	def on_submit(self):
		self.status = "Received"
		self.db_set("status", "Received")

		# Excel Row 226: Mark source greige fabric rolls as Consumed / Dyed
		for item in (self.rolls or []):
			if item.source_greige_roll and frappe.db.exists("Fabric Roll", item.source_greige_roll):
				frappe.db.set_value(
					"Fabric Roll",
					item.source_greige_roll,
					{
						"status": "Consumed"
					}
				)

		# Update Dyeing Batch Card to Closed
		if self.dyeing_batch_card:
			frappe.db.set_value(
				"Dyeing Batch Card",
				self.dyeing_batch_card,
				"status",
				"Closed"
			)

	def on_cancel(self):
		self.status = "Cancelled"
		self.db_set("status", "Cancelled")
		# Reset roll status
		for item in (self.rolls or []):
			if item.source_greige_roll and frappe.db.exists("Fabric Roll", item.source_greige_roll):
				frappe.db.set_value(
					"Fabric Roll",
					item.source_greige_roll,
					"status",
					"Available"
				)
