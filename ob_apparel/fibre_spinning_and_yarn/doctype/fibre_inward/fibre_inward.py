import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class FibreInward(Document):
    def validate(self):
        gross = flt(self.gross_weight_kg)
        tare = flt(self.tare_weight_kg)
        if gross <= 0.0:
            frappe.throw(_("Gross Weight must be greater than zero."))
        if tare < 0.0:
            frappe.throw(_("Tare Weight cannot be negative."))
        if tare >= gross:
            frappe.throw(_("Tare Weight cannot be greater than or equal to Gross Weight."))

        net = round(gross - tare, 2)
        self.net_weight_kg = net

        # Moisture regain commercial dry weight math (BIS / ASTM D2495 / ASTM D1909):
        # Commercial Weight = Net Weight * (100 + Standard Regain %) / (100 + Moisture Probe %)
        probe_moisture = flt(self.moisture_probe_percent)
        std_regain = flt(self.standard_moisture_regain_percent)
        if not std_regain and self.fibre_type:
            std_regain = flt(frappe.db.get_value("Fibre Type", self.fibre_type, "standard_moisture_regain_percent")) or 8.5
            self.standard_moisture_regain_percent = std_regain

        if 100.0 + probe_moisture > 0:
            comm_dry_weight = round(net * ((100.0 + std_regain) / (100.0 + probe_moisture)), 2)
        else:
            comm_dry_weight = net
        self.commercial_dry_weight_kg = comm_dry_weight

        # Invoice variance calculation
        invoice_wt = flt(self.invoice_weight_kg)
        if invoice_wt > 0.0:
            diff = round(net - invoice_wt, 2)
            self.weight_variance_kg = diff
            self.weight_variance_percent = round((diff / invoice_wt) * 100.0, 2)

    def on_submit(self):
        if not self.fibre_lot:
            frappe.throw(_("Fibre Lot is required for inward submission."))
        lot = frappe.get_doc("Fibre Lot", self.fibre_lot)
        lot.total_bales = (lot.total_bales or 0) + int(self.bales_count or 0)
        lot.gross_weight_kg = round(flt(lot.gross_weight_kg) + flt(self.gross_weight_kg), 2)
        lot.tare_weight_kg = round(flt(lot.tare_weight_kg) + flt(self.tare_weight_kg), 2)
        lot.net_weight_kg = round(flt(lot.net_weight_kg) + flt(self.net_weight_kg), 2)
        lot.commercial_weight_kg = round(flt(lot.commercial_weight_kg) + flt(self.commercial_dry_weight_kg), 2)
        if self.warehouse:
            lot.warehouse = self.warehouse
        lot.save(ignore_permissions=True)

    def on_cancel(self):
        if self.fibre_lot and frappe.db.exists("Fibre Lot", self.fibre_lot):
            lot = frappe.get_doc("Fibre Lot", self.fibre_lot)
            lot.total_bales = max(0, (lot.total_bales or 0) - int(self.bales_count or 0))
            lot.gross_weight_kg = max(0.0, round(flt(lot.gross_weight_kg) - flt(self.gross_weight_kg), 2))
            lot.tare_weight_kg = max(0.0, round(flt(lot.tare_weight_kg) - flt(self.tare_weight_kg), 2))
            lot.net_weight_kg = max(0.0, round(flt(lot.net_weight_kg) - flt(self.net_weight_kg), 2))
            lot.commercial_weight_kg = max(0.0, round(flt(lot.commercial_weight_kg) - flt(self.commercial_dry_weight_kg), 2))
            lot.save(ignore_permissions=True)
