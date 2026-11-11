import frappe
from frappe.model.document import Document
from frappe.utils import flt

class OperatorSkillMatrix(Document):
	def validate(self):
		self.efficiency_rating_pct = flt(self.efficiency_rating_pct, 2)
		if self.efficiency_rating_pct <= 0 or self.efficiency_rating_pct > 200:
			frappe.throw("Efficiency Rating (%) must be between 1.0 and 200.0.")
