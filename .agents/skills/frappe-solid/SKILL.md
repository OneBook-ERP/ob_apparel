---
name: frappe-solid
description: >-
  Frappe Framework & ERPNext Architecture Skill enforcing SOLID design principles,
  DeepWiki patterns, Zero-Core discipline, and robust multi-tier testing.
---

# Frappe & ERPNext Architecture Skill: SOLID Principles & DeepWiki Patterns

This skill codifies the architectural discipline for developing enterprise Frappe and ERPNext applications, specifically tailored for mission-critical textile manufacturing (`ob_apparel`).

---

## 1. SOLID Principles in Frappe Development

### S — Single Responsibility Principle (SRP)
- **Document Controller Scope:** A `Document` subclass must only handle document-level lifecycle transitions (`validate`, `before_submit`, `on_submit`, `before_cancel`).
- **Separation of Concerns:**
  - Complex mathematical calculations (e.g. theoretical GSM, yarn count conversions, commercial moisture regain) must reside in dedicated pure utility modules.
  - Script Reports must reside in `report/<report_name>/<report_name>.py` and return pure `(columns, data, chart, summary)` tuples or instances of `SmartReportResult`.
  - Background tasks must reside in separate worker tasks, never synchronous blocking calls in controllers.

### O — Open / Closed Principle (OCP)
- **Zero Core Touch:** Never modify `apps/frappe` or `apps/erpnext` source code. Core apps must remain 100% open for extension, closed for modification.
- **Fixtures & Hooks:**
  - Extend existing core DocTypes (e.g. `Item`, `Batch`, `Work Order`, `Quality Inspection`) exclusively using `custom_fields` with the `tx_*` prefix in `hooks.py` fixtures.
  - Intercept document events via `doc_events` in `hooks.py` rather than monkey-patching.

### L — Liskov Substitution Principle (LSP)
- **Clean Document Inheritance:** All custom DocType controllers must cleanly inherit from `frappe.model.document.Document` without breaking standard method contracts.
- **Safe Method Signatures:** Standard methods (`validate`, `before_insert`, `on_update`) must accept standard arguments and never suppress core exceptions (`ValidationError`, `TimestampMismatchError`).

### I — Interface Segregation Principle (ISP)
- **Decoupled Inventory Architecture:** Do not bloat financial ledgers with physical shop-floor attributes.
  - Use ERPNext standard `Batch` for financial valuation and total stock balance in Kilograms.
  - Use custom `Fabric Roll` / `Yarn Lot` (linked 1:1 via Serial No / Batch) for measured meters, measured GSM, cuttable width, shade code, rack location, and barcodes.
- **Lean DocTypes:** Keep DocTypes focused on specific floor actions rather than creating monolithic god-objects.

### D — Dependency Inversion Principle (DIP)
- **Abstract Data Access:** Depend on Frappe's ORM and database abstraction layer (`frappe.db.get_value`, `frappe.get_doc`, `frappe.db.exists`) rather than raw hard-coded SQL queries or direct table alters.
- **Dependency Isolation:** Isolate external device reading logic (weighbridges, moisture probes, thermal printers) behind software interfaces so tests run hermetically without hardware.

---

## 2. DeepWiki / Enterprise Frappe Patterns

### 2.1 DocType JSON Integrity
- **Escaped Newlines in Select Fields:**
  Select field options must always be escaped strings in DocType JSON (`"options": "Option 1\\nOption 2\\nOption 3"`). Unescaped physical line breaks violate standard JSON and trigger `orjson.JSONDecodeError` during `read_doc_from_file`.
- **Module Def Scrubbing:**
  Module names must match folder names under `frappe.scrub(module_name)`. Avoid commas in module definitions (e.g. `Fibre Spinning and Yarn` maps cleanly to `fibre_spinning_and_yarn`).

### 2.2 Frappe v16 Standard Dock & Sidebar Architecture
- **Dock Integration:** Every standalone or host app in Frappe v16 must define its standard Dock record at `apps/<app>/<app>/dock/<app>/<app>.json`.
- Navigation items must specify `link_type` ("Sidebar" or "Workspace"), `link_to`, `title`, and `icon`.
- Route in `hooks.py` must point to `/desk/<workspace_slug>` rather than legacy `/app/<workspace_slug>`.
- **Standard Module Sidebars:** Every module linked from Dock must ship an explicit standard `Sidebar` document under `apps/<app>/<app>/<module>/sidebar/<sidebar>/<sidebar>.json`.
- **Preventing Flat Fallback UI:** Without a standard `Sidebar` JSON, Frappe defaults to a 'computed sidebar' that flattens all module DocTypes into an unorganized alphabetical list with plain bullet icons.
- **Hierarchical Navigation Pattern:** Define `Section Break` entries (`type: "Section Break"`, `collapsible: 1`, `indent: 1`, `icon: "<icon>"`) followed by child links (`child: 1`, `link_type: "DocType"` or `"Report"`) to group models into logical clusters (e.g. Raw Materials, Operations, Quality Approvals, Reports) with clean chevron toggles.

### 2.3 Submittable Document Lifecycle
- Submittable documents must have `is_submittable: 1` and `amended_from` link field.
- Lifecycle:
  - `docstatus = 0`: Draft (editable)
  - `docstatus = 1`: Submitted (immutable without amendment; updates inventory balances & triggers downstream lots)
  - `docstatus = 2`: Cancelled (safely rolls back stock & inventory statuses)

### 2.4 Mathematical Precision & Defensive Coding
- Always wrap floating-point operations in `frappe.utils.flt(value, precision)`.
- Re-query single DocTypes with `.reload()` if updated multiple times within a single transaction to prevent `TimestampMismatchError`.

---

## 3. Ralph Loop Verification Standard
Every module must ship with a comprehensive 3-Tier Testing Pyramid:
1. **Tier 1 (Unit Tests):** Pure math formulas, boundaries, regex validations, percentage totals.
2. **Tier 2 (Integration Tests):** Multi-DocType interactions, state changes, Gate G0/G1/G4 blocks, script reports.
3. **Tier 3 (E2E & Zero-Core):** Complete floor lifecycle from inward receipt to release, plus `git status --porcelain` assertion on core apps.
- Target: **`Exit Code 0` on every test run.**

