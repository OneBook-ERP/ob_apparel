import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import calculate_spinning_mass_balance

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

        # Mass balance reconciliation using pure math utility
        mb = calculate_spinning_mass_balance(input_wt, good_prod, total_waste, 0.0)
        self.mass_balance_variance_kg = mb["invisible_loss_kg"]
        self.invisible_loss_percentage = mb["invisible_loss_pct"]

        if mb["alert"]:
            self.reconciliation_status = "Unexplained Variance Alert"
        elif self.waste_percentage > 25.0:
            self.reconciliation_status = "Excess Waste Alert"
        else:
            self.reconciliation_status = "Balanced"
    def on_submit(self):
        # Authoritative transfer for recoverable by-product (Comber Noil) if configured
        comber_noil = flt(self.comber_noil_kg)
        if comber_noil > 0 and getattr(self, "scrap_warehouse", None) and getattr(self, "source_warehouse", None):
            from ob_apparel.stock_utils import create_stock_entry
            item_code = getattr(self, "comber_noil_item", None)
            if item_code:
                se = create_stock_entry(
                    stock_entry_type="Material Transfer",
                    items=[{
                        "item_code": item_code,
                        "qty": comber_noil,
                        "s_warehouse": self.source_warehouse,
                        "t_warehouse": self.scrap_warehouse
                    }],
                    remarks=f"Recoverable Comber Noil scrap from Waste Entry {self.name}"
                )
                if se:
                    self.db_set("stock_entry", se.name)

    def on_cancel(self):
        if getattr(self, "stock_entry", None):
            from ob_apparel.stock_utils import cancel_stock_entry
            cancel_stock_entry(self.stock_entry)
            self.db_set("stock_entry", None)
