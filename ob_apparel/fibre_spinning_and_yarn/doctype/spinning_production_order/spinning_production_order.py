import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate

class SpinningProductionOrder(Document):
    def validate(self):
        if flt(self.planned_quantity_kg) <= 0.0:
            frappe.throw(_("Planned Quantity (kg) must be greater than zero."))
        if int(self.allocated_spindles or 0) <= 0:
            frappe.throw(_("Allocated Spindles must be greater than zero."))
        if self.planned_start_date and self.planned_end_date:
            if getdate(self.planned_end_date) < getdate(self.planned_start_date):
                frappe.throw(_("Planned End Date cannot be before Planned Start Date."))

    def on_submit(self):
        self.status = "Scheduled"
