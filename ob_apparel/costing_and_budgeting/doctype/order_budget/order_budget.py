# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import validate_order_budget_margin


class OrderBudget(Document):
	def validate(self):
		self.pull_from_references()
		self.calculate_budget_totals()
		self.validate_margin_hard_gate()

	def pull_from_references(self):
		# Pull total order value from Sales Order
		if self.sales_order and (not self.total_order_value or flt(self.total_order_value) <= 0.0):
			so_val = frappe.db.get_value("Sales Order", self.sales_order, "base_grand_total")
			if not so_val:
				so_val = frappe.db.get_value("Sales Order", self.sales_order, "grand_total")
			if so_val:
				self.total_order_value = flt(so_val)

		# Pull budget numbers from Pre Costing Sheet if present
		if self.costing_sheet and not self.budgeted_fabric_cost and not self.budgeted_trim_cost:
			cs = frappe.get_doc("Pre Costing Sheet", self.costing_sheet)
			qty = flt(self.order_quantity) or flt(cs.order_quantity) or 1.0
			self.budgeted_fabric_cost = round(flt(cs.total_fabric_cost) * qty, 2)
			self.budgeted_trim_cost = round(flt(cs.total_trim_cost) * qty, 2)
			self.budgeted_cm_cost = round(flt(cs.total_cm_cost) * qty, 2)

	def calculate_budget_totals(self):
		fab = flt(self.budgeted_fabric_cost)
		trim = flt(self.budgeted_trim_cost)
		cm = flt(self.budgeted_cm_cost)
		total = round(fab + trim + cm, 2)
		self.total_budget = total

		actual = flt(self.actual_cost_incurred)
		self.variance = round(actual - total, 2)
		if actual > total and self.docstatus == 1:
			self.status = "Over-Budget Alert"

	def validate_margin_hard_gate(self):
		# Excel Row 292-293: Hard Gate blocks saving if gross profit margin is below threshold
		val = flt(self.total_order_value)
		if val > 0.0:
			thresh = flt(self.minimum_margin_threshold) if self.minimum_margin_threshold is not None else 15.0
			res = validate_order_budget_margin(val, self.total_budget, thresh)
			self.gross_profit_amount = res["margin_amount"]
			self.gross_profit_margin_pct = res["margin_pct"]

	def on_submit(self):
		# Excel Row 294: Submitting locks budget against Sales Order
		self.status = "Locked against Sales Order"
