import frappe
from frappe import _
from frappe.model.document import Document

class FibreOrigin(Document):
    def validate(self):
        if self.origin_code:
            self.origin_code = self.origin_code.strip().upper()
        if not self.origin_name:
            self.origin_name = self.origin_code
