# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import validate_garment_wash_shrinkage


class GarmentWashBatch(Document):
	def validate(self):
		if not self.batch_quantity or int(self.batch_quantity) <= 0:
			frappe.throw(_("Batch Quantity must be greater than zero."))

		# Excel Row 304: Validate post-wash shrinkage against style tolerance
		tol = flt(self.shrinkage_tolerance_pct) or 4.0
		validate_garment_wash_shrinkage(self.shrinkage_pct, tol, self.style)

	def on_submit(self):
		# Excel Row 305: Update wash batch status to 'Completed' on submit
		self.status = "Completed"
		self.db_set("status", "Completed")
