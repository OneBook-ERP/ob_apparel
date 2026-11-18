// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Garment Wash Batch", {
	shrinkage_pct(frm) {
		const s = parseFloat(frm.doc.shrinkage_pct) || 0;
		const tol = parseFloat(frm.doc.shrinkage_tolerance_pct) || 4.0;
		if (s > tol) {
			frappe.msgprint(__("Warning: Shrinkage {0}% exceeds style tolerance {1}%", [s, tol]));
		}
	}
});
