// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("AQL Inspection Audit", {
	lot_quantity: function(frm) {
		auto_populate_aql(frm);
	},
	inspection_level: function(frm) {
		auto_populate_aql(frm);
	},
	critical_defects: function(frm) {
		calculate_aql_decision(frm);
	},
	major_defects: function(frm) {
		calculate_aql_decision(frm);
	},
	allowed_major_defects: function(frm) {
		calculate_aql_decision(frm);
	}
});

function auto_populate_aql(frm) {
	let lot = frm.doc.lot_quantity || 0;
	if (lot <= 0) return;

	let sample = 2;
	let allowed = 0;

	if (lot <= 8) { sample = Math.min(lot, 2); allowed = 0; }
	else if (lot <= 15) { sample = Math.min(lot, 3); allowed = 0; }
	else if (lot <= 25) { sample = Math.min(lot, 5); allowed = 0; }
	else if (lot <= 50) { sample = Math.min(lot, 8); allowed = 0; }
	else if (lot <= 90) { sample = Math.min(lot, 13); allowed = 1; }
	else if (lot <= 150) { sample = Math.min(lot, 20); allowed = 1; }
	else if (lot <= 280) { sample = Math.min(lot, 32); allowed = 2; }
	else if (lot <= 500) { sample = Math.min(lot, 50); allowed = 3; }
	else if (lot <= 1200) { sample = Math.min(lot, 80); allowed = 5; }
	else if (lot <= 3200) { sample = Math.min(lot, 125); allowed = 7; }
	else if (lot <= 10000) { sample = Math.min(lot, 200); allowed = 10; }
	else if (lot <= 35000) { sample = Math.min(lot, 315); allowed = 14; }
	else { sample = Math.min(lot, 500); allowed = 21; }

	frm.set_value("sample_size", sample);
	frm.set_value("sampled_pieces", sample);
	frm.set_value("allowed_major_defects", allowed);
	calculate_aql_decision(frm);
}

function calculate_aql_decision(frm) {
	let crit = frm.doc.critical_defects || 0;
	let maj = frm.doc.major_defects || 0;
	let allowed = frm.doc.allowed_major_defects || 0;

	if (crit > 0 || maj > allowed) {
		frm.set_value("aql_decision", "Fail");
		frm.set_value("gate_g7_status", "Gate G7 Rejected");
		frm.set_value("carton_packing_status", "Quarantine Hold");
	} else {
		frm.set_value("aql_decision", "Pass");
		frm.set_value("gate_g7_status", "Gate G7 Cleared");
		frm.set_value("carton_packing_status", "Passed for Export");
	}
}
