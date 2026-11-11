import frappe
from frappe.model.document import Document

class BundleScanEvent(Document):
	def validate(self):
		# 1. Check duplicate scan for same bundle and same operation
		existing = frappe.db.get_value(
			"Bundle Scan Event",
			{"bundle_barcode": self.bundle_barcode, "operation_sequence": self.operation_sequence, "name": ["!=", self.name or ""]},
			"name"
		)
		if existing:
			self.gate_g6_status = "Duplicate Scan"
			frappe.throw(f"Duplicate Scan: Bundle {self.bundle_barcode} has already been scanned for sequence {self.operation_sequence} in event {existing}.")

		# 2. Gate G6 Sequential Enforcement
		if self.operation_sequence > 1:
			prev_done = frappe.db.exists(
				"Bundle Scan Event",
				{"bundle_barcode": self.bundle_barcode, "operation_sequence": self.operation_sequence - 1}
			)
			if not prev_done:
				self.gate_g6_status = "Out of Sequence"
				frappe.throw(f"Gate G6 Violation: Operation sequence {self.operation_sequence} ({self.operation_name}) cannot be scanned before previous sequence {self.operation_sequence - 1} is completed for bundle {self.bundle_barcode}.")

		# 3. Pull bundle quantity
		if self.bundle_barcode and frappe.db.exists("Cut Bundle", self.bundle_barcode):
			self.quantity = frappe.db.get_value("Cut Bundle", self.bundle_barcode, "quantity") or 0

		self.gate_g6_status = "Gate G6 Verified"
