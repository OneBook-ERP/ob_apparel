frappe.ui.form.on("Dyeing Batch Card", {
	recipe: function(frm) {
		if (frm.doc.recipe) {
			frappe.db.get_value("Dyeing Recipe", frm.doc.recipe, ["liquor_ratio", "liquor_ratio_numeric", "target_shade", "fabric_type", "customer"], function(r) {
				if (r) {
					frm.set_value("liquor_ratio", r.liquor_ratio || "1:8");
					frm.set_value("liquor_ratio_numeric", r.liquor_ratio_numeric || 8.0);
					frm.set_value("target_shade", r.target_shade || "");
					frm.set_value("fabric_type", r.fabric_type || "");
					frm.set_value("customer", r.customer || "");
					calculate_batch_totals(frm);
				}
			});
		}
	},
	liquor_ratio: function(frm) {
		if (frm.doc.liquor_ratio) {
			try {
				const parts = frm.doc.liquor_ratio.split(":");
				frm.set_value("liquor_ratio_numeric", flt(parts[1]) / flt(parts[0]));
			} catch (e) {
				frm.set_value("liquor_ratio_numeric", 8.0);
			}
			calculate_batch_totals(frm);
		}
	}
});

frappe.ui.form.on("Dyeing Batch Roll Item", {
	fabric_roll: function(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (row.fabric_roll) {
			frappe.db.get_value("Fabric Roll", row.fabric_roll, ["net_weight_kg", "gross_weight_kg", "roll_barcode", "measured_gsm", "cuttable_width_cm"], function(r) {
				if (r) {
					row.net_weight_kg = r.net_weight_kg || 0;
					row.gross_weight_kg = r.gross_weight_kg || 0;
					row.roll_barcode = r.roll_barcode || row.fabric_roll;
					row.greige_gsm = r.measured_gsm || 0;
					row.greige_width_inches = r.cuttable_width_cm ? (r.cuttable_width_cm / 2.54) : 0;
					frm.refresh_field("rolls");
					calculate_batch_totals(frm);
				}
			});
		}
	},
	net_weight_kg: function(frm) {
		calculate_batch_totals(frm);
	},
	rolls_remove: function(frm) {
		calculate_batch_totals(frm);
	}
});

function calculate_batch_totals(frm) {
	let total_wt = 0.0;
	const count = (frm.doc.rolls || []).length;
	(frm.doc.rolls || []).forEach(r => {
		total_wt += flt(r.net_weight_kg || 0);
	});
	frm.set_value("total_rolls", count);
	frm.set_value("total_batch_weight_kg", Math.round(total_wt * 1000) / 1000);
	const ratio = flt(frm.doc.liquor_ratio_numeric || 8.0);
	frm.set_value("total_water_litres", Math.round(total_wt * ratio * 100) / 100);
}
