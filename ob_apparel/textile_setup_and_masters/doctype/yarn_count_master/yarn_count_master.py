import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import convert_yarn_count

class YarnCountMaster(Document):
    def autoname(self):
        if self.count_code:
            self.count_code = self.count_code.strip().upper()
            self.name = self.count_code

    def validate(self):
        if self.count_code:
            self.count_code = self.count_code.strip().upper()

        val = flt(self.nominal_value)
        if val <= 0.0:
            frappe.throw(_("Nominal Count Value must be greater than zero."))

        conversions = convert_yarn_count(val, self.count_system)
        self.english_cotton_count_ne = conversions["english_cotton_count_ne"]
        self.denier = conversions["denier"]
        self.tex = conversions["tex"]
        self.metric_count_nm = conversions["metric_count_nm"]
