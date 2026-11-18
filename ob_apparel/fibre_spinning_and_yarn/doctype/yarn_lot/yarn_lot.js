// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Yarn Lot", {
	refresh(frm) {
		if (frm.doc.docstatus === 1 || !frm.is_new()) {
			if (frm.doc.qc_status === "Pending Inspection" || !frm.doc.qc_status) {
				frm.add_custom_button(__("Create Test Report"), () => {
					frappe.new_doc("Yarn Test Report", {
						yarn_lot: frm.doc.name,
						yarn_item: frm.doc.yarn_item
					});
				}, __("QC Actions"));
			}

			if (frm.doc.qc_status === "Released") {
				frm.add_custom_button(__("Issue to Machine"), () => {
					frappe.new_doc("Yarn Issue to Machine", {
						yarn_lot: frm.doc.name,
						yarn_item: frm.doc.yarn_item
					});
				}, __("Actions"));
			}
		}
	}
});
