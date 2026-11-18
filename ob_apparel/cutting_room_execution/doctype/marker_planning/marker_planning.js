// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Marker Planning", {
	marker_code(frm) {
		if (frm.doc.marker_code) {
			frm.set_value("marker_code", frm.doc.marker_code.trim().toUpperCase());
		}
	},
	garments_per_layer(frm) {
		if (frm.doc.garments_per_layer && !frm.doc.total_garments_in_marker) {
			frm.set_value("total_garments_in_marker", frm.doc.garments_per_layer);
		}
	},
	total_garments_in_marker(frm) {
		if (frm.doc.total_garments_in_marker && !frm.doc.garments_per_layer) {
			frm.set_value("garments_per_layer", frm.doc.total_garments_in_marker);
		}
	}
});
