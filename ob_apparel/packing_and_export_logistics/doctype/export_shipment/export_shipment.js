// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Export Shipment", {
	refresh: function(frm) {
		calculate_shipment_totals(frm);
	}
});

frappe.ui.form.on("Shipment Carton Item", {
	carton: function(frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		if (row.carton) {
			frappe.db.get_value("Packing Carton", row.carton, ["carton_number", "style", "color", "size", "pieces_per_carton", "gross_weight_kg"], function(r) {
				if (r) {
					frappe.model.set_value(cdt, cdn, "carton_number", r.carton_number || "");
					frappe.model.set_value(cdt, cdn, "style", r.style || "");
					frappe.model.set_value(cdt, cdn, "color", r.color || "");
					frappe.model.set_value(cdt, cdn, "size", r.size || "");
					frappe.model.set_value(cdt, cdn, "pieces", r.pieces_per_carton || 0);
					frappe.model.set_value(cdt, cdn, "gross_weight_kg", r.gross_weight_kg || 0.0);
					calculate_shipment_totals(frm);
				}
			});
		}
	},
	pieces: function(frm) {
		calculate_shipment_totals(frm);
	},
	cartons_remove: function(frm) {
		calculate_shipment_totals(frm);
	}
});

function calculate_shipment_totals(frm) {
	let cartons = frm.doc.cartons || [];
	let total_cartons = cartons.length;
	let total_qty = 0;
	let total_gross = 0.0;

	cartons.forEach(function(row) {
		total_qty += parseInt(row.pieces || 0);
		total_gross += parseFloat(row.gross_weight_kg || 0.0);
	});

	frm.set_value("total_cartons", total_cartons);
	frm.set_value("total_shipment_pieces", total_qty);
	frm.set_value("total_gross_weight_kg", parseFloat(total_gross.toFixed(2)));
}
