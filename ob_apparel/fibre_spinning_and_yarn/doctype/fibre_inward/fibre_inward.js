// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Fibre Inward", {
	refresh(frm) {
		if (frm.doc.docstatus === 1) {
			frm.add_custom_button(__("Create Test Report"), () => {
				frappe.new_doc("Fibre Test Report", {
					fibre_lot: frm.doc.fibre_lot,
					fibre_type: frm.doc.fibre_type
				});
			}, __("Actions"));

			if (frm.doc.stock_entry) {
				frm.add_custom_button(__("View Stock Entry"), () => {
					frappe.set_route("Form", "Stock Entry", frm.doc.stock_entry);
				}, __("Actions"));
			}
		}
	}
});
