import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class MachineMaster(Document):
    def autoname(self):
        if self.machine_code:
            self.machine_code = self.machine_code.strip().upper()
            self.name = self.machine_code

    def validate(self):
        if self.machine_code:
            self.machine_code = self.machine_code.strip().upper()

        if self.capacity_per_shift is not None and flt(self.capacity_per_shift) < 0:
            frappe.throw(_("Capacity per shift cannot be negative."))

        if not self.machine_barcode and self.machine_code:
            self.machine_barcode = f"MC-{self.machine_code}"
