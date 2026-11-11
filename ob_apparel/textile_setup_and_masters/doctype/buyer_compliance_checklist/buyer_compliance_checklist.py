import frappe
from frappe.model.document import Document

class BuyerComplianceChecklist(Document):
	def validate(self):
		if self.needle_detection_required and self.rsl_mrsl_tested and self.barcode_scan_packing_verified:
			self.status = "Compliant - Ready for Dispatch"
		else:
			self.status = "Pending Verification"
