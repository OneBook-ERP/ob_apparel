# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt

class DyeingRecipe(Document):
	def validate(self):
		if self.liquor_ratio:
			try:
				parts = self.liquor_ratio.split(':')
				self.liquor_ratio_numeric = flt(parts[1]) / flt(parts[0])
			except Exception:
				self.liquor_ratio_numeric = 8.0
		if not self.get('items'):
			frappe.throw('Dyeing Recipe must contain at least one dyestuff or chemical item.')
		for item in self.get('items', []):
			if flt(item.concentration_value) <= 0:
				frappe.throw(f'Concentration value for item {item.item_code} must be greater than zero.')
