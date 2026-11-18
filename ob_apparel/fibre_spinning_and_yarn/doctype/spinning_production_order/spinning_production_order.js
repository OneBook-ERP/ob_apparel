// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Spinning Production Order", {
	refresh(frm) {
		if (frm.doc.docstatus === 1) {
			frm.add_custom_button(__("Log Shift Output"), () => {
				frappe.new_doc("Spinning Machine Log", {
					production_order: frm.doc.name,
					yarn_item: frm.doc.yarn_item
				});
			}, __("Production Actions"));

			frm.add_custom_button(__("Record Waste Entry"), () => {
				frappe.new_doc("Waste Entry", {
					production_order: frm.doc.name
				});
			}, __("Production Actions"));
		}
	}
});
