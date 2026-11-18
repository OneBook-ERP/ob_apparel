import frappe
from frappe import _
from frappe.model.document import Document
from ob_apparel.utils.conversions import calculate_shift_duration

class ShiftMaster(Document):
    def autoname(self):
        if self.shift_code:
            self.shift_code = self.shift_code.strip().upper()
            self.name = self.shift_code

    def validate(self):
        if self.shift_code:
            self.shift_code = self.shift_code.strip().upper()

        if self.start_time and self.end_time:
            gross, net = calculate_shift_duration(
                self.start_time,
                self.end_time,
                self.break_duration_minutes or 0
            )
            self.working_hours = net
