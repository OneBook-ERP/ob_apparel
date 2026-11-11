import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class YarnIssuetoMachine(Document):
    def validate(self):
        if not self.items:
            frappe.throw(_("At least one yarn lot must be specified in the items table."))

        total_wt = 0.0
        total_cones = 0

        for row in self.items:
            if not row.yarn_lot:
                frappe.throw(_("Row #{0}: Yarn Lot is mandatory.").format(row.idx))

            # GATE G1 ENFORCEMENT: Block issue if qc_status != 'Released'
            lot_status = frappe.db.get_value("Yarn Lot", row.yarn_lot, "qc_status")
            row.qc_status = lot_status
            if lot_status != "Released":
                frappe.throw(
                    _("Gate G1 Block: Cannot issue Yarn Lot {0} to machine because its QC status is '{1}'. Only 'Released' lots may be issued.").format(
                        row.yarn_lot, lot_status
                    )
                )

            wt = flt(row.net_weight_kg)
            if wt <= 0.0:
                frappe.throw(_("Row #{0}: Net Weight (kg) must be greater than zero.").format(row.idx))
            total_wt += wt
            total_cones += int(row.cones or 0)

        self.total_weight_kg = round(total_wt, 2)
        self.total_cones_issued = total_cones


# Alias for capitalised spelling compatibility
YarnIssueToMachine = YarnIssuetoMachine
