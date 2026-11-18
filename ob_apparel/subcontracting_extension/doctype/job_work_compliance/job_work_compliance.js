// Copyright (c) 2026, OneBook and contributors
// For license information, please see license.txt

frappe.ui.form.on("Job Work Compliance", {
	refresh(frm) {
		if (frm.doc.compliance_status === "Compliant - Approved") {
			frm.dashboard.set_headline_alert(
				'<span class="indicator-pill green">Subcontractor Compliant & Approved for Job Work Orders</span>'
			);
		} else if (frm.doc.compliance_status === "Non-Compliant - Blocked") {
			frm.dashboard.set_headline_alert(
				'<span class="indicator-pill red">Subcontractor Blocked: Statutory / Labor Non-Compliance Detected</span>'
			);
		} else if (frm.doc.compliance_status === "Expired") {
			frm.dashboard.set_headline_alert(
				'<span class="indicator-pill orange">Compliance Audit Expired: Renewal Required</span>'
			);
		}
	},
	factory_license_valid(frm) {
		frm.trigger("recompute_status");
	},
	esic_epf_compliant(frm) {
		frm.trigger("recompute_status");
	},
	fire_safety_cleared(frm) {
		frm.trigger("recompute_status");
	},
	child_labor_audit_passed(frm) {
		frm.trigger("recompute_status");
	},
	minimum_wages_compliant(frm) {
		frm.trigger("recompute_status");
	},
	recompute_status(frm) {
		const all_passed =
			frm.doc.factory_license_valid &&
			frm.doc.esic_epf_compliant &&
			frm.doc.fire_safety_cleared &&
			frm.doc.child_labor_audit_passed &&
			frm.doc.minimum_wages_compliant;

		frm.set_value(
			"compliance_status",
			all_passed ? "Compliant - Approved" : "Non-Compliant - Blocked"
		);
	}
});
