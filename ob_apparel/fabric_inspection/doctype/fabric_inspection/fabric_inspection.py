# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import flt

class FabricInspection(Document):
	def validate(self):
		self.validate_dimensions()
		self.calculate_astm_4point()

	def on_update(self):
		self.check_continuous_defects()

	def validate_dimensions(self):
		if flt(self.inspected_length_m) <= 0:
			frappe.throw("Inspected length in meters must be greater than zero.")
		if flt(self.fabric_width_inches) <= 0:
			frappe.throw("Fabric width in inches must be greater than zero.")
		for line in self.get("defect_lines", []):
			if flt(line.position_meters) < 0 or flt(line.position_meters) > flt(self.inspected_length_m):
				frappe.throw(f"Defect position {line.position_meters}m cannot exceed inspected length {self.inspected_length_m}m.")
			if line.penalty_points not in [1, 2, 3, 4]:
				frappe.throw(f"Penalty points ({line.penalty_points}) must be strictly 1, 2, 3, or 4 per ASTM standard.")

	def calculate_astm_4point(self):
		total_points = sum(line.penalty_points for line in self.get("defect_lines", []))
		self.total_defect_points = total_points

		# ASTM D5430 formula: Points / 100 sq yds = (Total Defect Points * 3600) / (Length in yards * Width in inches)
		length_yards = flt(self.inspected_length_m) * 1.09361
		width_inches = flt(self.fabric_width_inches)

		if length_yards > 0 and width_inches > 0:
			self.points_per_100_sq_yds = flt((total_points * 3600.0) / (length_yards * width_inches), 2)
		else:
			self.points_per_100_sq_yds = 0.0

		rule = frappe.get_doc("Fabric Inspection Rule", self.inspection_rule)
		grade_a_max = flt(rule.grade_a_max_points or 28.0)
		grade_b_max = flt(rule.grade_b_max_points or 40.0)

		if self.points_per_100_sq_yds <= grade_a_max:
			self.calculated_grade = "Grade A"
			self.overall_status = "Passed"
		elif self.points_per_100_sq_yds <= grade_b_max:
			self.calculated_grade = "Grade B"
			self.overall_status = "Conditionally Passed"
		else:
			self.calculated_grade = "Grade C / Reject"
			self.overall_status = "Rejected"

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
					"resolution_notes": f"Automated alert: Recurring defect {defect} detected across {span:.2f} meters."
				})
				alert.flags.ignore_links = True
				alert.flags.ignore_permissions = True
				alert.insert()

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
				roll.qc_grade = "Grade C / Seconds"
				roll.status = "Quarantine"
			roll.flags.ignore_permissions = True
			roll.save()

	def on_cancel(self):
		if self.fabric_roll and frappe.db.exists("Fabric Roll", self.fabric_roll):
			roll = frappe.get_doc("Fabric Roll", self.fabric_roll)
			roll.qc_grade = "Quarantine"
			roll.status = "Quarantine"
			roll.flags.ignore_permissions = True
			roll.save()
