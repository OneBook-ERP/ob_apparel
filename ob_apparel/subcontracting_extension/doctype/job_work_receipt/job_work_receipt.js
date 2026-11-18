frappe.ui.form.on("Job Work Receipt", {
	job_work_challan: function(frm) {
		if (frm.doc.job_work_challan) {
			frappe.db.get_value("Job Work Challan", frm.doc.job_work_challan, ["total_panels", "supplier", "vendor"], function(r) {
				if (r) {
					frm.set_value("total_issued_panels", r.total_panels || 0);
					frm.set_value("supplier", r.supplier || r.vendor || "");
					calculate_debit(frm);
				}
			});
		}
	},
	received_panels: function(frm) {
		calculate_debit(frm);
	},
	rejected_panels: function(frm) {
		calculate_debit(frm);
	},
	panel_cost: function(frm) {
		calculate_debit(frm);
	}
});

function calculate_debit(frm) {
	const rej = parseInt(frm.doc.rejected_panels || 0);
	const cost = flt(frm.doc.panel_cost || 0);
	frm.set_value("debit_amount", Math.round(rej * cost * 100) / 100);
}
