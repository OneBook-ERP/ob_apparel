// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Cut Order", {
	lay_plan(frm) {
		if (frm.doc.lay_plan) {
			frappe.db.get_value("Lay Plan", frm.doc.lay_plan, ["marker", "total_plies", "style"], (r) => {
				if (r) {
					if (r.style && !frm.doc.style) {
						frm.set_value("style", r.style);
					}
					if (r.marker) {
						frappe.db.get_value("Marker Planning", r.marker, ["garments_per_layer", "total_garments_in_marker"], (m) => {
							const g_per_lay = parseInt(m?.garments_per_layer || m?.total_garments_in_marker) || 1;
							const plies = parseInt(r.total_plies) || 0;
							if (plies > 0 && g_per_lay > 0) {
								frm.set_value("cut_quantity", plies * g_per_lay);
							}
						});
					}
				}
			});
		}
	}
});
