import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.stock_utils import create_stock_entry, cancel_stock_entry, resolve_erpnext_item

class YarnApproval(Document):
    def validate(self):
        if not self.yarn_lot:
            frappe.throw(_("Yarn Lot is required."))
        if not self.yarn_test_report:
            frappe.throw(_("Yarn Test Report is required."))

        tr = frappe.db.get_value("Yarn Test Report", self.yarn_test_report, ["yarn_lot", "yarn_item", "csp", "gate_g1_status"], as_dict=True)
        if not tr:
            frappe.throw(_("Yarn Test Report {0} does not exist.").format(self.yarn_test_report))
        if tr.yarn_lot != self.yarn_lot:
            frappe.throw(_("Test Report {0} belongs to lot {1}, not {2}.").format(self.yarn_test_report, tr.yarn_lot, self.yarn_lot))

        self.yarn_item = tr.yarn_item
        self.average_csp = tr.csp

        if self.approval_status == "Released" and tr.gate_g1_status == "Failed Gate G1":
            frappe.throw(
                _("Gate G1 Violation: Cannot release Yarn Lot {0} unconditionally when Test Report {1} failed Gate G1. Use 'Conditional Release With Concession' with documented justification if authorised.").format(
                    self.yarn_lot, self.yarn_test_report
                )
            )

    def on_submit(self):
        lot = frappe.get_doc("Yarn Lot", self.yarn_lot)
        if self.approval_status in ["Released", "Conditional Release With Concession"]:
            lot.qc_status = "Released"
            lot.quality_hold_reason = ""

            # Core ERPNext Stock Entry creation on release
            item_code = resolve_erpnext_item("Yarn Item", lot.yarn_item)
            if item_code and lot.warehouse and flt(lot.net_weight_kg) > 0:
                se = create_stock_entry(
                    stock_entry_type="Material Receipt",
                    items=[{
                        "item_code": item_code,
                        "qty": flt(lot.net_weight_kg),
                        "t_warehouse": lot.warehouse,
                        "batch_no": lot.erpnext_batch or lot.lot_number
                    }],
                    remarks=f"Spun yarn receipt from Yarn Lot {lot.lot_number} via {self.name}"
                )
                if se:
                    self.db_set("stock_entry", se.name)
                    if hasattr(lot, "stock_entry"):
                        lot.stock_entry = se.name

        elif self.approval_status == "Rejected":
            lot.qc_status = "Rejected"
            
        lot.save(ignore_permissions=True)

    def on_cancel(self):
        if self.stock_entry:
            cancel_stock_entry(self.stock_entry)
            self.db_set("stock_entry", None)

        if self.yarn_lot and frappe.db.exists("Yarn Lot", self.yarn_lot):
            lot = frappe.get_doc("Yarn Lot", self.yarn_lot)
            lot.qc_status = "Quarantine Hold"
            if hasattr(lot, "stock_entry"):
                lot.stock_entry = None
            lot.save(ignore_permissions=True)
