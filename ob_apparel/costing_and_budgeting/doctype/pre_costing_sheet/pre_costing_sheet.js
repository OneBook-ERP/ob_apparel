frappe.ui.form.on("Pre Costing Sheet", {
	total_cm_cost: function(frm) {
		calculate_all(frm);
	},
	wash_print_cost: function(frm) {
		calculate_all(frm);
	},
	other_costs: function(frm) {
		calculate_all(frm);
	},
	factory_overhead_pct: function(frm) {
		calculate_all(frm);
	},
	margin_pct: function(frm) {
		calculate_all(frm);
	},
	operation_breakdown: function(frm) {
		if (frm.doc.operation_breakdown) {
			frappe.db.get_value("Operation Breakdown", frm.doc.operation_breakdown, "total_cm_cost", function(r) {
				if (r && r.total_cm_cost) {
					frm.set_value("total_cm_cost", r.total_cm_cost);
					calculate_all(frm);
				}
			});
		}
	}
});

frappe.ui.form.on("Pre Costing Fabric Item", {
	consumption_meters: function(frm, cdt, cdn) {
		calculate_fabric_row(frm, cdt, cdn);
	},
	rate_per_meter: function(frm, cdt, cdn) {
		calculate_fabric_row(frm, cdt, cdn);
	},
	wastage_pct: function(frm, cdt, cdn) {
		calculate_fabric_row(frm, cdt, cdn);
	},
	fabrics_remove: function(frm) {
		calculate_all(frm);
	}
});

frappe.ui.form.on("Pre Costing Trim Item", {
	consumption: function(frm, cdt, cdn) {
		calculate_trim_row(frm, cdt, cdn);
	},
	rate: function(frm, cdt, cdn) {
		calculate_trim_row(frm, cdt, cdn);
	},
	trims_remove: function(frm) {
		calculate_all(frm);
	}
});

function calculate_fabric_row(frm, cdt, cdn) {
	const row = locals[cdt][cdn];
	const cons = flt(row.consumption_meters);
	const rate = flt(row.rate_per_meter);
	const wastage = flt(row.wastage_pct) || 5.0;
	if (cons > 0 && rate > 0) {
		row.total_cost = Math.round(cons * rate * (1.0 + (wastage / 100.0)) * 10000) / 10000;
		frm.refresh_field("fabrics");
	}
	calculate_all(frm);
}

function calculate_trim_row(frm, cdt, cdn) {
	const row = locals[cdt][cdn];
	const cons = flt(row.consumption);
	const rate = flt(row.rate);
	if (cons > 0 && rate > 0) {
		row.total_cost = Math.round(cons * rate * 10000) / 10000;
		frm.refresh_field("trims");
	}
	calculate_all(frm);
}

function calculate_all(frm) {
	let fab_total = 0;
	(frm.doc.fabrics || []).forEach(r => fab_total += flt(r.total_cost));
	frm.set_value("total_fabric_cost", Math.round(fab_total * 10000) / 10000);

	let trim_total = 0;
	(frm.doc.trims || []).forEach(r => trim_total += flt(r.total_cost));
	frm.set_value("total_trim_cost", Math.round(trim_total * 10000) / 10000);

	const mat = fab_total + trim_total;
	frm.set_value("total_material_cost", Math.round(mat * 10000) / 10000);

	const cm = flt(frm.doc.total_cm_cost);
	const wash = flt(frm.doc.wash_print_cost) + flt(frm.doc.other_costs);
	const direct = mat + cm + wash;

	const oh_pct = flt(frm.doc.factory_overhead_pct);
	const oh_amt = Math.round(direct * (oh_pct / 100.0) * 10000) / 10000;
	frm.set_value("overhead_amount", oh_amt);

	const total_cost = direct + oh_amt;
	const margin_pct = flt(frm.doc.margin_pct) || 15.0;

	if (margin_pct > 0 && margin_pct < 100) {
		const fob = Math.round((total_cost / (1.0 - (margin_pct / 100.0))) * 100) / 100;
		frm.set_value("fob_price", fob);
		frm.set_value("profit_amount", Math.round((fob - total_cost) * 100) / 100);
	}
}
