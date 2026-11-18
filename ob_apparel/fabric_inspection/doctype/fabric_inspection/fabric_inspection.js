// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Fabric Inspection", {
	refresh(frm) {
		frm.trigger("calculate_points");
	},

	inspected_length_m(frm) {
		frm.trigger("calculate_points");
	},

	fabric_width_inches(frm) {
		frm.trigger("calculate_points");
	},

	calculate_points(frm) {
		const length_m = flt(frm.doc.inspected_length_m);
		const width_in = flt(frm.doc.fabric_width_inches);

		let total_points = 0;
		(frm.doc.defect_lines || []).forEach(row => {
			total_points += (row.penalty_points || 0);
		});
		frm.set_value("total_defect_points", total_points);

		if (length_m > 0 && width_in > 0) {
			const length_yds = length_m * 1.09361;
			const score = flt((total_points * 3600.0) / (length_yds * width_in), 2);
			frm.set_value("points_per_100_sq_yds", score);

			if (score <= 28.0) {
				frm.set_value("calculated_grade", "Grade A");
				frm.set_value("overall_status", "Passed");
			} else if (score <= 40.0) {
				frm.set_value("calculated_grade", "Grade B");
				frm.set_value("overall_status", "Conditionally Passed");
			} else {
				frm.set_value("calculated_grade", "Reject");
				frm.set_value("overall_status", "Rejected");
			}
		}
	}
});

frappe.ui.form.on("Fabric Inspection Line", {
	penalty_points(frm) {
		frm.trigger("calculate_points");
	},
	defect_lines_remove(frm) {
		frm.trigger("calculate_points");
	}
});
