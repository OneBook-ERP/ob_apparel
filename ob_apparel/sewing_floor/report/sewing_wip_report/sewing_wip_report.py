# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from ob_apparel.utils.conversions import calculate_sewing_wip_pending


def execute(filters=None):
	filters = filters or {}
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	return [
		{"label": _("Order No"), "fieldname": "cut_order", "fieldtype": "Link", "options": "Cut Order", "width": 140},
		{"label": _("Style"), "fieldname": "style", "fieldtype": "Link", "options": "Style Master", "width": 140},
		{"label": _("Color"), "fieldname": "color", "fieldtype": "Data", "width": 110},
		{"label": _("Size"), "fieldname": "size", "fieldtype": "Data", "width": 80},
		{"label": _("Bundle No"), "fieldname": "cut_bundle", "fieldtype": "Link", "options": "Cut Bundle", "width": 150},
		{"label": _("Operation"), "fieldname": "operation", "fieldtype": "Data", "width": 140},
		{"label": _("Sewing Line"), "fieldname": "sewing_line", "fieldtype": "Link", "options": "Sewing Line", "width": 130},
		{"label": _("Input Qty"), "fieldname": "input_quantity", "fieldtype": "Int", "width": 100},
		{"label": _("Completed Qty"), "fieldname": "completed_quantity", "fieldtype": "Int", "width": 110},
		{"label": _("Pending WIP"), "fieldname": "pending_quantity", "fieldtype": "Int", "width": 110},
		{"label": _("Rework Qty"), "fieldname": "rework_quantity", "fieldtype": "Int", "width": 100},
		{"label": _("Rejected Qty"), "fieldname": "rejected_quantity", "fieldtype": "Int", "width": 100}
	]


def get_data(filters):
	conditions = []
	values = {}

	if filters.get("cut_order"):
		conditions.append("spe.cut_order = %(cut_order)s")
		values["cut_order"] = filters.get("cut_order")
	if filters.get("style"):
		conditions.append("spe.style = %(style)s")
		values["style"] = filters.get("style")
	if filters.get("sewing_line"):
		conditions.append("spe.sewing_line = %(sewing_line)s")
		values["sewing_line"] = filters.get("sewing_line")
	if filters.get("from_date"):
		conditions.append("spe.posting_date >= %(from_date)s")
		values["from_date"] = filters.get("from_date")
	if filters.get("to_date"):
		conditions.append("spe.posting_date <= %(to_date)s")
		values["to_date"] = filters.get("to_date")

	where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

	entries = frappe.db.sql(f"""
		SELECT
			spe.cut_order,
			spe.style,
			cb.color,
			cb.size,
			spe.cut_bundle,
			spe.operation,
			spe.sewing_line,
			spe.input_quantity,
			spe.good_quantity as completed_quantity,
			spe.rework_quantity,
			spe.rejected_quantity
		FROM `tabSewing Production Entry` spe
		LEFT JOIN `tabCut Bundle` cb ON cb.name = spe.cut_bundle
		{where_clause}
		ORDER BY spe.creation DESC
	""", values, as_dict=True)

	data = []
	for e in entries:
		pending = calculate_sewing_wip_pending(e.input_quantity, e.completed_quantity)
		e["pending_quantity"] = pending
		data.append(e)

	return data
