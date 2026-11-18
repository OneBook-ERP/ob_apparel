import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class FibreLot(Document):
    def autoname(self):
        if self.lot_number:
            self.lot_number = self.lot_number.strip().upper()
            self.name = self.lot_number

    def validate(self):
        if self.lot_number:
            self.lot_number = self.lot_number.strip().upper()

        if not self.status:
            self.status = "Quarantine Hold"

        gross = flt(self.gross_weight_kg)
        tare = flt(self.tare_weight_kg)
        if gross > 0.0:
            self.net_weight_kg = round(max(0.0, gross - tare), 2)
