// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Export Shipment", {
	refresh: function (frm) {
		calculate_shipment_totals(frm);

		if (frm.doc.docstatus === 1) {
			if (frm.doc.delivery_note) {
				frm.add_custom_button(__("View Delivery Note"), function () {
					frappe.set_route("Form", "Delivery Note", frm.doc.delivery_note);
				}, __("Actions"));

				frm.add_custom_button(__("Create Sales Invoice"), function () {
					frappe.model.open_mapped_doc({
						method: "erpnext.stock.doctype.delivery_note.delivery_note.make_sales_invoice",
						frm: frm,
						args: {
							source_name: frm.doc.delivery_note
						}
					});
				}, __("Actions"));
			}
		}
	}
});

frappe.ui.form.on("Shipment Carton Item", {
	carton: function (frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		if (row.carton) {
			frappe.db.get_value("Packing Carton", row.carton, ["carton_number", "style", "color", "size", "pieces_per_carton", "gross_weight_kg"], function (r) {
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
	pieces: function (frm) {
		calculate_shipment_totals(frm);
	},
	cartons_remove: function (frm) {
		calculate_shipment_totals(frm);
	}
});

function calculate_shipment_totals(frm) {
	if (!frm.doc) return;
	let cartons = frm.doc.cartons || [];
	let total_cartons = cartons.length;
	let total_qty = 0;
	let total_gross = 0.0;

	cartons.forEach(function (row) {
		total_qty += parseInt(row.pieces || 0);
		total_gross += parseFloat(row.gross_weight_kg || 0.0);
	});

	if (frm.doc.total_cartons !== total_cartons) {
		frm.doc.total_cartons = total_cartons;
		frm.refresh_field("total_cartons");
	}
	if (frm.doc.total_shipment_pieces !== total_qty) {
		frm.doc.total_shipment_pieces = total_qty;
		frm.refresh_field("total_shipment_pieces");
	}
	let rounded_gross = parseFloat(total_gross.toFixed(2));
	if (frm.doc.total_gross_weight_kg !== rounded_gross) {
		frm.doc.total_gross_weight_kg = rounded_gross;
		frm.refresh_field("total_gross_weight_kg");
	}
}
