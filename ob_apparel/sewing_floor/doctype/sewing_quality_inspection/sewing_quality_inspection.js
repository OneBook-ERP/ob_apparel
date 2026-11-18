// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Sewing Quality Inspection", {
	cut_bundle(frm) {
		if (frm.doc.cut_bundle) {
			frappe.db.get_value("Cut Bundle", frm.doc.cut_bundle, ["style", "cut_order", "quantity", "size"], (r) => {
				if (r) {
					if (r.style && !frm.doc.style) frm.set_value("style", r.style);
					if (r.cut_order && !frm.doc.cut_order) frm.set_value("cut_order", r.cut_order);
					if (r.size && !frm.doc.size) frm.set_value("size", r.size);
					if (r.quantity && !frm.doc.inspected_quantity) frm.set_value("inspected_quantity", r.quantity);
				}
			});
		}
	},
	defect_quantity(frm) {
		const defect = parseInt(frm.doc.defect_quantity) || 0;
		if (defect > 0 && frm.doc.inspection_result === "Pass") {
			frm.set_value("inspection_result", "Hold");
		} else if (defect === 0) {
			frm.set_value("inspection_result", "Pass");
			frm.set_value("defect_type", "None");
		}
		frm.trigger("update_gate");
	},
	inspection_result(frm) {
		frm.trigger("update_gate");
	},
	update_gate(frm) {
		const res = frm.doc.inspection_result || "Pass";
		frm.set_value("packing_gate_cleared", res === "Pass" ? 1 : 0);
	}
});
