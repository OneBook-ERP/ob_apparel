import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import calculate_woven_theoretical_gsm

class FabricConstruction(Document):
    def autoname(self):
        if self.construction_code:
            self.construction_code = self.construction_code.strip().upper()
            self.name = self.construction_code

    def validate(self):
        if self.construction_code:
            self.construction_code = self.construction_code.strip().upper()

        self.validate_parameters()
        self.calculate_theoretical_gsm()

        if self.yarn_components:
            total = sum(flt(c.composition_percent) for c in self.yarn_components)
            if abs(total - 100.0) > 0.01:
                frappe.throw(_("Total yarn component composition must equal 100.0%. Current sum: {0}%").format(round(total, 2)))

    def validate_parameters(self):
        if self.structure_type == "Woven":
            if self.epi and flt(self.epi) <= 0:
                frappe.throw(_("Ends Per Inch (EPI) must be greater than zero."))
            if self.ppi and flt(self.ppi) <= 0:
                frappe.throw(_("Picks Per Inch (PPI) must be greater than zero."))
        elif self.structure_type == "Knit":
            if self.wales_per_inch and flt(self.wales_per_inch) <= 0:
                frappe.throw(_("Wales Per Inch (WPI) must be greater than zero."))
            if self.courses_per_inch and flt(self.courses_per_inch) <= 0:
                frappe.throw(_("Courses Per Inch (CPI) must be greater than zero."))

    def calculate_theoretical_gsm(self):
        if self.structure_type == "Woven" and self.warp_count and self.weft_count and self.epi and self.ppi:
            warp_ne = frappe.db.get_value("Yarn Count Master", self.warp_count, "english_cotton_count_ne")
            weft_ne = frappe.db.get_value("Yarn Count Master", self.weft_count, "english_cotton_count_ne")
            if warp_ne and weft_ne and flt(warp_ne) > 0 and flt(weft_ne) > 0:
                self.theoretical_gsm = calculate_woven_theoretical_gsm(
                    self.epi, self.ppi, warp_ne, weft_ne
                )
