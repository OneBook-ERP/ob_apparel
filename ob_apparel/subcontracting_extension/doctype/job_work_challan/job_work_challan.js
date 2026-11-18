frappe.ui.form.on("Job Work Challan", {
	supplier: function(frm) {
		if (frm.doc.supplier && !frm.doc.vendor) {
			frm.set_value("vendor", frm.doc.supplier);
		}
	},
	job_work_process: function(frm) {
		if (frm.doc.job_work_process && !frm.doc.operation_type) {
			frm.set_value("operation_type", frm.doc.job_work_process);
		}
	}
});

frappe.ui.form.on("Job Work Challan Item", {
	bundle_barcode: function(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (row.bundle_barcode) {
			frappe.db.get_value("Cut Bundle", row.bundle_barcode, ["quantity", "style", "colorway"], function(r) {
				if (r) {
					row.panel_count = r.quantity || 0;
					row.style = r.style || "";
					row.colorway = r.colorway || "";
					frm.refresh_field("items");
					calculate_challan_totals(frm);
				}
			});
		}
	},
	panel_count: function(frm) {
		calculate_challan_totals(frm);
	},
	items_remove: function(frm) {
		calculate_challan_totals(frm);
	}
});

function calculate_challan_totals(frm) {
	let total_panels = 0;
	let total_bundles = (frm.doc.items || []).length;
	(frm.doc.items || []).forEach(r => {
		total_panels += parseInt(r.panel_count || 0);
	});
	frm.set_value("total_bundles", total_bundles);
	frm.set_value("total_panels", total_panels);
}
