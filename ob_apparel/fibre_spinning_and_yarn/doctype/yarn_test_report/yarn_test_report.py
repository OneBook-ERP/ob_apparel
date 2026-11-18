import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.utils.conversions import calculate_csp

class YarnTestReport(Document):
    def validate(self):
        if self.parameters:
            cnts = [flt(p.measured_count_ne) for p in self.parameters if flt(p.measured_count_ne) > 0]
            loads = [flt(p.breaking_load_lbs) for p in self.parameters if flt(p.breaking_load_lbs) > 0]
            if cnts and not self.actual_count_ne:
                self.actual_count_ne = round(sum(cnts) / len(cnts), 2)
            if loads and not self.lea_breaking_load_lbs:
                self.lea_breaking_load_lbs = round(sum(loads) / len(loads), 2)

        act_count = flt(self.actual_count_ne)
        load_lbs = flt(self.lea_breaking_load_lbs)
        if act_count <= 0.0:
            frappe.throw(_("Actual Count (Ne) must be greater than zero."))
        if load_lbs <= 0.0:
            frappe.throw(_("Lea Breaking Load (lbs) must be greater than zero."))

        # CSP Calculation: Count x Lea Breaking Load
        csp = calculate_csp(act_count, load_lbs)
        self.csp = csp

        # Total IPI calculation
        self.total_imperfections_ipi = round(flt(self.thin_places_per_km) + flt(self.thick_places_per_km) + flt(self.neps_per_km), 1)

        # Min CSP specification lookup
        if not self.min_csp_required and self.yarn_item:
            self.min_csp_required = flt(frappe.db.get_value("Yarn Item", self.yarn_item, "min_csp_required")) or 2800.0

        # Gate G1 CSP Hard Validation
        if self.min_csp_required and csp < flt(self.min_csp_required):
            self.gate_g1_status = "Failed Gate G1"
            if self.qc_result == "Passed":
                frappe.throw(
                    _("Gate G1 Violation: Yarn CSP ({0}) is below minimum required specification ({1}). Cannot mark QC Result as 'Passed'.").format(
                        csp, self.min_csp_required
                    )
                )
        else:
            self.gate_g1_status = "Passed Gate G1"

    def on_submit(self):
        if self.yarn_lot and frappe.db.exists("Yarn Lot", self.yarn_lot):
            lot = frappe.get_doc("Yarn Lot", self.yarn_lot)
            lot.average_count_ne = self.actual_count_ne
            lot.average_breaking_load_lbs = self.lea_breaking_load_lbs
            lot.average_csp = self.csp
            lot.average_cv_percent = self.count_cv_percent
            lot.last_test_report = self.name
            if self.gate_g1_status == "Failed Gate G1" or self.qc_result == "Rejected":
                lot.qc_status = "Rejected"
            lot.save(ignore_permissions=True)
