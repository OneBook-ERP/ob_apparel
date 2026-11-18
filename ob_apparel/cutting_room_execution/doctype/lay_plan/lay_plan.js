// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Lay Plan", {
	refresh(frm) {
		frm.trigger("calculate_totals");
	},
	marker(frm) {
		if (frm.doc.marker) {
			frappe.db.get_value("Marker Planning", frm.doc.marker, ["marker_length_meters", "style"], (r) => {
				if (r) {
					if (r.style && !frm.doc.style) {
						frm.set_value("style", r.style);
					}
					frm.trigger("recalc_rolls");
				}
			});
		}
	},
	calculate_totals(frm) {
		let total_plies = 0;
		(frm.doc.rolls || []).forEach((row) => {
			total_plies += parseInt(row.plies_spread) || 0;
		});
		if (total_plies > 0) {
			frm.set_value("total_plies", total_plies);
		}
	},
	recalc_rolls(frm) {
		if (!frm.doc.marker) return;
		frappe.db.get_value("Marker Planning", frm.doc.marker, "marker_length_meters", (res) => {
			const m_len = parseFloat(res?.marker_length_meters) || 0;
			if (m_len > 0) {
				(frm.doc.rolls || []).forEach((row) => {
					const plies = parseInt(row.plies_spread) || 0;
					const roll_m = parseFloat(row.roll_meters) || 0;
					if (plies > 0) {
						row.used_meters = parseFloat((plies * m_len).toFixed(2));
						if (roll_m > 0) {
							row.remnant_meters = parseFloat(Math.max(0, roll_m - row.used_meters).toFixed(2));
						}
					}
				});
				frm.refresh_field("rolls");
			}
		});
	}
});

frappe.ui.form.on("Lay Plan Roll Item", {
	plies_spread(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (frm.doc.marker) {
			frappe.db.get_value("Marker Planning", frm.doc.marker, "marker_length_meters", (res) => {
				const m_len = parseFloat(res?.marker_length_meters) || 0;
				if (m_len > 0) {
					const plies = parseInt(row.plies_spread) || 0;
					const roll_m = parseFloat(row.roll_meters) || 0;
					row.used_meters = parseFloat((plies * m_len).toFixed(2));
					if (roll_m > 0) {
						row.remnant_meters = parseFloat(Math.max(0, roll_m - row.used_meters).toFixed(2));
					}
					frm.refresh_field("rolls");
				}
			});
		}
		frm.trigger("calculate_totals");
	},
	roll_meters(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		const roll_m = parseFloat(row.roll_meters) || 0;
		const used = parseFloat(row.used_meters) || 0;
		if (roll_m > 0 && used > 0) {
			row.remnant_meters = parseFloat(Math.max(0, roll_m - used).toFixed(2));
			frm.refresh_field("rolls");
		}
	}
});
