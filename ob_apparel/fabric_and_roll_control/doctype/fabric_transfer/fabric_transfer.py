import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.stock_utils import create_stock_entry, cancel_stock_entry, resolve_erpnext_item, ensure_erpnext_batch

class FabricTransfer(Document):
    def validate(self):
        if not self.rolls:
            frappe.throw(_("At least one roll must be selected for transfer."))
        if self.from_warehouse == self.to_warehouse:
            frappe.throw(_("Source and Target warehouse cannot be the same."))

    def on_submit(self):
        # Concurrency safety: acquire row lock and update warehouse
        stock_items = []
        for r in self.rolls:
            locked = frappe.db.sql(
                "SELECT name, status, current_warehouse, fabric_item, fabric_lot, net_weight_kg FROM `tabFabric Roll` WHERE name=%s FOR UPDATE",
                r.roll_barcode,
                as_dict=True
            )
            if not locked:
                frappe.throw(_("Fabric Roll {0} does not exist.").format(r.roll_barcode))
            
            roll_data = locked[0]
            new_status = roll_data.status
            if self.purpose == "Move to Relaxation":
                new_status = "Reserved"
            elif self.purpose == "Issue to Cutting Table":
                new_status = "In Spreading"
            elif self.purpose == "Return to Store":
                new_status = "Available"

            frappe.db.set_value("Fabric Roll", r.roll_barcode, {
                "current_warehouse": self.to_warehouse,
                "rack_location": self.target_rack_location or r.rack_location,
                "status": new_status
            })

            # Stock Entry item preparation
            item_code = roll_data.fabric_item
            if not frappe.db.exists("Item", item_code):
                item_code = resolve_erpnext_item("Fabric Item", roll_data.fabric_item)
            if item_code and flt(roll_data.net_weight_kg) > 0:
                batch_id = ensure_erpnext_batch(item_code, roll_data.fabric_lot) if roll_data.fabric_lot else None
                stock_items.append({
                    "item_code": item_code,
                    "qty": flt(roll_data.net_weight_kg),
                    "s_warehouse": self.from_warehouse,
                    "t_warehouse": self.to_warehouse,
                    "batch_no": batch_id
                })

        # Post standard ERPNext Material Transfer
        if stock_items and self.from_warehouse and self.to_warehouse and not getattr(self, "stock_entry", None):
            se = create_stock_entry(
                stock_entry_type="Material Transfer",
                items=stock_items,
                remarks=f"Fabric Transfer {self.name}: {self.purpose} from {self.from_warehouse} to {self.to_warehouse}"
            )
            if se:
                self.db_set("stock_entry", se.name)

    def on_cancel(self):
        if getattr(self, "stock_entry", None):
            cancel_stock_entry(self.stock_entry)
            self.db_set("stock_entry", None)

        # Revert rolls back to from_warehouse
        for r in self.rolls:
            if frappe.db.exists("Fabric Roll", r.roll_barcode):
                frappe.db.set_value("Fabric Roll", r.roll_barcode, {
                    "current_warehouse": self.from_warehouse,
                    "status": "Available"
                })
