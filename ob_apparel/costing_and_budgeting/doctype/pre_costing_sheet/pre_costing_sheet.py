# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import (
	calculate_fabric_cost_with_wastage,
	calculate_garment_fob_price
)


class PreCostingSheet(Document):
	def validate(self):
		self.calculate_materials()
		self.sync_cm_cost()
		self.calculate_fob_price()

	def calculate_materials(self):
		fab_total = 0.0
		for f in (self.fabrics or []):
			cons = flt(f.consumption_meters)
			rate = flt(f.rate_per_meter)
			w_pct = flt(f.wastage_pct) if f.wastage_pct is not None else 5.0
			res = calculate_fabric_cost_with_wastage(cons, rate, w_pct)
			f.total_cost = res["total_cost"]
			fab_total += f.total_cost
		self.total_fabric_cost = round(fab_total, 4)

		trim_total = 0.0
		for t in (self.trims or []):
			cons = flt(t.consumption)
			rate = flt(t.rate)
			if cons < 0.0 or rate < 0.0:
				frappe.throw(_("Trim consumption and rate cannot be negative."))
			line_cost = round(cons * rate, 4)
			t.total_cost = line_cost
			trim_total += line_cost
		self.total_trim_cost = round(trim_total, 4)

		# Row 287: Total raw material cost per garment calculates automatically
		self.total_material_cost = round(self.total_fabric_cost + self.total_trim_cost, 4)

	def sync_cm_cost(self):
		if self.operation_breakdown and (not self.total_cm_cost or flt(self.total_cm_cost) <= 0.0):
			ob_cost = frappe.db.get_value("Operation Breakdown", self.operation_breakdown, "total_cm_cost")
			if ob_cost:
				self.total_cm_cost = flt(ob_cost)

	def calculate_fob_price(self):
		mat_cost = flt(self.total_material_cost)
		cm_cost = flt(self.total_cm_cost)
		wash_cost = flt(self.wash_print_cost) + flt(self.other_costs)
		oh_pct = flt(self.factory_overhead_pct)
		margin_pct = flt(self.margin_pct) if self.margin_pct is not None else 15.0

		res = calculate_garment_fob_price(
			material_cost=mat_cost,
			cm_cost=cm_cost,
			wash_print_cost=wash_cost,
			factory_overhead_pct=oh_pct,
			profit_margin_pct=margin_pct
		)

		self.overhead_amount = res["overhead_amount"]
		self.profit_amount = res["profit_amount"]
		self.fob_price = res["fob_price"]

	def on_submit(self):
		# Row 291: Write code to set status to Approved and lock cost sheet on submit
		self.status = "Approved"
