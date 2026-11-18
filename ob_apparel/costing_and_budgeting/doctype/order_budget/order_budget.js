frappe.ui.form.on("Order Budget", {
	sales_order: function(frm) {
		if (frm.doc.sales_order) {
			frappe.db.get_value("Sales Order", frm.doc.sales_order, ["base_grand_total", "grand_total"], function(r) {
				if (r) {
					const val = flt(r.base_grand_total) || flt(r.grand_total);
					frm.set_value("total_order_value", val);
					calculate_budget_margin(frm);
				}
			});
		}
	},
	budgeted_fabric_cost: function(frm) {
		calculate_budget_margin(frm);
	},
	budgeted_trim_cost: function(frm) {
		calculate_budget_margin(frm);
	},
	budgeted_cm_cost: function(frm) {
		calculate_budget_margin(frm);
	},
	total_order_value: function(frm) {
		calculate_budget_margin(frm);
	},
	minimum_margin_threshold: function(frm) {
		calculate_budget_margin(frm);
	}
});

function calculate_budget_margin(frm) {
	const fab = flt(frm.doc.budgeted_fabric_cost);
	const trim = flt(frm.doc.budgeted_trim_cost);
	const cm = flt(frm.doc.budgeted_cm_cost);
	const total = Math.round((fab + trim + cm) * 100) / 100;
	frm.set_value("total_budget", total);

	const val = flt(frm.doc.total_order_value);
	if (val > 0) {
		const profit = Math.round((val - total) * 100) / 100;
		const pct = Math.round((profit / val) * 10000) / 100;
		frm.set_value("gross_profit_amount", profit);
		frm.set_value("gross_profit_margin_pct", pct);
	}
}
