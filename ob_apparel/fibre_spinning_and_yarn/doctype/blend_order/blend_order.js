// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Blend Order", {
	refresh(frm) {
		if (frm.doc.docstatus === 1 && frm.doc.status !== "Issued to Blowroom") {
			frm.add_custom_button(__("Make Blend Issue"), () => {
				frappe.model.open_mapped_doc({
					method: "ob_apparel.fibre_spinning_and_yarn.doctype.blend_order.blend_order.make_blend_issue",
					frm: frm
				});
			}, __("Actions"));
		}
	}
});
