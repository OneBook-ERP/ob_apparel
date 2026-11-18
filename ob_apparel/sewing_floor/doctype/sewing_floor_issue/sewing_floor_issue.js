// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Sewing Floor Issue", {
	cut_bundle(frm) {
		if (frm.doc.cut_bundle) {
			frappe.db.get_value("Cut Bundle", frm.doc.cut_bundle, ["style", "cut_order", "quantity"], (r) => {
				if (r) {
					if (r.style && !frm.doc.style) frm.set_value("style", r.style);
					if (r.cut_order && !frm.doc.cut_order) frm.set_value("cut_order", r.cut_order);
					if (r.quantity && !frm.doc.bundle_quantity) frm.set_value("bundle_quantity", r.quantity);
				}
			});
		}
	}
});
