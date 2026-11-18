// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Fabric Inward", {
	refresh(frm) {
		frm.trigger("calculate_variance");
	},

	mill_invoiced_weight_kg(frm) {
		frm.trigger("calculate_variance");
	},

	physical_scale_weight_kg(frm) {
		frm.trigger("calculate_variance");
	},

	calculate_variance(frm) {
		const invoiced = flt(frm.doc.mill_invoiced_weight_kg);
		const scale = flt(frm.doc.physical_scale_weight_kg);

		if (invoiced > 0 && scale > 0) {
			const diff = flt(scale - invoiced, 3);
			const pct = flt((diff / invoiced) * 100, 2);

			frm.set_value("weight_variance_kg", diff);
			frm.set_value("weight_variance_percent", pct);

			if (Math.abs(pct) > 3.0) {
				frm.set_value("variance_status", "Excess Deviation Alert");
			} else {
				frm.set_value("variance_status", "Within Tolerance");
			}
		}
	}
});
