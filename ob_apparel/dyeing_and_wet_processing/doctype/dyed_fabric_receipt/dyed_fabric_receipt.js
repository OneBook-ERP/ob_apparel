frappe.ui.form.on("Dyed Fabric Receipt", {
	dyeing_batch_card: function(frm) {
		if (frm.doc.dyeing_batch_card) {
			frappe.db.get_value("Dyeing Batch Card", frm.doc.dyeing_batch_card, ["total_batch_weight_kg", "target_shade"], function(r) {
				if (r) {
					frm.set_value("greige_batch_weight_kg", r.total_batch_weight_kg || 0);
					frm.set_value("target_shade", r.target_shade || "");
					calculate_receipt_yield(frm);
				}
			});
		}
	}
});

frappe.ui.form.on("Dyed Fabric Receipt Roll Item", {
	finished_net_weight_kg: function(frm) {
		calculate_receipt_yield(frm);
	},
	rolls_remove: function(frm) {
		calculate_receipt_yield(frm);
	}
});

function calculate_receipt_yield(frm) {
	let total_fin = 0.0;
	(frm.doc.rolls || []).forEach(r => {
		total_fin += flt(r.finished_net_weight_kg || 0);
	});
	frm.set_value("finished_batch_weight_kg", Math.round(total_fin * 1000) / 1000);

	const greige = flt(frm.doc.greige_batch_weight_kg || 0);
	if (greige > 0) {
		const yield_pct = Math.round((total_fin / greige) * 10000) / 100;
		const loss_pct = Math.round(((greige - total_fin) / greige) * 10000) / 100;
		frm.set_value("batch_yield_pct", yield_pct);
		frm.set_value("process_weight_loss_pct", loss_pct);
	} else {
		frm.set_value("batch_yield_pct", 0.0);
		frm.set_value("process_weight_loss_pct", 0.0);
	}
}
