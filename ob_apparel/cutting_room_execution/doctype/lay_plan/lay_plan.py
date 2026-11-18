# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.stock_utils import create_stock_entry, cancel_stock_entry, resolve_erpnext_item

class LayPlan(Document):
	def validate(self):
		if not self.rolls:
			frappe.throw(_("Lay Plan must contain at least one fabric roll."))

		from ob_apparel.fabric_inspection.gate_g4 import check_gate_g4_cutting_release
		for r in self.rolls:
			if r.fabric_roll:
				check_gate_g4_cutting_release(r.fabric_roll)
		
		total_wt = 0.0
		for r in self.rolls:
			start = flt(r.start_weight_kg)
			end = flt(r.end_weight_kg)
			if start <= 0.0:
				frappe.throw(_("Start weight must be greater than zero for roll {0}.").format(r.fabric_roll))
			if end >= start:
				frappe.throw(_("End / Remnant weight cannot exceed or equal start weight for roll {0}.").format(r.fabric_roll))
			cons = round(start - end, 2)
			r.consumed_weight_kg = cons
			total_wt += cons
		
		self.total_fabric_weight_kg = round(total_wt, 2)
		
		if self.marker:
			marker_length = flt(frappe.db.get_value("Marker Planning", self.marker, "marker_length_meters"))
			self.total_meters_spread = round(flt(self.total_plies) * marker_length, 2)

	def on_submit(self):
		stock_items = []
		
		for r in self.rolls:
			if not r.fabric_roll or not frappe.db.exists("Fabric Roll", r.fabric_roll):
				continue
				
			roll = frappe.get_doc("Fabric Roll", r.fabric_roll)
			# Update roll status and remnant weight
			end_wt = flt(r.end_weight_kg)
			if end_wt <= 0.0:
				roll.status = "Consumed"
				roll.net_weight_kg = 0.0
			else:
				roll.net_weight_kg = end_wt
			roll.save(ignore_permissions=True)

			# Resolve ERPNext Item
			item_code = resolve_erpnext_item("Fabric Item", roll.fabric_item)
			if item_code and roll.current_warehouse and flt(r.consumed_weight_kg) > 0:
				stock_items.append({
					"item_code": item_code,
					"qty": flt(r.consumed_weight_kg),
					"s_warehouse": roll.current_warehouse,
					"batch_no": getattr(roll, "erpnext_batch", None)
				})

		# Create standard ERPNext Material Issue
		if stock_items:
			se = create_stock_entry(
				stock_entry_type="Material Issue",
				items=stock_items,
				remarks=f"Fabric consumed on cutting table via Lay Plan {self.name}"
			)
			if se:
				self.db_set("stock_entry", se.name)

	def on_cancel(self):
		if self.stock_entry:
			cancel_stock_entry(self.stock_entry)
			self.db_set("stock_entry", None)

		# Restore Fabric Rolls to Available status and original start weight
		for r in self.rolls:
			if r.fabric_roll and frappe.db.exists("Fabric Roll", r.fabric_roll):
				roll = frappe.get_doc("Fabric Roll", r.fabric_roll)
				roll.status = "Available"
				roll.net_weight_kg = flt(r.start_weight_kg)
				roll.save(ignore_permissions=True)
