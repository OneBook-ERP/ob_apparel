import frappe
from frappe.model.document import Document

class ExportDocumentChecklist(Document):
	def validate(self):
		if self.commercial_invoice_verified and self.customs_shipping_bill_ready and self.bill_of_lading_confirmed and self.certificate_of_origin_ready:
			self.gate_out_clearance = "Cleared for Gate-Out"
		else:
			self.gate_out_clearance = "Blocked - Docs Missing"

	def before_submit(self):
		if self.gate_out_clearance != "Cleared for Gate-Out":
			frappe.throw("Cannot submit Export Document Checklist: All statutory documents must be verified before Gate-Out.")
