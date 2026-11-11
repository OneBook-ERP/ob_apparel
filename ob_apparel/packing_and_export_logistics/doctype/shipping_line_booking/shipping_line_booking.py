import frappe
from frappe.model.document import Document

class ShippingLineBooking(Document):
	def validate(self):
		if self.etd and self.eta and self.etd > self.eta:
			frappe.throw("ETD (Estimated Time of Departure) cannot be after ETA (Estimated Time of Arrival).")
