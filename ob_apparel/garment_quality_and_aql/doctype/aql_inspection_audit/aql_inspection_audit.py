import frappe
from frappe.model.document import Document

class AQLInspectionAudit(Document):
	def validate(self):
		# Gate G7 Evaluation
		if self.critical_defects > 0 or self.major_defects > self.allowed_major_defects:
			self.aql_decision = "Fail"
			self.gate_g7_status = "Gate G7 Rejected"
		else:
			self.aql_decision = "Pass"
			self.gate_g7_status = "Gate G7 Cleared"

	def on_submit(self):
		if self.gate_g7_status == "Gate G7 Rejected" and not self.auto_created_capa:
			capa = frappe.get_doc({
				"doctype": "CAPA",
				"source_audit": self.name,
				"department": "Sewing Floor",
				"problem_statement": f"AQL Audit {self.name} failed Gate G7: {self.critical_defects} Critical, {self.major_defects} Major defects (Max allowed: {self.allowed_major_defects}).",
				"root_cause_analysis": "Root cause investigation initiated per ANSI/ASQ Z1.4 rejection standard.",
				"corrective_action": "Quarantine rejected production lot and initiate 100% rework/sorting.",
				"preventive_action": "Recalibrate sewing machinery and reinforce operator standard operating procedures.",
				"status": "Open"
			})
			capa.insert(ignore_permissions=True)
			self.db_set("auto_created_capa", capa.name)
