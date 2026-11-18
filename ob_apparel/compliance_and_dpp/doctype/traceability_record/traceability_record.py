# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class TraceabilityRecord(Document):
	def validate(self):
		# Auto-resolve chain if barcode or carton is specified
		if self.search_barcode:
			# Check if it matches a Packing Carton
			if not self.packing_carton and frappe.db.exists("Packing Carton", {"carton_number": self.search_barcode}):
				self.packing_carton = frappe.db.get_value("Packing Carton", {"carton_number": self.search_barcode}, "name")
			elif not self.packing_carton and frappe.db.exists("Packing Carton", self.search_barcode):
				self.packing_carton = self.search_barcode

			# Check if it matches a Cut Bundle
			if not self.cut_bundle and frappe.db.exists("Cut Bundle", {"bundle_barcode": self.search_barcode}):
				self.cut_bundle = frappe.db.get_value("Cut Bundle", {"bundle_barcode": self.search_barcode}, "name")

		# If packing carton is linked, resolve backwards
		if self.packing_carton:
			ctn = frappe.get_doc("Packing Carton", self.packing_carton)
			if not self.style and ctn.style:
				self.style = ctn.style
			if not self.cut_bundle and ctn.cut_bundle:
				self.cut_bundle = ctn.cut_bundle
			if not self.export_shipment and ctn.export_shipment:
				self.export_shipment = ctn.export_shipment

		# If cut bundle is linked, resolve fabric roll and yarn
		if self.cut_bundle:
			bndl = frappe.get_doc("Cut Bundle", self.cut_bundle)
			if not self.style and bndl.style:
				self.style = bndl.style
			if not self.fabric_roll and hasattr(bndl, "fabric_roll") and bndl.fabric_roll:
				self.fabric_roll = bndl.fabric_roll

		# Generate readable traceback summary
		self.summary_report = (
			f"Supply Chain Trace Verification:\n"
			f"• Style: {self.style or 'N/A'}\n"
			f"• Carton: {self.packing_carton or 'N/A'}\n"
			f"• Bundle: {self.cut_bundle or 'N/A'}\n"
			f"• Fabric Roll: {self.fabric_roll or 'N/A'}\n"
			f"• Dye Batch: {self.dye_batch or 'N/A'}\n"
			f"• Yarn Lot: {self.yarn_lot or 'N/A'}\n"
			f"• Cotton Bale: {self.cotton_bale_lot or 'N/A'}\n"
			f"• Shipment: {self.export_shipment or 'N/A'}\n"
			f"Status: {self.trace_status}"
		)
