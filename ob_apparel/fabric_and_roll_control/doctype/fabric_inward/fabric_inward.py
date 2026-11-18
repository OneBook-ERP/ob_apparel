import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.stock_utils import create_stock_entry, cancel_stock_entry, resolve_erpnext_item, ensure_erpnext_batch
from ob_apparel.utils.conversions import calculate_delivery_weight_variance

class FabricInward(Document):
    def validate(self):
        invoiced = flt(self.mill_invoiced_weight_kg)
        scale = flt(self.physical_scale_weight_kg)
        
        if invoiced <= 0.0:
            frappe.throw(_("Mill Invoiced Weight must be greater than zero."))
        if scale <= 0.0:
            frappe.throw(_("Physical Scale Weight must be greater than zero."))

        # CMP-02 / G2 Hard Gate: Check weight tolerance
        settings_tolerance = flt(frappe.db.get_single_value("Textile Settings", "weight_tolerance_percentage") or 3.0)
        calc = calculate_delivery_weight_variance(scale, invoiced, settings_tolerance)
        self.weight_variance_kg = calc["variance_kg"]
        self.weight_variance_percent = calc["variance_percent"]
        self.variance_status = calc["status"]

        if self.variance_status == "Excess Deviation Alert" and self.weight_variance_kg < 0:
            frappe.msgprint(
                _("Notice: Mill weight shortage is {0} kg ({1}%). Excess deviation alert triggered for debit note claim.").format(
                    abs(self.weight_variance_kg), abs(self.weight_variance_percent)
                ),
                indicator="red",
                alert=True
            )

        if not self.rolls:
            frappe.throw(_("At least one roll must be specified in the rolls table."))

    def on_submit(self):
        # Auto-create Fabric Roll records in Quarantine status
        for r in self.rolls:
            if not frappe.db.exists("Fabric Roll", r.roll_barcode):
                tare = flt(getattr(r, "tare_weight_kg", None) or 0.5)
                gross = flt(getattr(r, "gross_weight_kg", None) or (flt(r.net_weight_kg) + tare))
                roll = frappe.get_doc({
                    "doctype": "Fabric Roll",
                    "roll_barcode": r.roll_barcode,
                    "fabric_item": r.fabric_item,
                    "fabric_lot": r.fabric_lot,
                    "gross_weight_kg": gross,
                    "tare_weight_kg": tare,
                    "net_weight_kg": r.net_weight_kg,
                    "length_meters": r.length_meters,
                    "measured_gsm": r.measured_gsm,
                    "cuttable_width_cm": r.cuttable_width_cm,
                    "current_warehouse": self.default_warehouse,
                    "rack_location": r.rack_location,
                    "status": "Quarantine",
                    "qc_grade": "Quarantine"
                })
                roll.insert(ignore_permissions=True)

        # Authoritative ERPNext Stock Entry (Material Receipt) into default_warehouse
        if self.default_warehouse and self.rolls and not getattr(self, "stock_entry", None):
            stock_items = []
            for r in self.rolls:
                item_code = r.fabric_item
                if not frappe.db.exists("Item", item_code):
                    item_code = resolve_erpnext_item("Fabric Item", r.fabric_item)
                if item_code and flt(r.net_weight_kg) > 0:
                    batch_id = ensure_erpnext_batch(item_code, r.fabric_lot) if r.fabric_lot else None
                    stock_items.append({
                        "item_code": item_code,
                        "qty": flt(r.net_weight_kg),
                        "t_warehouse": self.default_warehouse,
                        "batch_no": batch_id
                    })

            if stock_items:
                se = create_stock_entry(
                    stock_entry_type="Material Receipt",
                    items=stock_items,
                    remarks=f"Fabric Inward: {self.name} - Mill Delivery Note: {self.mill_delivery_note}"
                )
                if se:
                    self.db_set("stock_entry", se.name)

    def on_cancel(self):
        if getattr(self, "stock_entry", None):
            cancel_stock_entry(self.stock_entry)
            self.db_set("stock_entry", None)

        for r in self.rolls:
            if frappe.db.exists("Fabric Roll", r.roll_barcode):
                frappe.db.set_value("Fabric Roll", r.roll_barcode, "status", "Cancelled")
