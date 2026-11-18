frappe.ui.form.on("Style Master", {
	style_code: function(frm) {
		if (frm.doc.style_code) {
			frm.set_value("style_code", frm.doc.style_code.toUpperCase().trim());
		}
	},
	customer: function(frm) {
		if (frm.doc.customer) {
			frm.set_value("buyer", frm.doc.customer);
			frappe.db.get_value("Customer", frm.doc.customer, "default_currency", function(r) {
				if (r && r.default_currency) {
					frm.set_value("currency", r.default_currency);
				}
			});
		}
	},
	buyer: function(frm) {
		if (frm.doc.buyer && !frm.doc.customer) {
			frm.set_value("customer", frm.doc.buyer);
		}
	}
});
