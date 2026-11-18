frappe.ui.form.on("Operation Breakdown", {
	cost_per_minute: function(frm) {
		calculate_totals(frm);
	},
	total_smv: function(frm) {
		calculate_totals(frm);
	}
});

frappe.ui.form.on("Operation Breakdown Line", {
	smv_minutes: function(frm) {
		let total = 0;
		(frm.doc.operations || []).forEach(row => {
			total += flt(row.smv_minutes);
		});
		frm.set_value("total_smv", Math.round(total * 10000) / 10000);
		calculate_totals(frm);
	},
	operations_remove: function(frm) {
		let total = 0;
		(frm.doc.operations || []).forEach(row => {
			total += flt(row.smv_minutes);
		});
		frm.set_value("total_smv", Math.round(total * 10000) / 10000);
		calculate_totals(frm);
	}
});

function calculate_totals(frm) {
	const smv = flt(frm.doc.total_smv);
	const cpm = flt(frm.doc.cost_per_minute) || 0.12;
	if (smv > 0) {
		frm.set_value("total_cm_cost", Math.round(smv * cpm * 10000) / 10000);
		frm.set_value("target_pieces_per_hour", Math.round((60.0 / smv) * 10) / 10);
	}
}
