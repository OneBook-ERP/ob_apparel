// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Fabric Relaxation Log", {
	refresh(frm) {
		frm.trigger("calculate_rest_hours");
	},
	unroll_date(frm) {
		frm.trigger("calculate_rest_hours");
	},
	unroll_time(frm) {
		frm.trigger("calculate_rest_hours");
	},
	relax_end_date(frm) {
		frm.trigger("calculate_rest_hours");
	},
	relax_end_time(frm) {
		frm.trigger("calculate_rest_hours");
	},
	calculate_rest_hours(frm) {
		if (frm.doc.unroll_date && frm.doc.unroll_time && frm.doc.relax_end_date && frm.doc.relax_end_time) {
			const start = new Date(`${frm.doc.unroll_date}T${frm.doc.unroll_time}`);
			const end = new Date(`${frm.doc.relax_end_date}T${frm.doc.relax_end_time}`);
			const diffMs = end - start;
			if (diffMs > 0) {
				const hours = parseFloat((diffMs / (1000 * 60 * 60)).toFixed(2));
				frm.set_value("total_relaxation_hours", hours);
				const req = parseFloat(frm.doc.required_relaxation_hours) || 24.0;
				if (hours >= req) {
					frm.set_value("status", "Ready");
					frm.set_value("relaxation_status", "Compliant - Ready for Cutting");
				} else {
					frm.set_value("status", "Not Ready");
					frm.set_value("relaxation_status", "Incomplete - Rejected");
				}
			}
		}
	}
});
