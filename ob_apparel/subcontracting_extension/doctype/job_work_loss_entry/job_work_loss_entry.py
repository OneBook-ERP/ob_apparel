import frappe
from frappe.model.document import Document
from frappe.utils import flt

class JobWorkLossEntry(Document):
	def validate(self):
		if self.job_work_challan:
			self.dispatched_panels = frappe.db.get_value("Job Work Challan", self.job_work_challan, "total_panels") or 0

		if self.dispatched_panels > 0:
			loss_panels = self.dispatched_panels - self.received_panels
			self.actual_loss_pct = flt((max(0, loss_panels) / self.dispatched_panels) * 100.0, 2)
			allowed_loss = int(self.dispatched_panels * (flt(self.contracted_loss_cap_pct) / 100.0))
			if loss_panels > allowed_loss:
				self.excess_loss_panels = loss_panels - allowed_loss
				self.debit_note_amount = flt(self.excess_loss_panels * flt(self.panel_cost_inr), 2)
				self.status = "Excess Loss Debit Triggered"
			else:
				self.excess_loss_panels = 0
				self.debit_note_amount = 0.0
				self.status = "Within Tolerance"
