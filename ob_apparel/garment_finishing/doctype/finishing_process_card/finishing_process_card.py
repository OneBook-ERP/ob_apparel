import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from ob_apparel.stock_utils import create_stock_entry, cancel_stock_entry

class FinishingProcessCard(Document):
    def validate(self):
        if self.batch_qty <= 0:
            frappe.throw(_("Batch Quantity must be greater than zero."))

    def on_submit(self):
        # Resolve target finished goods warehouse
        fg_warehouse = frappe.db.get_value("Warehouse", {"warehouse_type": "Finished Goods"}, "name")
        if not fg_warehouse:
            # Fallback to standard company warehouse
            fg_warehouse = frappe.db.get_value("Warehouse", {"is_group": 0}, "name")

        # Resolve ERPNext Item
        item_code = self.style
        if not frappe.db.exists("Item", item_code):
            # Check if Item exists matching style_code
            item_code = frappe.db.get_value("Item", {"item_code": self.style}, "name")
        if not item_code:
            item_code = frappe.db.get_value("Item", {"is_stock_item": 1, "item_group": "Finished Goods"}, "name")

        if item_code and fg_warehouse and flt(self.batch_qty) > 0 and not getattr(self, "stock_entry", None):
            se = create_stock_entry(
                stock_entry_type="Material Receipt",
                items=[{
                    "item_code": item_code,
                    "qty": flt(self.batch_qty),
                    "t_warehouse": fg_warehouse,
                    "uom": "Nos"
                }],
                remarks=f"Garment Finishing Complete: {self.name} for Style {self.style}"
            )
            if se:
                self.db_set("stock_entry", se.name)

    def on_cancel(self):
        if getattr(self, "stock_entry", None):
            cancel_stock_entry(self.stock_entry)
            self.db_set("stock_entry", None)
