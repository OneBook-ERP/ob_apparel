// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Garment Line QC", {
	inspected_pieces: function(frm) {
		calculate_rates(frm);
	},
	passed_pieces: function(frm) {
		calculate_rates(frm);
	},
	rejected_pieces: function(frm) {
		calculate_rates(frm);
	},
	cut_bundle: function(frm) {
		if (frm.doc.cut_bundle) {
			frappe.db.get_value("Cut Bundle", frm.doc.cut_bundle, ["bundle_barcode", "bundle_quantity", "style", "work_order"], function(r) {
				if (r) {
					if (r.bundle_barcode) frm.set_value("bundle_barcode", r.bundle_barcode);
					if (r.style && !frm.doc.style) frm.set_value("style", r.style);
					if (r.work_order && !frm.doc.work_order) frm.set_value("work_order", r.work_order);
					if (r.bundle_quantity && (!frm.doc.inspected_pieces || frm.doc.inspected_pieces === 0)) {
						frm.set_value("inspected_pieces", r.bundle_quantity);
						frm.set_value("passed_pieces", r.bundle_quantity);
						frm.set_value("rejected_pieces", 0);
					}
				}
			});
		}
	}
});

function calculate_rates(frm) {
	let inspected = frm.doc.inspected_pieces || 0;
	let passed = frm.doc.passed_pieces || 0;
	let rejected = frm.doc.rejected_pieces || 0;

	if (inspected > 0) {
		let defect_pct = ((rejected / inspected) * 100.0).toFixed(2);
		frm.set_value("defect_rate_pct", parseFloat(defect_pct));
	} else {
		frm.set_value("defect_rate_pct", 0.0);
	}
}
