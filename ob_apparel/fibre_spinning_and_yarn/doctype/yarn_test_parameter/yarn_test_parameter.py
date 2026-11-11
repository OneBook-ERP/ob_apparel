from frappe.model.document import Document
from frappe.utils import flt

class YarnTestParameter(Document):
    def validate(self):
        if flt(self.measured_count_ne) > 0 and flt(self.breaking_load_lbs) > 0:
            self.calculated_csp = round(flt(self.measured_count_ne) * flt(self.breaking_load_lbs), 1)
