# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class PreCostingSheet(Document):
	def validate(self):
		fab_total = 0.0
		for f in self.fabrics:
			cons = flt(f.consumption_meters)
			rate = flt(f.rate_per_meter)
			wastage = flt(f.wastage_pct)
			line_cost = round(cons * rate * (1.0 + (wastage / 100.0)), 4)
			f.total_cost = line_cost
			fab_total += line_cost
		self.total_fabric_cost = round(fab_total, 4)

		trim_total = 0.0
		for t in self.trims:
			cons = flt(t.consumption)
			rate = flt(t.rate)
			line_cost = round(cons * rate, 4)
			t.total_cost = line_cost
			trim_total += line_cost
		self.total_trim_cost = round(trim_total, 4)

		cm = flt(self.total_cm_cost)
		other = flt(self.other_costs)
		subtotal = self.total_fabric_cost + self.total_trim_cost + cm + other

		margin = flt(self.margin_pct)
		if margin >= 100.0:
			frappe.throw(_("Profit Margin % cannot be 100% or greater."))
		
		# FOB Price = Cost / (1 - Margin%)
		if margin > 0.0:
			self.fob_price = round(subtotal / (1.0 - (margin / 100.0)), 2)
		else:
			self.fob_price = round(subtotal, 2)

	def on_submit(self):
		self.status = "Approved"
