frappe.ui.form.on("Dye Chemical Issue", {
	dyeing_batch_card: function(frm) {
		if (frm.doc.dyeing_batch_card) {
			frappe.db.get_value("Dyeing Batch Card", frm.doc.dyeing_batch_card, ["recipe", "total_batch_weight_kg", "total_water_litres"], function(r) {
				if (r) {
					frm.set_value("recipe", r.recipe || "");
					frm.set_value("batch_weight_kg", r.total_batch_weight_kg || 0);
					frm.set_value("total_water_litres", r.total_water_litres || 0);
					calculate_chemical_totals(frm);
				}
			});
		}
	}
});

frappe.ui.form.on("Dye Chemical Issue Item", {
	concentration_value: function(frm, cdt, cdn) {
		recalc_row(frm, locals[cdt][cdn]);
	},
	concentration_type: function(frm, cdt, cdn) {
		recalc_row(frm, locals[cdt][cdn]);
	},
	actual_dispensed_qty_kg: function(frm, cdt, cdn) {
		recalc_row(frm, locals[cdt][cdn]);
	},
	items_remove: function(frm) {
		calculate_chemical_totals(frm);
	}
});

function recalc_row(frm, row) {
	const batch_wt = flt(frm.doc.batch_weight_kg || 0);
	const water_vol = flt(frm.doc.total_water_litres || 0);
	const conc_type = row.concentration_type || "% owf";
	const conc_val = flt(row.concentration_value || 0);

	let req = 0.0;
	if (conc_type === "% owf") {
		req = (batch_wt * conc_val) / 100.0;
	} else if (conc_type === "g/l") {
		req = (water_vol * conc_val) / 1000.0;
	}
	row.required_qty_kg = Math.round(req * 10000) / 10000;

	const act = flt(row.actual_dispensed_qty_kg || 0);
	if (row.required_qty_kg > 0) {
		row.scale_variance_pct = Math.round((Math.abs(act - row.required_qty_kg) / row.required_qty_kg) * 10000) / 100;
	} else {
		row.scale_variance_pct = 0.0;
	}
	frm.refresh_field("items");
	calculate_chemical_totals(frm);
}

function calculate_chemical_totals(frm) {
	let total = 0.0;
	(frm.doc.items || []).forEach(r => {
		total += flt(r.actual_dispensed_qty_kg || 0);
	});
	frm.set_value("total_chemicals_kg", Math.round(total * 10000) / 10000);
}
