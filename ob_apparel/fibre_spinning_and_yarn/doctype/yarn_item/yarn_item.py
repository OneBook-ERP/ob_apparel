import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class YarnItem(Document):
    def validate(self):
        if self.yarn_item_code:
            self.yarn_item_code = self.yarn_item_code.strip().upper()
        if not self.standard_carton_weight_kg and self.standard_cone_weight_kg and self.cones_per_carton:
            self.standard_carton_weight_kg = round(flt(self.standard_cone_weight_kg) * int(self.cones_per_carton), 2)
