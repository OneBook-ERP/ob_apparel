import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class BlendRecipe(Document):
    def validate(self):
        if self.recipe_code:
            self.recipe_code = self.recipe_code.strip().upper()
        if not self.lines:
            frappe.throw(_("At least one recipe component line must be specified."))

        seen = set()
        total_pct = 0.0
        for line in self.lines:
            key = (line.fibre_type, line.fibre_origin or "")
            if key in seen:
                frappe.throw(_("Duplicate component ({0}, {1}) in blend recipe lines.").format(line.fibre_type, line.fibre_origin or "Any"))
            seen.add(key)

            pct = flt(line.percentage)
            if pct <= 0.0:
                frappe.throw(_("Component percentage must be greater than zero for fibre {0}.").format(line.fibre_type))
            total_pct += pct

        if abs(total_pct - 100.0) > 0.01:
            frappe.throw(_("Total blend recipe percentage must equal exactly 100.0%. Current sum: {0}%").format(round(total_pct, 2)))
