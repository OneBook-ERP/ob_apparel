# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt

def execute(filters=None):
	filters = filters or {}
	columns = get_columns()
	data = get_data(filters)
	chart = get_chart(data)
	report_summary = get_report_summary(data)
	return columns, data, None, chart, report_summary

def get_columns():
	return [
		{"label": _("Inspection ID"), "fieldname": "name", "fieldtype": "Link", "options": "Fabric Inspection", "width": 150},
		{"label": _("Date"), "fieldname": "inspection_date", "fieldtype": "Date", "width": 100},
		{"label": _("Fabric Roll"), "fieldname": "fabric_roll", "fieldtype": "Link", "options": "Fabric Roll", "width": 150},
		{"label": _("Inspected Length (m)"), "fieldname": "inspected_length_m", "fieldtype": "Float", "width": 140},
		{"label": _("Width (in)"), "fieldname": "fabric_width_inches", "fieldtype": "Float", "width": 100},
		{"label": _("Defect Points"), "fieldname": "total_defect_points", "fieldtype": "Int", "width": 110},
		{"label": _("Points / 100 sq yds"), "fieldname": "points_per_100_sq_yds", "fieldtype": "Float", "width": 140},
		{"label": _("Grade"), "fieldname": "calculated_grade", "fieldtype": "Data", "width": 110},
		{"label": _("Status"), "fieldname": "overall_status", "fieldtype": "Data", "width": 120},
		{"label": _("Inspector"), "fieldname": "inspector", "fieldtype": "Link", "options": "User", "width": 130}
	]

def get_data(filters):
	conditions = {"docstatus": 1}
	if filters.get("calculated_grade"):
		conditions["calculated_grade"] = filters.get("calculated_grade")
	if filters.get("overall_status"):
		conditions["overall_status"] = filters.get("overall_status")

	inspections = frappe.get_all(
		"Fabric Inspection",
		filters=conditions,
		fields=[
			"name", "inspection_date", "fabric_roll", "inspected_length_m",
			"fabric_width_inches", "total_defect_points", "points_per_100_sq_yds",
			"calculated_grade", "overall_status", "inspector"
		],
		order_by="creation desc"
	)
	return inspections

def get_chart(data):
	if not data:
		return None
	grades = {"Grade A": 0, "Grade B": 0, "Grade C / Reject": 0}
	for row in data:
		g = row.get("calculated_grade")
		if g in grades:
			grades[g] += 1
		else:
			grades["Grade C / Reject"] += 1

	return {
		"data": {
			"labels": list(grades.keys()),
			"datasets": [{"name": _("Rolls"), "values": list(grades.values())}]
		},
		"type": "donut",
		"colors": ["#28a745", "#ffc107", "#dc3545"]
	}

def get_report_summary(data):
	if not data:
		return []
	total_rolls = len(data)
	total_meters = sum(flt(r.get("inspected_length_m")) for r in data)
	grade_a_count = sum(1 for r in data if r.get("calculated_grade") == "Grade A")
	pass_rate = (grade_a_count / total_rolls * 100.0) if total_rolls else 0.0

	return [
		{"value": total_rolls, "indicator": "Blue", "label": _("Total Rolls Inspected"), "datatype": "Int"},
		{"value": round(total_meters, 2), "indicator": "Green", "label": _("Total Inspected Length (m)"), "datatype": "Float"},
		{"value": f"{pass_rate:.1f}%", "indicator": "Green" if pass_rate >= 80 else "Orange", "label": _("Grade A Pass Rate"), "datatype": "Percent"}
	]

