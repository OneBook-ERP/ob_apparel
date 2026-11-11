import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class WasteEntry(Document):
    def validate(self):
        input_wt = flt(self.input_fibre_kg)
        good_prod = flt(self.good_production_kg)
        if input_wt <= 0.0:
            frappe.throw(_("Input Fibre Net Weight (kg) must be greater than zero."))
        if good_prod < 0.0:
            frappe.throw(_("Good Production (kg) cannot be negative."))

        # 6 stage waste categories
        w1 = flt(self.blowroom_waste_kg)
        w2 = flt(self.carding_waste_kg)
        w3 = flt(self.comber_noil_kg)
        w4 = flt(self.drawing_roving_waste_kg)
        w5 = flt(self.ring_frame_pneumafil_kg)
        w6 = flt(self.winding_hard_waste_kg)

        total_waste = round(w1 + w2 + w3 + w4 + w5 + w6, 2)
        self.total_waste_kg = total_waste
        self.waste_percentage = round((total_waste / input_wt) * 100.0, 2)

        # Mass balance reconciliation
        variance = round(input_wt - (good_prod + total_waste), 2)
        self.mass_balance_variance_kg = variance
        self.invisible_loss_percentage = round((variance / input_wt) * 100.0, 2)

        if abs(self.invisible_loss_percentage) > 3.0:
            self.reconciliation_status = "Unexplained Variance Alert"
        elif self.waste_percentage > 25.0:
            self.reconciliation_status = "Excess Waste Alert"
        else:
            self.reconciliation_status = "Balanced"
