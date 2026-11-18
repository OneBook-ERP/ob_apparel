// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Packing Carton", {
	qc_status: function(frm) {
		if (["QC Hold", "QC Reject", "Quarantine Hold"].includes(frm.doc.qc_status)) {
			frappe.msgprint({
				title: __("Quality Gate Blocked"),
				indicator: "red",
				message: __("Hold or Reject garments cannot be boxed into export cartons.")
			});
		}
	},
	cut_bundle: function(frm) {
		if (frm.doc.cut_bundle) {
			frappe.db.get_value("Cut Bundle", frm.doc.cut_bundle, ["bundle_barcode", "style", "color", "size", "quantity", "status"], function(r) {
				if (r) {
					if (r.style && !frm.doc.style) frm.set_value("style", r.style);
					if (r.color && !frm.doc.color) frm.set_value("color", r.color);
					if (r.size && !frm.doc.size) frm.set_value("size", r.size);
					if (r.quantity && (!frm.doc.available_passed_qty || frm.doc.available_passed_qty === 0)) {
						frm.set_value("available_passed_qty", r.quantity);
						frm.set_value("pieces_per_carton", r.quantity);
					}
					if (["QC Hold", "QC Reject"].includes(r.status)) {
						frm.set_value("qc_status", r.status);
					}
				}
			});
		}
	}
});
