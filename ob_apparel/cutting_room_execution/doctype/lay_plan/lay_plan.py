# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.stock_utils import create_stock_entry, cancel_stock_entry, resolve_erpnext_item
from ob_apparel.utils.conversions import calculate_lay_plan_remnants


class LayPlan(Document):
	def before_validate(self):
		if not self.style and self.marker:
			self.style = frappe.db.get_value("Marker Planning", self.marker, "style")

	def validate(self):
		if not self.rolls:
			frappe.throw(_("Lay Plan must contain at least one fabric roll."))

		from ob_apparel.fabric_inspection.gate_g4 import check_gate_g4_cutting_release
		for r in self.rolls:
			if r.fabric_roll:
				check_gate_g4_cutting_release(r.fabric_roll)

		# Ponytail batch pre-fetch: eliminate N+1 queries for fabric rolls and relaxation logs
		roll_ids = list({r.fabric_roll for r in (self.rolls or []) if r.fabric_roll})
		roll_map = {d.name: d for d in frappe.get_all("Fabric Roll", filters={"name": ["in", roll_ids]}, fields=["name", "relaxation_status", "length_meters"])} if roll_ids else {}
		relax_map = {}
		if roll_ids:
			for lg in frappe.get_all("Fabric Relaxation Log", filters={"fabric_roll": ["in", roll_ids], "docstatus": 1}, fields=["name", "fabric_roll", "status", "relaxation_status", "total_relaxation_hours"], order_by="creation desc"):
				if lg.fabric_roll not in relax_map:
					relax_map[lg.fabric_roll] = lg

		# Excel Row 239: Write Python validation to block rolls if relaxation status is Not Ready
		for r in self.rolls:
			if not r.fabric_roll:
				continue
			log = relax_map.get(r.fabric_roll)
			if log:
				if log.status == "Not Ready" or log.relaxation_status == "Incomplete - Rejected":
					frappe.throw(
						_("Relaxation Gate Block: Fabric Roll '{0}' is 'Not Ready' (rested {1} hrs). Minimum 24 hours required before spreading.").format(
							r.fabric_roll, log.total_relaxation_hours or 0
						)
					)
			else:
				roll_info = roll_map.get(r.fabric_roll)
				roll_relax = getattr(roll_info, "relaxation_status", None) if roll_info else None
				if roll_relax in ("Not Ready", "Incomplete - Rejected"):
					frappe.throw(
						_("Relaxation Gate Block: Fabric Roll '{0}' is 'Not Ready' for cutting.").format(r.fabric_roll)
					)

		marker_length = flt(frappe.db.get_value("Marker Planning", self.marker, "marker_length_meters")) if self.marker else 0.0

		total_wt = 0.0
		total_plies = 0
		for r in self.rolls:
			start = flt(r.start_weight_kg)
			end = flt(r.end_weight_kg)
			if start <= 0.0:
				frappe.throw(_("Start weight must be greater than zero for roll {0}.").format(r.fabric_roll))
			if end > start:
				frappe.throw(_("End / Remnant weight cannot exceed start weight for roll {0}.").format(r.fabric_roll))
			cons = round(start - end, 2)
			r.consumed_weight_kg = cons
			total_wt += cons
			total_plies += int(r.plies_spread or 0)

			# Excel Row 238: Calculate used meters and remaining remnant meters per roll
			if not r.roll_meters and r.fabric_roll:
				roll_info = roll_map.get(r.fabric_roll)
				r.roll_meters = flt(getattr(roll_info, "length_meters", 0.0)) if roll_info else 0.0

			if not r.used_meters and r.plies_spread and marker_length > 0:
				r.used_meters = round(r.plies_spread * marker_length, 2)

			if flt(r.roll_meters) > 0 and r.used_meters:
				r.remnant_meters = calculate_lay_plan_remnants(r.roll_meters, r.used_meters)
			elif flt(r.roll_meters) > 0:
				r.remnant_meters = flt(r.roll_meters)

		self.total_fabric_weight_kg = round(total_wt, 2)
		if total_plies > 0 and not self.total_plies:
			self.total_plies = total_plies

		if self.marker:
			self.total_meters_spread = round(flt(self.total_plies or total_plies) * marker_length, 2)

	def on_submit(self):
		stock_items = []

		for r in self.rolls:
			if not r.fabric_roll or not frappe.db.exists("Fabric Roll", r.fabric_roll):
				continue

			roll = frappe.get_doc("Fabric Roll", r.fabric_roll)
			end_wt = flt(r.end_weight_kg)
			if end_wt <= 0.0:
				roll.status = "Consumed"
				roll.net_weight_kg = 0.0
			else:
				roll.net_weight_kg = end_wt

			# Excel Row 240: Deduct used meters from Fabric Roll stock on submit
			if flt(r.used_meters) > 0:
				curr_len = flt(roll.length_meters or 0)
				new_len = max(0.0, round(curr_len - flt(r.used_meters), 2))
				roll.length_meters = new_len
				if new_len <= 0.0:
					roll.status = "Consumed"

			roll.save(ignore_permissions=True)

			# Resolve ERPNext Item
			item_code = roll.fabric_item if (roll.fabric_item and frappe.db.exists("Item", roll.fabric_item)) else resolve_erpnext_item("Fabric Type", roll.fabric_type)
			if item_code and roll.current_warehouse and flt(r.consumed_weight_kg) > 0:
				batch_id = frappe.db.get_value("Fabric Lot", roll.fabric_lot, "erpnext_batch") if roll.fabric_lot else None
				if not batch_id and roll.fabric_lot:
					batch_id = roll.fabric_lot
				stock_items.append({
					"item_code": item_code,
					"qty": flt(r.consumed_weight_kg),
					"s_warehouse": roll.current_warehouse,
					"batch_no": batch_id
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
				if flt(r.roll_meters) > 0:
					roll.length_meters = flt(r.roll_meters)
				roll.save(ignore_permissions=True)
