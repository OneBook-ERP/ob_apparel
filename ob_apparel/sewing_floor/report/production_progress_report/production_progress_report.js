// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.query_reports["Production Progress Report"] = {
	filters: [
		{
			fieldname: "order_no",
			label: __("Order No"),
			fieldtype: "Link",
			options: "Cut Order"
		},
		{
			fieldname: "style",
			label: __("Style"),
			fieldtype: "Link",
			options: "Style Master"
		}
	]
};
