# Copyright (c) 2026, OneBook and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from ob_apparel.utils.conversions import calculate_production_progress_balance


def execute(filters=None):
	filters = filters or {}
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	return [
		{"label": _("Order No"), "fieldname": "order_no", "fieldtype": "Link", "options": "Cut Order", "width": 140},
		{"label": _("Style"), "fieldname": "style", "fieldtype": "Link", "options": "Style Master", "width": 140},
		{"label": _("Color"), "fieldname": "color", "fieldtype": "Data", "width": 110},
		{"label": _("Size"), "fieldname": "size", "fieldtype": "Data", "width": 80},
		{"label": _("Order Qty"), "fieldname": "order_quantity", "fieldtype": "Int", "width": 100},
		{"label": _("Cut Qty"), "fieldname": "cut_quantity", "fieldtype": "Int", "width": 100},
		{"label": _("Sewn Qty"), "fieldname": "sewn_quantity", "fieldtype": "Int", "width": 100},
		{"label": _("Passed Qty"), "fieldname": "passed_quantity", "fieldtype": "Int", "width": 100},
		{"label": _("Rework Qty"), "fieldname": "rework_quantity", "fieldtype": "Int", "width": 100},
		{"label": _("Packed Qty"), "fieldname": "packed_quantity", "fieldtype": "Int", "width": 100},
		{"label": _("Balance Qty"), "fieldname": "balance_quantity", "fieldtype": "Int", "width": 110}
	]


def get_data(filters):
	conditions = []
	values = {}

	if filters.get("order_no"):
		conditions.append("co.name = %(order_no)s")
		values["order_no"] = filters.get("order_no")
	if filters.get("style"):
		conditions.append("co.style = %(style)s")
		values["style"] = filters.get("style")

	where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

	orders = frappe.db.sql(f"""
		SELECT
			co.name as order_no,
			co.style,
			co.order_quantity,
			co.cut_quantity
		FROM `tabCut Order` co
		{where_clause}
		ORDER BY co.creation DESC
	""", values, as_dict=True)

	data = []
	for o in orders:
		# Query sewn and rework from Sewing Production Entry
		sewing_stats = frappe.db.sql("""
			SELECT
				COALESCE(SUM(good_quantity), 0) as sewn_qty,
				COALESCE(SUM(rework_quantity), 0) as rework_qty
			FROM `tabSewing Production Entry`
			WHERE cut_order = %s AND docstatus = 1
		""", (o.order_no,), as_dict=True)

		sewn_qty = int(sewing_stats[0].sewn_qty) if sewing_stats else 0
		rework_qty = int(sewing_stats[0].rework_qty) if sewing_stats else 0

		# Query passed from Sewing Quality Inspection
		passed_stats = frappe.db.sql("""
			SELECT
				COALESCE(SUM(inspected_quantity), 0) as passed_qty
			FROM `tabSewing Quality Inspection`
			WHERE cut_order = %s AND inspection_result = 'Pass' AND docstatus = 1
		""", (o.order_no,), as_dict=True)
		passed_qty = int(passed_stats[0].passed_qty) if passed_stats else 0

		# Query packed quantity if Packing Carton exists
		packed_qty = 0
		if frappe.db.table_exists("Packing Carton"):
			packed_stats = frappe.db.sql("""
				SELECT COALESCE(SUM(pc.pieces_per_carton), 0) as packed_qty
				FROM `tabPacking Carton` pc
				LEFT JOIN `tabCut Bundle` cb ON pc.cut_bundle = cb.name
				WHERE (cb.cut_order = %s OR pc.style = %s) AND pc.docstatus = 1
			""", (o.order_no, o.style), as_dict=True)
			if packed_stats:
				packed_qty = int(packed_stats[0].packed_qty)

		# Row 186 formula: Balance Quantity = Order Quantity - Packed Quantity
		balance_qty = calculate_production_progress_balance(o.order_quantity, packed_qty)

		data.append({
			"order_no": o.order_no,
			"style": o.style,
			"color": "Standard",
			"size": "All Sizes",
			"order_quantity": int(o.order_quantity or 0),
			"cut_quantity": int(o.cut_quantity or 0),
			"sewn_quantity": sewn_qty,
			"passed_quantity": passed_qty,
			"rework_quantity": rework_qty,
			"packed_quantity": packed_qty,
			"balance_quantity": balance_qty
		})

	return data
