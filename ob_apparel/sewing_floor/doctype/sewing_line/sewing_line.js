// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Sewing Line", {
	line_code(frm) {
		if (frm.doc.line_code) {
			frm.set_value("line_code", frm.doc.line_code.trim().toUpperCase());
		}
	},
	status(frm) {
		frm.set_value("is_active", frm.doc.status === "Active" ? 1 : 0);
	},
	is_active(frm) {
		frm.set_value("status", frm.doc.is_active ? "Active" : "Inactive");
	}
});
