// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

function calculate_weights(frm) {
	let gross = flt(frm.doc.gross_weight_kg);
	let tare = flt(frm.doc.tare_weight_kg);
	let net = Math.max(0, gross - tare);
	frm.set_value("net_weight_kg", net);

	let probe = flt(frm.doc.moisture_probe_percent);
	let std = flt(frm.doc.standard_moisture_regain_percent) || 8.5;
	if (100.0 + probe > 0) {
		let comm = net * ((100.0 + std) / (100.0 + probe));
		frm.set_value("commercial_dry_weight_kg", Math.round(comm * 100) / 100);
	}
}

frappe.ui.form.on("Fibre Inward", {
	gross_weight_kg(frm) {
		calculate_weights(frm);
	},
	tare_weight_kg(frm) {
		calculate_weights(frm);
	},
	moisture_probe_percent(frm) {
		calculate_weights(frm);
	},
	standard_moisture_regain_percent(frm) {
		calculate_weights(frm);
	},
	refresh(frm) {
		if (frm.doc.docstatus === 1) {
			frm.add_custom_button(__("Create Test Report"), () => {
				frappe.new_doc("Fibre Test Report", {
					fibre_lot: frm.doc.fibre_lot,
					fibre_type: frm.doc.fibre_type
				});
			}, __("Actions"));

			if (frm.doc.stock_entry) {
				frm.add_custom_button(__("View Stock Entry"), () => {
					frappe.set_route("Form", "Stock Entry", frm.doc.stock_entry);
				}, __("Actions"));
			}
		}
	}
});
