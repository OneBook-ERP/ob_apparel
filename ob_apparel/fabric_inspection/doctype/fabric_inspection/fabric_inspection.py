# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import calculate_astm_4point_score

class FabricInspection(Document):
	def validate(self):
		self.validate_dimensions()
		self.calculate_astm_4point()

	def on_update(self):
		self.check_continuous_defects()

	def before_submit(self):
		self.validate_supervisor_signoff()

	def validate_dimensions(self):
		if flt(self.inspected_length_m) <= 0:
			frappe.throw(_("Inspected length in meters must be greater than zero."))
		if flt(self.fabric_width_inches) <= 0:
			frappe.throw(_("Fabric width in inches must be greater than zero."))
		for line in self.get("defect_lines", []):
			if flt(line.position_meters) < 0 or flt(line.position_meters) > flt(self.inspected_length_m):
				frappe.throw(_("Defect position {0}m cannot exceed inspected length {1}m.").format(
					line.position_meters, self.inspected_length_m
				))
			if line.penalty_points not in [1, 2, 3, 4]:
				frappe.throw(_("Penalty points ({0}) must be strictly 1, 2, 3, or 4 per ASTM standard.").format(
					line.penalty_points
				))

	def calculate_astm_4point(self):
		total_points = sum(line.penalty_points for line in self.get("defect_lines", []))
		self.total_defect_points = total_points

		grade_a_max = 28.0
		grade_b_max = 40.0
		if self.inspection_rule and frappe.db.exists("Fabric Inspection Rule", self.inspection_rule):
			rule = frappe.get_doc("Fabric Inspection Rule", self.inspection_rule)
			grade_a_max = flt(rule.grade_a_max_points or 28.0)
			grade_b_max = flt(rule.grade_b_max_points or 40.0)

		res = calculate_astm_4point_score(
			total_penalty_points=total_points,
			length_m=flt(self.inspected_length_m),
			width_inches=flt(self.fabric_width_inches),
			grade_a_max=grade_a_max,
			grade_b_max=grade_b_max
		)

		self.points_per_100_sq_yds = res["points_per_100_sq_yds"]
		self.calculated_grade = res["grade"]
		self.overall_status = res["status"]

	def check_continuous_defects(self):
		lines = sorted(self.get("defect_lines", []), key=lambda x: flt(x.position_meters))
		for i in range(len(lines) - 1):
			curr = lines[i]
			nxt = lines[i + 1]
			if curr.defect == nxt.defect:
				span = abs(flt(nxt.position_meters) - flt(curr.position_meters))
				# Continuous defect when consecutive instances of the same defect span >= 3.0m and <= 10.0m
				if 3.0 <= span <= 10.0:
					self.create_continuous_defect_alert(curr.defect, curr.position_meters, nxt.position_meters, span)

	def create_continuous_defect_alert(self, defect, start_m, end_m, span):
		if self.fabric_roll:
			existing = frappe.db.exists("Continuous Defect Alert", {
				"fabric_roll": self.fabric_roll,
				"defect": defect,
				"start_meter": start_m,
				"end_meter": end_m
			})
			if not existing:
				alert = frappe.get_doc({
					"doctype": "Continuous Defect Alert",
					"fabric_inspection": self.name if frappe.db.exists("Fabric Inspection", self.name) else None,
					"fabric_roll": self.fabric_roll,
					"defect": defect,
					"start_meter": start_m,
					"end_meter": end_m,
					"defect_length_m": span,
					"machine_stop_triggered": 1,
					"supervisor_signoff": 0,
					"qc_acknowledged": 0,
					"action_taken": "Continue",
					"resolution_notes": f"Automated alert: Recurring defect {defect} detected across {span:.2f} meters."
				})
				alert.flags.ignore_links = True
				alert.flags.ignore_permissions = True
				alert.insert()

	def validate_supervisor_signoff(self):
		"""Hard Gate: Blocks submitting Fabric Inspection if pending alerts are not signed off."""
		if not self.fabric_roll:
			return
		pending = frappe.get_all(
			"Continuous Defect Alert",
			filters={
				"fabric_roll": self.fabric_roll,
				"supervisor_signoff": 0,
				"qc_acknowledged": 0
			},
			fields=["name", "defect", "defect_length_m"]
		)
		if pending:
			frappe.throw(
				_("Gate G4 Block: Continuous defect alert {0} ({1}m span for {2}) requires QA Supervisor sign-off before inspection can be submitted.").format(
					pending[0].name, pending[0].defect_length_m, pending[0].defect
				)
			)

	def on_submit(self):
		if self.fabric_roll and frappe.db.exists("Fabric Roll", self.fabric_roll):
			roll = frappe.get_doc("Fabric Roll", self.fabric_roll)
			if self.calculated_grade == "Grade A":
				roll.qc_grade = "Grade A"
				roll.status = "Available"
			elif self.calculated_grade == "Grade B":
				roll.qc_grade = "Grade B"
				roll.status = "Available"
			else:
				roll.qc_grade = "Rejected"
				roll.status = "Rejected"
			roll.flags.ignore_permissions = True
			roll.save()

	def on_cancel(self):
		if self.fabric_roll and frappe.db.exists("Fabric Roll", self.fabric_roll):
			roll = frappe.get_doc("Fabric Roll", self.fabric_roll)
			roll.qc_grade = "Quarantine"
			roll.status = "Quarantine"
			roll.flags.ignore_permissions = True
			roll.save()
