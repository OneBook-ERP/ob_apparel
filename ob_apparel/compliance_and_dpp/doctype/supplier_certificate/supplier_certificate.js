// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Supplier Certificate", {
	valid_until: function(frm) {
		if (frm.doc.valid_from && frm.doc.valid_until) {
			if (frm.doc.valid_until <= frm.doc.valid_from) {
				frappe.msgprint({
					title: __("Invalid Expiry Date"),
					indicator: "red",
					message: __("Expiry Date must be strictly later than start date.")
				});
				frm.set_value("status", "Expired");
			} else {
				let today = frappe.datetime.get_today();
				if (frm.doc.valid_until < today) {
					frm.set_value("status", "Expired");
				} else {
					frm.set_value("status", "Valid");
				}
			}
		}
	}
});
