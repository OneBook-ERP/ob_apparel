import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class SpinningMachineLog(Document):
    def validate(self):
        run = flt(self.run_hours)
        idle = flt(self.idle_hours)
        if run < 0.0 or idle < 0.0:
            frappe.throw(_("Run Hours and Idle Hours cannot be negative."))
        if run + idle > 24.0:
            frappe.throw(_("Total hours (Run + Idle) cannot exceed 24.0 hours per shift log."))

        # GPS calculation (Grams Per Spindle per 8-hour shift)
        produced_wt = flt(self.produced_weight_kg)
        spindles = 0
        if self.production_order:
            spindles = frappe.db.get_value("Spinning Production Order", self.production_order, "allocated_spindles") or 0
        if not spindles and self.machine:
            spindles = frappe.db.get_value("Machine Master", self.machine, "spindle_count") or 0

        if spindles and produced_wt > 0 and run > 0:
            shift_factor = 8.0 / run
            self.gps_production_rate = round(((produced_wt * 1000.0) / float(spindles)) * shift_factor, 2)
