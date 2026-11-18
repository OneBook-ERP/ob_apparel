// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

function calculate_csp(frm) {
	let count = flt(frm.doc.actual_count_ne);
	let load = flt(frm.doc.lea_breaking_load_lbs);
	if (count > 0 && load > 0) {
		let csp = Math.round(count * load * 100) / 100;
		frm.set_value("csp", csp);

		let min_csp = flt(frm.doc.min_csp_required);
		if (min_csp > 0) {
			if (csp >= min_csp) {
				frm.set_value("gate_g1_status", "Passed Gate G1");
			} else {
				frm.set_value("gate_g1_status", "Failed Gate G1");
			}
		}
	}
}

frappe.ui.form.on("Yarn Test Report", {
	actual_count_ne(frm) {
		calculate_csp(frm);
	},
	lea_breaking_load_lbs(frm) {
		calculate_csp(frm);
	},
	min_csp_required(frm) {
		calculate_csp(frm);
	}
});
