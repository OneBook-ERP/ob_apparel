# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.stock_utils import create_stock_entry, cancel_stock_entry
from ob_apparel.utils.conversions import validate_finishing_piece_count


class FinishingProcessCard(Document):
	def validate(self):
		if not self.passed_pieces and self.batch_qty:
			self.passed_pieces = self.batch_qty
		elif not self.batch_qty and self.passed_pieces:
			self.batch_qty = self.passed_pieces

		wo_qty = 0
		if self.work_order and frappe.db.exists("Work Order", self.work_order):
			wo_qty = int(frappe.db.get_value("Work Order", self.work_order, "qty") or 0)

		# Excel Row 307: Validate finished piece count against work order total
		res = validate_finishing_piece_count(
			self.passed_pieces,
			self.rework_pieces,
			wo_qty
		)

		self.batch_qty = res["total_finished"]
		self.ready_to_pack_qty = res["ready_to_pack_qty"]

	def on_submit(self):
		# Excel Row 308: Update ready-to-pack garment quantity on submit
		self.status = "Completed"
		self.db_set("status", "Completed")

		# Stock entry integration if warehouse exists
		fg_warehouse = frappe.db.get_value("Warehouse", {"warehouse_type": "Finished Goods"}, "name")
		if not fg_warehouse:
			fg_warehouse = frappe.db.get_value("Warehouse", {"is_group": 0}, "name")

		item_code = self.style
		if not frappe.db.exists("Item", item_code):
			item_code = frappe.db.get_value("Item", {"item_code": self.style}, "name")
		if not item_code:
			item_code = frappe.db.get_value("Item", {"is_stock_item": 1, "item_group": "Finished Goods"}, "name")

		if item_code and fg_warehouse and flt(self.ready_to_pack_qty) > 0 and not getattr(self, "stock_entry", None):
			se = create_stock_entry(
				stock_entry_type="Material Receipt",
				items=[{
					"item_code": item_code,
					"qty": flt(self.ready_to_pack_qty),
					"t_warehouse": fg_warehouse,
					"uom": "Nos"
				}],
				remarks=f"Garment Finishing Complete: {self.name} for Style {self.style}"
			)
			if se:
				self.db_set("stock_entry", se.name)

	def on_cancel(self):
		if getattr(self, "stock_entry", None):
			cancel_stock_entry(self.stock_entry)
			self.db_set("stock_entry", None)
