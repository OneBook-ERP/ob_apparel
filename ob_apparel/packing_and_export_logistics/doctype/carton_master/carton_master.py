import frappe
from frappe.model.document import Document
from frappe.utils import flt

class CartonMaster(Document):
	def validate(self):
		self.cbm = flt((flt(self.length_cm) * flt(self.width_cm) * flt(self.height_cm)) / 1000000.0, 4)
