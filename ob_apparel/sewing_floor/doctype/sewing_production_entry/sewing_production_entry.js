// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Sewing Production Entry", {
	cut_bundle(frm) {
		if (frm.doc.cut_bundle) {
			frappe.db.get_value("Cut Bundle", frm.doc.cut_bundle, ["style", "cut_order", "quantity"], (r) => {
				if (r) {
					if (r.style && !frm.doc.style) frm.set_value("style", r.style);
					if (r.cut_order && !frm.doc.cut_order) frm.set_value("cut_order", r.cut_order);
					if (r.quantity && !frm.doc.input_quantity) {
						frm.set_value("input_quantity", r.quantity);
						frm.set_value("good_quantity", r.quantity);
					}
				}
			});
		}
	},
	input_quantity(frm) {
		frm.trigger("calculate_rates");
	},
	good_quantity(frm) {
		frm.trigger("calculate_rates");
	},
	rejected_quantity(frm) {
		frm.trigger("calculate_rates");
	},
	rework_quantity(frm) {
		frm.trigger("calculate_rates");
	},
	calculate_rates(frm) {
		const inp = parseInt(frm.doc.input_quantity) || 0;
		const good = parseInt(frm.doc.good_quantity) || 0;
		const rej = parseInt(frm.doc.rejected_quantity) || 0;
		const rew = parseInt(frm.doc.rework_quantity) || 0;

		if (inp > 0) {
			frm.set_value("completion_rate_pct", parseFloat(((good / inp) * 100).toFixed(2)));
			frm.set_value("rejection_rate_pct", parseFloat(((rej / inp) * 100).toFixed(2)));
			frm.set_value("rework_rate_pct", parseFloat(((rew / inp) * 100).toFixed(2)));
		}
	}
});
