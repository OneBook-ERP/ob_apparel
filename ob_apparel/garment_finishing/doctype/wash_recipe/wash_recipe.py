import frappe
from frappe.model.document import Document

class WashRecipe(Document):
	def validate(self):
		if self.cycle_minutes <= 0:
			frappe.throw("Cycle Minutes must be greater than zero.")
