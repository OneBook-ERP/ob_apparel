// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.query_reports["Sewing WIP Report"] = {
	filters: [
		{
			fieldname: "cut_order",
			label: __("Order No"),
			fieldtype: "Link",
			options: "Cut Order"
		},
		{
			fieldname: "style",
			label: __("Style"),
			fieldtype: "Link",
			options: "Style Master"
		},
		{
			fieldname: "sewing_line",
			label: __("Sewing Line"),
			fieldtype: "Link",
			options: "Sewing Line"
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.add_days(frappe.datetime.nowdate(), -30)
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.nowdate()
		}
	]
};
