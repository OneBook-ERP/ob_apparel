import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.stock_utils import create_stock_entry, cancel_stock_entry, resolve_erpnext_item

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

        # Deduct issued quantity from Fibre Lot balance
        if self.fibre_lot and frappe.db.exists("Fibre Lot", self.fibre_lot):
            lot = frappe.get_doc("Fibre Lot", self.fibre_lot)
            lot.total_bales = max(0, (lot.total_bales or 0) - int(self.bales_issued or 0))
            issued_wt = flt(self.net_weight_issued_kg)
            lot.gross_weight_kg = max(0.0, round(flt(lot.gross_weight_kg) - issued_wt, 2))
            lot.net_weight_kg = max(0.0, round(flt(lot.gross_weight_kg) - flt(lot.tare_weight_kg), 2))
            if lot.total_bales == 0 or lot.net_weight_kg <= 0:
                lot.status = "Consumed"
            lot.save(ignore_permissions=True)

        # Standard Core ERPNext Stock Entry creation
        fibre_type = frappe.db.get_value("Fibre Lot", self.fibre_lot, "fibre_type")
        item_code = resolve_erpnext_item("Fibre Type", fibre_type)
        if item_code and self.source_warehouse:
            se_type = "Material Transfer for Manufacture" if self.target_warehouse else "Material Issue"
            se = create_stock_entry(
                stock_entry_type=se_type,
                items=[{
                    "item_code": item_code,
                    "qty": flt(self.net_weight_issued_kg),
                    "s_warehouse": self.source_warehouse,
                    "t_warehouse": self.target_warehouse,
                    "batch_no": frappe.db.get_value("Fibre Lot", self.fibre_lot, "erpnext_batch")
                }],
                remarks=f"Fibre issue to blowroom from Fibre Lot {self.fibre_lot} via {self.name}"
            )
            if se:
                self.db_set("stock_entry", se.name)

    def on_cancel(self):
        if self.stock_entry:
            cancel_stock_entry(self.stock_entry)
            self.db_set("stock_entry", None)

        # Roll back Fibre Lot balances
        if self.fibre_lot and frappe.db.exists("Fibre Lot", self.fibre_lot):
            lot = frappe.get_doc("Fibre Lot", self.fibre_lot)
            lot.total_bales = (lot.total_bales or 0) + int(self.bales_issued or 0)
            issued_wt = flt(self.net_weight_issued_kg)
            lot.gross_weight_kg = round(flt(lot.gross_weight_kg) + issued_wt, 2)
            lot.net_weight_kg = round(flt(lot.gross_weight_kg) - flt(lot.tare_weight_kg), 2)
            if lot.status == "Consumed":
                lot.status = "Released"
            lot.save(ignore_permissions=True)
