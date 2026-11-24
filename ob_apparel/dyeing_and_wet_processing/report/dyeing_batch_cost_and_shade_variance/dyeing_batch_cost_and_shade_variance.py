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
		{"label": _("Batch Card"), "fieldname": "name", "fieldtype": "Link", "options": "Dyeing Batch Card", "width": 150},
		{"label": _("Target Shade"), "fieldname": "target_shade", "fieldtype": "Link", "options": "Shade Master", "width": 130},
		{"label": _("Recipe"), "fieldname": "recipe", "fieldtype": "Link", "options": "Dyeing Recipe", "width": 140},
		{"label": _("Batch Weight (kg)"), "fieldname": "total_batch_weight_kg", "fieldtype": "Float", "width": 140},
		{"label": _("Water (L)"), "fieldname": "total_water_litres", "fieldtype": "Float", "width": 110},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
		{"label": _("QC Status"), "fieldname": "qc_status", "fieldtype": "Data", "width": 120}
	]

def get_data(filters):
	conditions = {"docstatus": 1}
	if filters.get("status"):
		conditions["status"] = filters.get("status")
	if filters.get("target_shade"):
		conditions["target_shade"] = filters.get("target_shade")

	lots = frappe.get_all(
		"Dyeing Batch Card",
		filters=conditions,
		fields=[
			"name", "target_shade", "recipe", "total_batch_weight_kg",
			"total_water_litres", "status", "qc_status"
		],
		order_by="creation desc"
	)

	return lots

def get_chart(data):
	if not data:
		return None
	statuses = {}
	for row in data:
		st = row.get("status") or "Planned"
		statuses[st] = statuses.get(st, 0) + 1

	return {
		"data": {
			"labels": list(statuses.keys()),
			"datasets": [{"name": _("Batch Cards"), "values": list(statuses.values())}]
		},
		"type": "bar",
		"colors": ["#007bff", "#28a745", "#ffc107", "#dc3545"]
	}

def get_report_summary(data):
	if not data:
		return []
	total_lots = len(data)
	total_weight = sum(flt(r.get("total_batch_weight_kg")) for r in data)
	total_liquor = sum(flt(r.get("total_water_litres")) for r in data)
	completed_count = sum(1 for r in data if r.get("status") == "Completed")
	ftr_rate = (completed_count / total_lots * 100.0) if total_lots else 0.0

	return [
		{"value": total_lots, "indicator": "Blue", "label": _("Total Batch Cards"), "datatype": "Int"},
		{"value": round(total_weight, 2), "indicator": "Green", "label": _("Total Fabric Dyed (kg)"), "datatype": "Float"},
		{"value": round(total_liquor, 2), "indicator": "Blue", "label": _("Total Water (L)"), "datatype": "Float"},
		{"value": f"{ftr_rate:.1f}%", "indicator": "Green" if ftr_rate >= 80 else "Orange", "label": _("First Time Right %"), "datatype": "Percent"}
	]

