// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Product DPP Record", {
	style: function(frm) {
		if (frm.doc.style) {
			frappe.db.get_value("Style Master", frm.doc.style, ["style_name", "brand"], function(r) {
				if (r) {
					if (r.style_name && !frm.doc.product_name) frm.set_value("product_name", r.style_name);
					if (r.brand && !frm.doc.brand) frm.set_value("brand", r.brand);
				}
			});
		}
	}
});
