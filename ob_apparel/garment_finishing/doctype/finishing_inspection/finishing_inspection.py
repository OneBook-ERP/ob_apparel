import frappe
from frappe.model.document import Document

class FinishingInspection(Document):
	def validate(self):
		if self.spot_stain_count > 0 or not self.measurement_ok or self.hand_feel_status == "Stiff - Rejected":
			self.status = "Failed"
		else:
			self.status = "Passed"
