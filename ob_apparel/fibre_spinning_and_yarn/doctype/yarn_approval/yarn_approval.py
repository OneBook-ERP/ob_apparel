import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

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
            # Note: Production completion already creates the finished yarn stock entry.
            # Quality approval only releases or holds the batch, it does not manufacture again.
        elif self.approval_status == "Rejected":
            lot.qc_status = "Rejected"
            
        lot.save(ignore_permissions=True)

    def on_cancel(self):
        if self.yarn_lot and frappe.db.exists("Yarn Lot", self.yarn_lot):
            lot = frappe.get_doc("Yarn Lot", self.yarn_lot)
            lot.qc_status = "Quarantine Hold"
            lot.save(ignore_permissions=True)
