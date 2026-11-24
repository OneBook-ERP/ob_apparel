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

        # 1. If PO is linked and PR does not exist yet, auto-create ERPNext Purchase Receipt
        if getattr(self, "purchase_order", None) and not getattr(self, "purchase_receipt", None):
            po_doc = frappe.get_doc("Purchase Order", self.purchase_order)
            if po_doc.docstatus == 1:
                from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
                pr = make_purchase_receipt(self.purchase_order)
                if getattr(self, "mill_delivery_note", None):
                    pr.supplier_delivery_note = self.mill_delivery_note
                tot_kg = sum(flt(r.net_weight_kg) for r in self.rolls)
                if pr.items:
                    for pr_item in pr.items:
                        pr_item.warehouse = self.default_warehouse
                        pr_item.qty = tot_kg
                pr.insert(ignore_permissions=True)
                pr.submit()
                self.db_set("purchase_receipt", pr.name)
                return

        # 2. If PO is not provided but Supplier is present, auto-create Direct Purchase Receipt (without PO)
        if not getattr(self, "purchase_receipt", None) and self.supplier and self.default_warehouse and self.rolls:
            try:
                from ob_apparel.stock_utils import get_default_company
                company = frappe.db.get_value("Warehouse", self.default_warehouse, "company") or get_default_company()
                currency = frappe.get_cached_value("Company", company, "default_currency") or "INR"
                pr = frappe.new_doc("Purchase Receipt")
                pr.company = company
                pr.supplier = self.supplier
                pr.currency = currency
                if getattr(self, "mill_delivery_note", None):
                    pr.supplier_delivery_note = self.mill_delivery_note

                for r in self.rolls:
                    item_code = r.fabric_item
                    if not frappe.db.exists("Item", item_code):
                        item_code = resolve_erpnext_item("Fabric Item", r.fabric_item)
                    if item_code and flt(r.net_weight_kg) > 0:
                        batch_id = ensure_erpnext_batch(item_code, r.fabric_lot) if r.fabric_lot else None
                        rate = flt(frappe.db.get_value("Item", item_code, "last_purchase_rate")) or flt(frappe.db.get_value("Item", item_code, "valuation_rate")) or 350.0
                        uom = frappe.db.get_value("Item", item_code, "stock_uom") or "Meter"
                        pr.append("items", {
                            "item_code": item_code,
                            "qty": flt(r.net_weight_kg),
                            "rate": rate,
                            "warehouse": self.default_warehouse,
                            "batch_no": batch_id,
                            "uom": uom,
                            "stock_uom": uom,
                            "conversion_factor": 1.0,
                        })

                if pr.items:
                    pr.set_missing_values()
                    pr.flags.ignore_permissions = True
                    pr.insert()
                    pr.submit()
                    self.db_set("purchase_receipt", pr.name)
                    return
            except Exception as e:
                frappe.log_error(f"Failed to auto-create Purchase Receipt in Fabric Inward: {e}")

        # 3. If purchase_receipt is already linked, do not duplicate stock entry
        pr_ref = getattr(self, "purchase_receipt", None)
        if pr_ref and frappe.db.exists("Purchase Receipt", pr_ref):
            return

        # 4. Fallback: Authoritative ERPNext Stock Entry (Material Receipt) into default_warehouse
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
        if getattr(self, "purchase_receipt", None) and frappe.db.exists("Purchase Receipt", self.purchase_receipt):
            pr_doc = frappe.get_doc("Purchase Receipt", self.purchase_receipt)
            if pr_doc.docstatus == 1:
                pr_doc.cancel()
            self.db_set("purchase_receipt", None)

        if getattr(self, "stock_entry", None):
            cancel_stock_entry(self.stock_entry)
            self.db_set("stock_entry", None)

        for r in self.rolls:
            if frappe.db.exists("Fabric Roll", r.roll_barcode):
                frappe.db.set_value("Fabric Roll", r.roll_barcode, "status", "Cancelled")
