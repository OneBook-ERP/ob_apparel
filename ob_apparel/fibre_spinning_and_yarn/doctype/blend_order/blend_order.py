import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class BlendOrder(Document):
    def validate(self):
        if flt(self.planned_quantity_kg) <= 0.0:
            frappe.throw(_("Planned Quantity (kg) must be greater than zero."))
        if int(self.total_bales_planned or 0) <= 0:
            frappe.throw(_("Total Bales Planned must be greater than zero."))
        if not self.weighted_avg_micronaire and self.blend_recipe:
            target_mic = frappe.db.get_value("Blend Recipe", self.blend_recipe, "target_micronaire")
            if target_mic:
                self.weighted_avg_micronaire = flt(target_mic)

    def on_submit(self):
        self.status = "Planned"
