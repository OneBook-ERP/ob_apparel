import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.stock_utils import create_stock_entry, cancel_stock_entry, resolve_erpnext_item, ensure_erpnext_batch
from ob_apparel.utils.conversions import calculate_commercial_weight

class FibreInward(Document):
    def validate(self):
        if getattr(self, "purchase_order", None) and not self.supplier:
            self.supplier = frappe.db.get_value("Purchase Order", self.purchase_order, "supplier")

        if self.fibre_lot:
            lot = frappe.db.get_value("Fibre Lot", self.fibre_lot, ["fibre_type", "fibre_origin", "supplier"], as_dict=True)
            if lot:
                if not self.fibre_type and lot.fibre_type:
                    self.fibre_type = lot.fibre_type
                if not self.fibre_origin and lot.fibre_origin:
                    self.fibre_origin = lot.fibre_origin
                if not self.supplier and lot.supplier:
                    self.supplier = lot.supplier

        gross = flt(self.gross_weight_kg)
        tare = flt(self.tare_weight_kg)
        if gross <= 0.0:
            frappe.throw(_("Gross Weight must be greater than zero."))
        if tare < 0.0:
            frappe.throw(_("Tare Weight cannot be negative."))
        if tare >= gross:
            frappe.throw(_("Tare Weight cannot be greater than or equal to Gross Weight."))

        net = round(gross - tare, 2)
        self.net_weight_kg = net

        # Moisture regain commercial dry weight math (BIS / ASTM D2495 / ASTM D1909):
        probe_moisture = flt(self.moisture_probe_percent)
        std_regain = flt(self.standard_moisture_regain_percent)
        if not std_regain and self.fibre_type:
            std_regain = flt(frappe.db.get_value("Fibre Type", self.fibre_type, "standard_moisture_regain_percent")) or 8.5
            self.standard_moisture_regain_percent = std_regain

        self.commercial_dry_weight_kg = calculate_commercial_weight(net, probe_moisture, std_regain or 8.5)

        # Invoice variance calculation
        invoice_wt = flt(self.invoice_weight_kg)
        if invoice_wt > 0.0:
            diff = round(net - invoice_wt, 2)
            self.weight_variance_kg = diff
            self.weight_variance_percent = round((diff / invoice_wt) * 100.0, 2)

    def on_submit(self):
        if not self.fibre_lot:
            frappe.throw(_("Fibre Lot is required for inward submission."))
        lot = frappe.get_doc("Fibre Lot", self.fibre_lot)
        lot.total_bales = (lot.total_bales or 0) + int(self.bales_count or 0)
        lot.gross_weight_kg = round(flt(lot.gross_weight_kg) + flt(self.gross_weight_kg), 2)
        lot.tare_weight_kg = round(flt(lot.tare_weight_kg) + flt(self.tare_weight_kg), 2)
        lot.net_weight_kg = round(flt(lot.net_weight_kg) + flt(self.net_weight_kg), 2)
        lot.commercial_weight_kg = round(flt(lot.commercial_weight_kg) + flt(self.commercial_dry_weight_kg), 2)
        if self.warehouse:
            lot.warehouse = self.warehouse
        lot.save(ignore_permissions=True)

        item_code = resolve_erpnext_item("Fibre Type", self.fibre_type)
        batch_id = None
        if item_code:
            batch_id = ensure_erpnext_batch(item_code, lot.lot_number or self.fibre_lot)
            if batch_id:
                lot.db_set("erpnext_batch", batch_id)

        # 1. If PO is linked and PR does not exist yet, auto-create ERPNext Purchase Receipt
        if getattr(self, "purchase_order", None) and not getattr(self, "purchase_receipt", None):
            po_doc = frappe.get_doc("Purchase Order", self.purchase_order)
            if po_doc.docstatus == 1:
                from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
                pr = make_purchase_receipt(self.purchase_order)
                if getattr(self, "delivery_note_no", None):
                    pr.supplier_delivery_note = self.delivery_note_no
                if pr.items:
                    matched = False
                    for pr_item in pr.items:
                        if pr_item.item_code == item_code:
                            pr_item.qty = flt(self.net_weight_kg)
                            pr_item.warehouse = self.warehouse
                            if batch_id:
                                pr_item.batch_no = batch_id
                            matched = True
                            break
                    if not matched:
                        pr.items[0].qty = flt(self.net_weight_kg)
                        pr.items[0].warehouse = self.warehouse
                        if batch_id:
                            pr.items[0].batch_no = batch_id
                pr.insert(ignore_permissions=True)
                pr.submit()
                self.db_set("purchase_receipt", pr.name)
                return

        # 2. If PO is not provided but Supplier is present, auto-create Direct Purchase Receipt (No PO needed!)
        if not getattr(self, "purchase_receipt", None) and self.supplier and item_code and self.warehouse:
            from ob_apparel.stock_utils import get_default_company
            company = frappe.db.get_value("Warehouse", self.warehouse, "company") or get_default_company()
            currency = frappe.get_cached_value("Company", company, "default_currency") or "INR"
            rate = flt(frappe.db.get_value("Item", item_code, "last_purchase_rate")) or flt(frappe.db.get_value("Item", item_code, "valuation_rate")) or 200.0
            uom = frappe.db.get_value("Item", item_code, "stock_uom") or "Kg"

            pr = frappe.new_doc("Purchase Receipt")
            pr.company = company
            pr.supplier = self.supplier
            pr.currency = currency
            if getattr(self, "delivery_note_no", None):
                pr.supplier_delivery_note = self.delivery_note_no
            pr.append("items", {
                "item_code": item_code,
                "qty": flt(self.net_weight_kg),
                "rate": rate,
                "warehouse": self.warehouse,
                "batch_no": batch_id,
                "uom": uom,
                "stock_uom": uom,
                "conversion_factor": 1.0,
            })
            pr.set_missing_values()
            pr.flags.ignore_permissions = True
            pr.insert()
            pr.submit()
            self.db_set("purchase_receipt", pr.name)
            return

        # 3. If purchase_receipt is already linked, do not duplicate stock entry
        pr_ref = getattr(self, "purchase_receipt", None)
        if pr_ref and frappe.db.exists("Purchase Receipt", pr_ref):
            return

        # 4. Fallback: Authoritative ERPNext Stock Entry (Material Receipt) into warehouse
        if item_code and self.warehouse and flt(self.net_weight_kg) > 0 and not getattr(self, "stock_entry", None):
            rate = flt(frappe.db.get_value("Item", item_code, "valuation_rate")) or 200.0
            se = create_stock_entry(
                stock_entry_type="Material Receipt",
                items=[{
                    "item_code": item_code,
                    "qty": flt(self.net_weight_kg),
                    "t_warehouse": self.warehouse,
                    "batch_no": batch_id,
                    "basic_rate": rate
                }],
                remarks=f"Fibre Inward: {self.name} -> Lot {self.fibre_lot}"
            )
            if se:
                self.db_set("stock_entry", se.name)

    def on_cancel(self):
        if self.fibre_lot and frappe.db.exists("Fibre Lot", self.fibre_lot):
            lot = frappe.get_doc("Fibre Lot", self.fibre_lot)
            lot.total_bales = max(0, (lot.total_bales or 0) - int(self.bales_count or 0))
            lot.gross_weight_kg = max(0.0, round(flt(lot.gross_weight_kg) - flt(self.gross_weight_kg), 2))
            lot.tare_weight_kg = max(0.0, round(flt(lot.tare_weight_kg) - flt(self.tare_weight_kg), 2))
            lot.net_weight_kg = max(0.0, round(flt(lot.net_weight_kg) - flt(self.net_weight_kg), 2))
            lot.commercial_weight_kg = max(0.0, round(flt(lot.commercial_weight_kg) - flt(self.commercial_dry_weight_kg), 2))
            lot.save(ignore_permissions=True)

        if getattr(self, "purchase_receipt", None) and frappe.db.exists("Purchase Receipt", self.purchase_receipt):
            pr_doc = frappe.get_doc("Purchase Receipt", self.purchase_receipt)
            if pr_doc.docstatus == 1:
                pr_doc.cancel()
            self.db_set("purchase_receipt", None)

        if getattr(self, "stock_entry", None):
            cancel_stock_entry(self.stock_entry)
            self.db_set("stock_entry", None)
