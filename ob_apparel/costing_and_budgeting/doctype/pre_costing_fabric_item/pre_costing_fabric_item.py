# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import calculate_fabric_cost_with_wastage


class PreCostingFabricItem(Document):
	def validate(self):
		cons = flt(self.consumption_meters)
		rate = flt(self.rate_per_meter)
		w_pct = flt(self.wastage_pct) if self.wastage_pct is not None else 5.0
		res = calculate_fabric_cost_with_wastage(cons, rate, w_pct)
		self.total_cost = res["total_cost"]
