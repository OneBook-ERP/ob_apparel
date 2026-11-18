# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import evaluate_fabric_lab_test

class FabricLabTestReport(Document):
	def validate(self):
		l_shrink = abs(flt(self.length_shrinkage_pct))
		w_shrink = abs(flt(self.width_shrinkage_pct))
		spirality = abs(flt(self.spirality_pct))
		mrsl_ok = bool(self.mrsl_compliant if hasattr(self, "mrsl_compliant") and self.mrsl_compliant is not None else 1)

		# Gate G4 criteria: Shrinkage <= 5.0%, Spirality <= 5.0%, MRSL compliant
		eval_res = evaluate_fabric_lab_test(
			length_shrinkage_pct=l_shrink,
			width_shrinkage_pct=w_shrink,
			spirality_pct=spirality,
			max_shrinkage=5.0,
			max_spirality=5.0
		)

		if not mrsl_ok:
			self.overall_result = "Failed"
			self.gate_g4_released = 0
		else:
			self.overall_result = eval_res["overall_result"]
			self.gate_g4_released = eval_res["gate_g4_released"]

	def on_submit(self):
		if self.fabric_roll and frappe.db.exists("Fabric Roll", self.fabric_roll):
			roll = frappe.get_doc("Fabric Roll", self.fabric_roll)
			if self.overall_result == "Failed":
				roll.qc_grade = "Rejected"
				roll.status = "Rejected"
			else:
				if roll.qc_grade in ["Grade A", "Grade B"]:
					roll.status = "Available"
			roll.flags.ignore_permissions = True
			roll.save()
