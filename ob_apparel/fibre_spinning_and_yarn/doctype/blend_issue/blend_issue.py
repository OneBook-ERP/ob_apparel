import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class BlendIssue(Document):
    def validate(self):
        if int(self.bales_issued or 0) <= 0:
            frappe.throw(_("Bales Issued must be greater than zero."))
        if flt(self.net_weight_issued_kg) <= 0.0:
            frappe.throw(_("Net Weight Issued (kg) must be greater than zero."))

        if not self.fibre_lot:
            frappe.throw(_("Fibre Lot is required."))

        # HARD GATE: Fibre lot must be in 'Released' status
        lot_status = frappe.db.get_value("Fibre Lot", self.fibre_lot, "status")
        if lot_status != "Released":
            frappe.throw(
                _("Cannot issue Fibre Lot {0} to blowroom because status is '{1}'. Only 'Released' lots are permitted.").format(
                    self.fibre_lot, lot_status
                )
            )

        if not self.average_micronaire:
            self.average_micronaire = flt(frappe.db.get_value("Fibre Lot", self.fibre_lot, "average_micronaire"))

    def on_submit(self):
        if self.blend_order:
            frappe.db.set_value("Blend Order", self.blend_order, "status", "Issued to Blowroom")
