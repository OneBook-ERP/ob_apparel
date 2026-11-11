import frappe
from frappe.model.document import Document

class YarnIssueItem(Document):
    def validate(self):
        if self.yarn_lot:
            lot_item, qc = frappe.db.get_value("Yarn Lot", self.yarn_lot, ["yarn_item", "qc_status"])
            if not self.yarn_item:
                self.yarn_item = lot_item
            self.qc_status = qc
