// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Fabric Roll", {
	refresh(frm) {
		frm.trigger("calculate_net_weight");
	},

	gross_weight_kg(frm) {
		frm.trigger("calculate_net_weight");
	},

	tare_weight_kg(frm) {
		frm.trigger("calculate_net_weight");
	},

	calculate_net_weight(frm) {
		const gross = flt(frm.doc.gross_weight_kg);
		let tare = flt(frm.doc.tare_weight_kg);

		if (gross > 0) {
			if (tare <= 0 && !frm.doc.tare_weight_kg) {
				tare = 0.5;
				frm.set_value("tare_weight_kg", 0.5);
			}
			const net = Math.max(0.0, flt(gross - tare, 3));
			frm.set_value("net_weight_kg", net);
		}
	}
});
