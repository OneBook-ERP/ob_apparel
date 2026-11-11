import frappe
from frappe import _
from frappe.model.document import Document

class YarnQualityHold(Document):
    def validate(self):
        if not self.yarn_lot:
            frappe.throw(_("Yarn Lot is required."))
        if not self.hold_reason:
            frappe.throw(_("Hold Reason is required."))
        if self.yarn_lot:
            lot_vals = frappe.db.get_value("Yarn Lot", self.yarn_lot, ["yarn_item", "net_weight_kg", "total_cartons"], as_dict=True)
            if lot_vals:
                self.yarn_item = lot_vals.get("yarn_item")
                self.affected_quantity_kg = lot_vals.get("net_weight_kg")
                self.affected_cartons = lot_vals.get("total_cartons")

    def on_submit(self):
        lot = frappe.get_doc("Yarn Lot", self.yarn_lot)
        lot.qc_status = "Quarantine Hold"
        lot.quality_hold_reason = f"{self.hold_reason}: {self.reason_details or ''}"
        lot.save(ignore_permissions=True)
        self.status = "Active Hold"
