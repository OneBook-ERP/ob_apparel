frappe.query_reports["Manufacturing Batch Traceability"] = {
    filters: [
        {
            fieldname: "yarn_lot",
            label: __("Finished Yarn Lot / Batch"),
            fieldtype: "Link",
            options: "Yarn Lot"
        },
        {
            fieldname: "fabric_roll",
            label: __("Fabric Roll Barcode"),
            fieldtype: "Link",
            options: "Fabric Roll"
        },
        {
            fieldname: "cut_bundle",
            label: __("Cut Bundle"),
            fieldtype: "Link",
            options: "Cut Bundle"
        },
        {
            fieldname: "from_date",
            label: __("From Date"),
            fieldtype: "Date"
        },
        {
            fieldname: "to_date",
            label: __("To Date"),
            fieldtype: "Date"
        }
    ],
    formatter: function(value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        if (column.fieldname === "stage_type") {
            if (data.stage_type === "Finished Output") {
                value = `<span style="color:#0284c7; font-weight:bold;">${value}</span>`;
            } else if (data.stage_type === "Raw Material Consumed") {
                value = `<span style="color:#16a34a; font-weight:bold;">${value}</span>`;
            } else if (data.stage_type === "Process Waste / Loss") {
                value = `<span style="color:#ea580c; font-weight:bold;">${value}</span>`;
            } else if (data.stage_type === "Downstream WIP") {
                value = `<span style="color:#9333ea; font-weight:bold;">${value}</span>`;
            }
        } else if (column.fieldname === "qc_status") {
            if (data.qc_status === "Released" || data.qc_status === "Grade A") {
                value = `<span style="color:#16a34a; font-weight:bold;">${value}</span>`;
            } else if (data.qc_status === "Quarantine Hold" || data.qc_status === "Grade B") {
                value = `<span style="color:#d97706; font-weight:bold;">${value}</span>`;
            } else if (data.qc_status === "Rejected" || data.qc_status === "Grade C") {
                value = `<span style="color:#dc2626; font-weight:bold;">${value}</span>`;
            }
        }
        return value;
    }
};

