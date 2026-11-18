// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Cutting Room Wastage Entry", {
	total_input_fabric_kg(frm) {
		frm.trigger("calculate_wastage");
	},
	cut_parts_weight_kg(frm) {
		frm.trigger("calculate_wastage");
	},
	end_loss_kg(frm) {
		frm.trigger("calculate_wastage");
	},
	side_cutting_kg(frm) {
		frm.trigger("calculate_wastage");
	},
	remnants_kg(frm) {
		frm.trigger("calculate_wastage");
	},
	calculate_wastage(frm) {
		const inp = parseFloat(frm.doc.total_input_fabric_kg || frm.doc.total_fabric_weight_kg) || 0;
		const good = parseFloat(frm.doc.cut_parts_weight_kg || frm.doc.good_parts_weight_kg) || 0;
		const end_bits = parseFloat(frm.doc.end_loss_kg || frm.doc.end_bits_weight_kg) || 0;
		const side_cut = parseFloat(frm.doc.side_cutting_kg || frm.doc.side_cut_weight_kg) || 0;
		const rem = parseFloat(frm.doc.remnants_kg) || 0;

		const total_waste = parseFloat((end_bits + side_cut + rem).toFixed(3));
		frm.set_value("total_wastage_kg", total_waste);

		if (inp > 0) {
			const w_pct = parseFloat(((total_waste / inp) * 100).toFixed(2));
			frm.set_value("wastage_percentage", w_pct);

			const accounted = good + total_waste;
			const variance = parseFloat(Math.abs(accounted - inp).toFixed(3));
			frm.set_value("mass_balance_variance_kg", variance);

			const max_tol = parseFloat((inp * 0.015).toFixed(3));
			if (variance <= max_tol) {
				frm.set_value("mass_balance_status", "Balanced");
			} else {
				frm.set_value("mass_balance_status", "Unbalanced Discrepancy");
			}
		}
	}
});
