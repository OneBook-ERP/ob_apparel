# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt

class DyeLot(Document):
	def validate(self):
		if flt(self.total_fabric_weight_kg) <= 0:
			frappe.throw('Total Fabric Weight must be greater than zero kg.')

		# Gate G2 Clearance Enforcement
		if self.lab_dip:
			dip = frappe.get_doc('Lab Dip', self.lab_dip)
			if flt(dip.delta_e) > 0.8 or dip.approval_status != 'Approved':
				frappe.throw(f'Gate G2 Block: Dye Lot cannot be scheduled without an approved Lab Dip with dE <= 0.80 (Current dE: {dip.delta_e:.3f}, Status: {dip.approval_status}).')

		lr = flt(self.liquor_ratio_numeric) or 8.0
		self.total_liquor_litres = flt(self.total_fabric_weight_kg) * lr

		# Calculate dispensing totals from recipe items
		if self.recipe:
			recipe_doc = frappe.get_doc('Dyeing Recipe', self.recipe)
			dye_mass = 0.0
			aux_mass = 0.0
			for item in recipe_doc.get('items', []):
				val = flt(item.concentration_value)
				if item.concentration_type == '% owf':
					mass = (val / 100.0) * flt(self.total_fabric_weight_kg)
				else: # g/l
					mass = (val * self.total_liquor_litres) / 1000.0

				if item.ingredient_category == 'Dyestuff':
					dye_mass += mass
				else:
					aux_mass += mass
			self.total_dyestuff_kg = flt(dye_mass, 4)
			self.total_auxiliaries_kg = flt(aux_mass, 4)
