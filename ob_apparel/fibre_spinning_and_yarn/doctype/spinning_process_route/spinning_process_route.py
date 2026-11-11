import frappe
from frappe import _
from frappe.model.document import Document

class SpinningProcessRoute(Document):
    def validate(self):
        stages = [
            self.blowroom, self.carding, self.drawing_1, self.combing,
            self.drawing_2, self.simplex_roving, self.ring_spinning,
            self.winding_auto_coner, self.tfo_doubling, self.conditioning_ycp, self.packing
        ]
        if not any(stages):
            frappe.throw(_("At least one spinning process stage must be enabled."))
