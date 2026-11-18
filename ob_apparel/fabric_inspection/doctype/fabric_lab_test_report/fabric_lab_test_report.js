// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Fabric Lab Test Report", {
	refresh(frm) {
		frm.trigger("evaluate_results");
	},

	length_shrinkage_pct(frm) {
		frm.trigger("evaluate_results");
	},

	width_shrinkage_pct(frm) {
		frm.trigger("evaluate_results");
	},

	spirality_pct(frm) {
		frm.trigger("evaluate_results");
	},

	evaluate_results(frm) {
		const l_shrink = Math.abs(flt(frm.doc.length_shrinkage_pct));
		const w_shrink = Math.abs(flt(frm.doc.width_shrinkage_pct));
		const spirality = Math.abs(flt(frm.doc.spirality_pct));

		if (l_shrink > 5.0 || w_shrink > 5.0 || spirality > 5.0) {
			frm.set_value("overall_result", "Failed");
			frm.set_value("gate_g4_released", 0);
		} else {
			frm.set_value("overall_result", "Passed");
			frm.set_value("gate_g4_released", 1);
		}
	}
});
