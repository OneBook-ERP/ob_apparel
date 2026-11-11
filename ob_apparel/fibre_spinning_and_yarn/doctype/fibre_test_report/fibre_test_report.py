import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

class FibreTestReport(Document):
    def validate(self):
        if self.parameters:
            mic_list = [flt(p.micronaire) for p in self.parameters if flt(p.micronaire) > 0]
            len_list = [flt(p.length_mm) for p in self.parameters if flt(p.length_mm) > 0]
            str_list = [flt(p.strength_g_tex) for p in self.parameters if flt(p.strength_g_tex) > 0]
            trash_list = [flt(p.trash_percent) for p in self.parameters if flt(p.trash_percent) >= 0]
            moist_list = [flt(p.moisture_percent) for p in self.parameters if flt(p.moisture_percent) > 0]

            if mic_list and not self.micronaire:
                self.micronaire = round(sum(mic_list) / len(mic_list), 2)
            if len_list and not self.upper_half_mean_length_mm:
                self.upper_half_mean_length_mm = round(sum(len_list) / len(len_list), 2)
            if str_list and not self.strength_g_tex:
                self.strength_g_tex = round(sum(str_list) / len(str_list), 2)
            if trash_list and not self.trash_content_percent:
                self.trash_content_percent = round(sum(trash_list) / len(trash_list), 2)
            if moist_list and not self.moisture_percent:
                self.moisture_percent = round(sum(moist_list) / len(moist_list), 2)

        if flt(self.micronaire) <= 0:
            frappe.throw(_("Micronaire must be greater than zero."))
        if flt(self.strength_g_tex) <= 0:
            frappe.throw(_("Fibre Strength must be greater than zero."))
        if flt(self.moisture_percent) <= 0:
            frappe.throw(_("Moisture percentage must be greater than zero."))

    def on_submit(self):
        if self.fibre_lot and frappe.db.exists("Fibre Lot", self.fibre_lot):
            lot = frappe.get_doc("Fibre Lot", self.fibre_lot)
            lot.average_micronaire = flt(self.micronaire)
            lot.average_staple_length_mm = flt(self.upper_half_mean_length_mm or self.span_length_2_5_percent_mm)
            lot.average_strength_g_tex = flt(self.strength_g_tex)
            lot.average_trash_percent = flt(self.trash_content_percent)
            lot.average_moisture_percent = flt(self.moisture_percent)
            lot.qc_test_report = self.name
            if self.qc_status == "Passed":
                lot.status = "Released"
            elif self.qc_status == "Failed":
                lot.status = "Rejected"
            lot.save(ignore_permissions=True)
