// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Finishing Process Card", {
	passed_pieces(frm) {
		frm.trigger("calculate_totals");
	},
	rework_pieces(frm) {
		frm.trigger("calculate_totals");
	},
	calculate_totals(frm) {
		const passed = parseInt(frm.doc.passed_pieces) || 0;
		const rework = parseInt(frm.doc.rework_pieces) || 0;
		frm.set_value("ready_to_pack_qty", passed);
		frm.set_value("batch_qty", passed + rework);
	}
});
