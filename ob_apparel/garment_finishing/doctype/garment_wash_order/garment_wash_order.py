import frappe
from frappe.model.document import Document

class GarmentWashOrder(Document):
	def validate(self):
		if self.order_quantity <= 0:
			frappe.throw("Order Quantity must be greater than zero.")
