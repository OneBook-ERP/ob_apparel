// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Cut Bundle", {
	ply_start(frm) {
		frm.trigger("calculate_bundle_qty");
	},
	ply_end(frm) {
		frm.trigger("calculate_bundle_qty");
	},
	calculate_bundle_qty(frm) {
		const start = parseInt(frm.doc.ply_start) || 0;
		const end = parseInt(frm.doc.ply_end) || 0;
		if (start > 0 && end >= start) {
			frm.set_value("quantity", (end - start + 1));
		}
	}
});
